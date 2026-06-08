# Fix Agent UX — All 10 Recommendations Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix all 10 agent-native architecture gaps identified in the audit, spanning dynamic clarification questions, context injection, UI integration bugs, and UX improvements.

**Architecture:** Changes are split across backend nodes (plan.py, extract.py) and frontend components (RateTable, useAgentActions, page.tsx). Each task is self-contained — backend tasks can be verified with pytest, frontend tasks with visual inspection.

**Tech Stack:** Python/FastAPI/LangGraph backend, Next.js 16/React 19/CopilotKit 1.56.3 frontend, AWS Bedrock (Claude Sonnet 4.6), TanStack Table v8.

---

## File Map

**Backend — files to modify:**
- `backend/src/agent/nodes/plan.py` — pre_plan_hitl_node (dynamic questions), _run_plan_generation (user message injection, filter injection)
- `backend/src/agent/nodes/extract.py` — pass user intent filters (gender) to extraction
- `backend/src/agent/nodes/export.py` — approval_hitl_node already reads total_rows from render_rate_table fallback (mostly fixed; verify)

**Frontend — files to modify:**
- `frontend/src/components/RateTable.tsx` — max-height already present (`overflow-auto max-h-[60vh]`); verify sticky approval banner wiring
- `frontend/src/hooks/useAgentActions.tsx` — `SubmittedChip` already exists; verify all HITL cards use it
- `frontend/src/app/session/[id]/page.tsx` — status bar race condition fix, session naming from filename (already partially implemented)
- `frontend/src/app/dashboard/page.tsx` — empty state UX

---

## Pre-flight Check

Before starting: run the backend tests to establish a baseline.

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
cd backend && python -m pytest tests/ -v --tb=short 2>&1 | tail -30
```

---

## Task 1: Dynamic clarification questions from document structure

**Addresses:** Recommendation #1, BUG-015

**Problem:** `pre_plan_hitl_node` in `backend/src/agent/nodes/plan.py:337–418` fires hardcoded questions (`Term Life / Whole Life / Term Rider`, yes/no for group, yes/no for modifiers) regardless of what the uploaded file contains. The graph edge `ingest_node → pre_plan_hitl_node` means ingest has already run and `state["documents"]` is populated with sheet names, table counts etc — but the node ignores that data.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py` (pre_plan_hitl_node function, lines 337–418)

- [ ] **Step 1: Write a failing test**

Create `backend/tests/test_plan_dynamic_questions.py`:

```python
"""Tests that pre_plan_hitl_node generates document-aware questions."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from src.agent.nodes.plan import _build_dynamic_questions


def test_excel_annuity_questions():
    """Annuity Excel with Qx Table sheet gets appropriate questions."""
    documents = [
        {
            "filename": "2024 Annuitization Mortality.xlsx",
            "type": "excel",
            "sheet_names": ["Qx Table", "Select", "Ultimate", "Summary"],
            "table_count": 4,
        }
    ]
    questions = _build_dynamic_questions(documents, user_message="Female rates only")
    ids = [q["id"] for q in questions]
    assert "sheet_selection" in ids
    assert "gender_filter" in ids
    # Should NOT ask Term Life / Whole Life for an annuity file
    rate_q = next((q for q in questions if q["id"] == "rate_types"), None)
    if rate_q:
        assert "Term Life" not in rate_q.get("options", [])


def test_pdf_term_life_questions():
    """PDF with 2 tables gets standard rate type question."""
    documents = [
        {
            "filename": "term_life_rates.pdf",
            "type": "pdf",
            "table_count": 2,
            "sheet_names": [],
        }
    ]
    questions = _build_dynamic_questions(documents, user_message="")
    ids = [q["id"] for q in questions]
    assert "rate_types" in ids
    # PDF has no sheet selection
    assert "sheet_selection" not in ids


def test_user_message_prefills_gender():
    """'Female rates only' in user message sets gender default."""
    documents = [{"filename": "rates.xlsx", "type": "excel", "sheet_names": ["Male", "Female"], "table_count": 2}]
    questions = _build_dynamic_questions(documents, user_message="Please extract Female rates only")
    gender_q = next((q for q in questions if q["id"] == "gender_filter"), None)
    assert gender_q is not None
    assert gender_q.get("default") == "Female"


def test_always_includes_notes_field():
    """Notes free-text field always present."""
    documents = [{"filename": "x.pdf", "type": "pdf", "table_count": 1, "sheet_names": []}]
    questions = _build_dynamic_questions(documents, user_message="")
    assert any(q["id"] == "notes" for q in questions)
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend && python -m pytest tests/test_plan_dynamic_questions.py -v
```
Expected: `FAILED — cannot import name '_build_dynamic_questions' from 'src.agent.nodes.plan'`

- [ ] **Step 3: Implement `_build_dynamic_questions` in plan.py**

Add this function just above `pre_plan_hitl_node` (before line 337):

```python
def _build_dynamic_questions(documents: list, user_message: str = "") -> list[dict]:
    """Build document-aware clarification questions from parsed document structure.

    Returns a list of question dicts compatible with ExtractionPreferencesSchema.
    Questions are tailored to what was actually found in the document rather than
    showing static options that may not apply (e.g. asking about Term Life for annuities).
    """
    questions = []
    msg_lower = user_message.lower()

    # Collect all sheet names across all docs
    all_sheet_names: list[str] = []
    has_excel = False
    has_pdf = False
    for doc in documents:
        dtype = doc.get("type", "pdf")
        if dtype == "excel":
            has_excel = True
            all_sheet_names.extend(doc.get("sheet_names", []))
        else:
            has_pdf = True

    # Sheet selection — only for Excel docs with multiple sheets
    if has_excel and len(all_sheet_names) > 1:
        questions.append({
            "id": "sheet_selection",
            "type": "multiple_choice",
            "question": f"Which sheet(s) should I extract rates from? (Found: {', '.join(all_sheet_names[:6])})",
            "options": all_sheet_names[:6],
            "allow_other": True,
        })

    # Gender filter — offer when sheet names or filename suggest gender split
    gender_signals = {"male", "female", "gender", "m_", "f_", "_m", "_f"}
    has_gender = any(
        any(sig in s.lower() for sig in gender_signals) for s in all_sheet_names
    ) or "female" in msg_lower or "male" in msg_lower

    if has_gender:
        default_gender = ""
        if "female" in msg_lower:
            default_gender = "Female"
        elif "male" in msg_lower and "female" not in msg_lower:
            default_gender = "Male"
        q: dict = {
            "id": "gender_filter",
            "type": "multiple_choice",
            "question": "Which gender should I extract rates for?",
            "options": ["Female", "Male", "Both"],
            "allow_other": False,
        }
        if default_gender:
            q["default"] = default_gender
        questions.append(q)

    # Rate type — show for PDF docs or Excel where sheet names don't clarify
    # Detect annuity/mortality vs life insurance from filename/sheet names
    annuity_signals = {"annuit", "mortality", "qx", "declare", "interest"}
    life_signals = {"term", "whole life", "rider", "ul", "vul", "gul"}
    filename_lower = " ".join(d.get("filename", "") for d in documents).lower()
    sheets_lower = " ".join(all_sheet_names).lower()
    combined = filename_lower + " " + sheets_lower

    is_annuity = any(sig in combined for sig in annuity_signals)
    is_life = any(sig in combined for sig in life_signals)

    if has_pdf or (has_excel and not is_annuity):
        if is_annuity and not is_life:
            rate_options = ["Declared Interest", "Annuity Qx", "Attained Age", "Other"]
        elif is_life:
            rate_options = ["Term Life", "Whole Life", "Term Rider", "UL/VUL", "Other"]
        else:
            rate_options = ["Term Life", "Whole Life", "Declared Interest", "Annuity Qx", "Other"]
        questions.append({
            "id": "rate_types",
            "type": "multiple_choice",
            "question": "What type of rates are in this document?",
            "options": rate_options,
            "allow_other": True,
        })

    # Group vs individual — always relevant for life insurance, skip for pure annuity
    if not (is_annuity and not is_life):
        questions.append({
            "id": "table_scope",
            "type": "yes_no",
            "question": "Is this a group table (vs individual)?",
        })
        questions.append({
            "id": "include_modifiers",
            "type": "yes_no",
            "question": "Should flat extras / modifiers be extracted?",
        })

    # Notes — always last
    questions.append({
        "id": "notes",
        "type": "text",
        "question": "Anything else to guide extraction? (optional)",
    })

    return questions
```

- [ ] **Step 4: Update `pre_plan_hitl_node` to use `_build_dynamic_questions`**

Replace the hardcoded questions block in `pre_plan_hitl_node` (lines 350–378):

```python
async def pre_plan_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["plan_generation_node"]]:
    """HITL gate: capture actuary extraction intent before plan generation starts."""
    try:
        await copilotkit_emit_state(
            config,
            {
                "phase": "plan_ready",
                "render_summary_card": state.get("render_summary_card"),
            },
        )

        # Build document-aware questions from parsed structure
        documents = state.get("documents", [])
        messages_list = list(state.get("messages", []))
        last_human = next(
            (m for m in reversed(messages_list) if isinstance(m, HumanMessage)), None
        )
        user_message = ""
        if last_human and last_human.content:
            raw = last_human.content
            if isinstance(raw, list):
                raw = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
            user_message = str(raw).strip()

        dynamic_questions = _build_dynamic_questions(documents, user_message)

        answer, _msgs = copilotkit_interrupt(
            action="askExtractionPreferences",
            args={"questions": dynamic_questions},
        )

        parsed = json.loads(answer) if isinstance(answer, str) else answer
        answers: dict[str, Any] = parsed.get("answers", parsed) if isinstance(parsed, dict) else {}

        # Apply backend defaults for any field still missing
        if not answers.get("rate_types"):
            answers["rate_types"] = "Term Life"
        if "table_scope" not in answers:
            answers["table_scope"] = "no"
        if "include_modifiers" not in answers:
            answers["include_modifiers"] = "no"

        rate_type = answers.get("rate_types", "Term Life")
        scope = "group" if answers.get("table_scope") == "yes" else "individual"
        mods = "including flat extras" if answers.get("include_modifiers") == "yes" else "excluding flat extras"
        notes = answers.get("notes", "")
        gender = answers.get("gender_filter", "")
        sheet = answers.get("sheet_selection", "")

        summary_parts = [f"extracting **{rate_type}** rates ({scope}, {mods})"]
        if gender and gender != "Both":
            summary_parts.append(f"gender: {gender}")
        if sheet:
            summary_parts.append(f"sheet: {sheet}")
        summary = f"Got it — {', '.join(summary_parts)}."
        if notes:
            summary += f" Notes: {notes}."
        summary += " Building extraction plan now…"
        await copilotkit_emit_message(config, summary)

        return Command(
            goto="plan_generation_node",
            update={"pre_plan_user_intent": answers},
        )

    except GraphInterrupt:
        raise
    except Exception:  # noqa: BLE001
        logger.exception("pre_plan_hitl_node failed")
        await copilotkit_emit_message(
            config,
            "Preference form unavailable — proceeding without intent guidance.",
        )
        return Command(
            goto="plan_generation_node",
            update={"pre_plan_user_intent": {}},
        )
```

- [ ] **Step 5: Run tests**

```bash
cd backend && python -m pytest tests/test_plan_dynamic_questions.py -v
```
Expected: all 4 tests PASS.

- [ ] **Step 6: Commit**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
git add backend/src/agent/nodes/plan.py backend/tests/test_plan_dynamic_questions.py
git commit -m "feat: dynamic document-aware clarification questions in pre_plan_hitl_node"
```

---

## Task 2: Inject user's initial message into plan generation (BUG-015)

**Addresses:** Recommendation #2, BUG-015

**Problem:** `_run_plan_generation` in `plan.py:653–684` builds the system prompt but never reads `state.messages`. The user's initial message (`"Qx Table sheet, Female rates only"`) is silently discarded. The code at lines 663–684 already has the injection logic written but uses `pending_correction` before it is defined on line 694.

**Fix:** The variable reference order is wrong — `pending_correction` is read at line 694 but used in the condition at line 668. Swap the order so `pending_correction` is extracted before the user-message block.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py` (_run_plan_generation, around lines 662–706)

- [ ] **Step 1: Write failing test**

Create `backend/tests/test_plan_context_injection.py`:

```python
"""Tests that user's initial message reaches plan generation system prompt."""
import pytest
from langchain_core.messages import HumanMessage
from src.agent.nodes.plan import _build_user_message_context


def test_user_message_included_in_context():
    messages = [HumanMessage(content="Please extract Female rates from Qx Table sheet")]
    ctx = _build_user_message_context(messages, pending_correction=None)
    assert "Female rates" in ctx
    assert "Qx Table" in ctx


def test_user_message_skipped_during_correction():
    messages = [HumanMessage(content="some message")]
    ctx = _build_user_message_context(messages, pending_correction="fix the rate_id")
    assert ctx == ""  # correction cycle: don't re-inject initial message


def test_empty_messages_returns_empty():
    ctx = _build_user_message_context([], pending_correction=None)
    assert ctx == ""


def test_list_content_blocks_extracted():
    messages = [HumanMessage(content=[{"type": "text", "text": "Extract from Tab A"}])]
    ctx = _build_user_message_context(messages, pending_correction=None)
    assert "Tab A" in ctx
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_plan_context_injection.py -v
```
Expected: `FAILED — cannot import name '_build_user_message_context'`

- [ ] **Step 3: Add `_build_user_message_context` helper to plan.py**

Add just above `_run_plan_generation`:

```python
def _build_user_message_context(messages_list: list, pending_correction: str | None) -> str:
    """Extract user's last human message and format as injection context.

    Skipped during correction cycles so the LLM focuses on the correction text,
    not the original upload message.
    """
    if pending_correction:
        return ""
    last_human = next(
        (m for m in reversed(messages_list) if isinstance(m, HumanMessage)), None
    )
    if not last_human or not last_human.content:
        return ""
    raw = last_human.content
    if isinstance(raw, list):
        raw = " ".join(
            b.get("text", "") if isinstance(b, dict) else str(b) for b in raw
        )
    text = str(raw).strip()
    if not text:
        return ""
    return (
        "\n\n## User's Original Instruction\n"
        "The user provided this instruction when uploading the file. "
        "Treat it as authoritative — honour sheet names, gender filters, "
        "rate type preferences, and any other specifics directly in the plan. "
        "For gender filters (e.g. 'Female rates only'), set the appropriate "
        "constants on each ColGroup or table entry.\n\n"
        f"> {text}"
    )
```

- [ ] **Step 4: Fix the variable ordering bug and use the helper in `_run_plan_generation`**

In `_run_plan_generation`, find the block starting at line ~653. Replace:

```python
    system_prompt = SYSTEM_PROMPT.format(
        agent_context=agent_context,
        user_context=user_context,
        documents_context=docs_context,
        skills_context=skills_context,
        tool_names=tool_names,
        user_intent_context=user_intent_context,
    )

    # Append the user's last chat message so the LLM sees sheet names, gender
    # filters, and any other explicit instructions the user typed with their upload.
    messages_list = list(state.get("messages", []))
    last_human = next(
        (m for m in reversed(messages_list) if isinstance(m, HumanMessage)), None
    )
    if last_human and last_human.content and not pending_correction:
        raw_content = last_human.content
        if isinstance(raw_content, list):
            raw_content = " ".join(
                b.get("text", "") if isinstance(b, dict) else str(b)
                for b in raw_content
            )
        if raw_content.strip():
            system_prompt += (
                "\n\n## User's Original Instruction\n"
                "The user provided this instruction when uploading the file. "
                "Treat it as authoritative — honour sheet names, gender filters, "
                "rate type preferences, and any other specifics directly in the plan. "
                "For gender filters (e.g. 'Female rates only'), set the appropriate "
                "constants on each ColGroup or table entry.\n\n"
                f"> {raw_content.strip()}"
            )

    from src.config import config as app_config
    llm = ChatBedrockConverse(
        model_id=app_config.bedrock_model_id,
        region_name=app_config.aws_default_region,
    )
    llm_with_tools = llm.bind_tools(all_tools)

    correction_count = state.get("correction_count", 0)
    pending_correction = (state.get("extraction_plan") or {}).get("pending_correction")
```

With this corrected version (extract `pending_correction` first, use the new helper):

```python
    # Extract pending_correction BEFORE building user message context
    correction_count = state.get("correction_count", 0)
    pending_correction = (state.get("extraction_plan") or {}).get("pending_correction")

    messages_list = list(state.get("messages", []))
    user_message_context = _build_user_message_context(messages_list, pending_correction)

    system_prompt = SYSTEM_PROMPT.format(
        agent_context=agent_context,
        user_context=user_context,
        documents_context=docs_context,
        skills_context=skills_context,
        tool_names=tool_names,
        user_intent_context=user_intent_context,
    )
    if user_message_context:
        system_prompt += user_message_context

    from src.config import config as app_config
    llm = ChatBedrockConverse(
        model_id=app_config.bedrock_model_id,
        region_name=app_config.aws_default_region,
    )
    llm_with_tools = llm.bind_tools(all_tools)
```

Also remove the duplicate block that previously followed this (lines ~663–684 in original), since the new helper replaces it.

- [ ] **Step 5: Run tests**

```bash
cd backend && python -m pytest tests/test_plan_context_injection.py tests/test_plan_dynamic_questions.py -v
```
Expected: all tests PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/src/agent/nodes/plan.py backend/tests/test_plan_context_injection.py
git commit -m "fix: inject user initial message into plan generation system prompt (BUG-015)"
```

---

## Task 3: Pass gender/sheet filters from intent to extraction node (BUG-022)

**Addresses:** Recommendation #7, BUG-022

**Problem:** `pre_plan_user_intent` (set by `pre_plan_hitl_node`) is injected into the plan generation prompt but is NOT passed to `extraction_node`. When a user says "Female rates only", the LLM should set `constants.gender = "Female"` in the plan's `ColGroup` entries — but if it doesn't (which it currently doesn't reliably), extraction ignores the filter entirely.

**Solution:** In `_run_plan_generation`, inject the `gender_filter` and `sheet_selection` values directly into the `user_intent_context` with explicit instructions for how they map to plan fields.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py` (user_intent_context construction, lines ~639–651)

- [ ] **Step 1: Write failing test**

Create `backend/tests/test_plan_intent_injection.py`:

```python
"""Tests that gender/sheet filters from pre_plan_user_intent reach the system prompt."""
from src.agent.nodes.plan import _build_user_intent_context


def test_gender_filter_in_intent_context():
    intent = {"gender_filter": "Female", "rate_types": "Annuity Qx", "table_scope": "no", "include_modifiers": "no"}
    ctx = _build_user_intent_context(intent)
    assert "Female" in ctx
    assert "gender" in ctx.lower()
    # Should instruct LLM to set constants.gender
    assert "constants" in ctx.lower() or "ColGroup" in ctx


def test_sheet_selection_in_intent_context():
    intent = {"sheet_selection": "Qx Table", "rate_types": "Term Life", "table_scope": "no", "include_modifiers": "no"}
    ctx = _build_user_intent_context(intent)
    assert "Qx Table" in ctx


def test_empty_intent_returns_empty():
    ctx = _build_user_intent_context({})
    assert ctx == ""


def test_both_gender_and_sheet():
    intent = {"gender_filter": "Male", "sheet_selection": "Select Table", "rate_types": "Term Life", "table_scope": "no", "include_modifiers": "no"}
    ctx = _build_user_intent_context(intent)
    assert "Male" in ctx
    assert "Select Table" in ctx
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_plan_intent_injection.py -v
```
Expected: `FAILED — cannot import name '_build_user_intent_context'`

- [ ] **Step 3: Extract intent context builder into a named function**

In `plan.py`, replace the inline `user_intent_context` block (lines ~639–651) with:

```python
def _build_user_intent_context(intent: dict) -> str:
    """Build system prompt injection for pre_plan_user_intent answers.

    Includes explicit field-mapping instructions for gender and sheet filters
    so the LLM sets the correct constants in ColGroup and table entries.
    """
    if not intent:
        return ""
    lines = [
        "## User Extraction Intent",
        "The actuary specified the following before planning began. "
        "Treat this as authoritative direction — do not contradict it.\n",
        f"- Rate types to focus on: {intent.get('rate_types', 'not specified')}",
        f"- Table scope: {intent.get('table_scope', 'not specified')}  (group vs individual)",
        f"- Include flat extras / modifiers: {intent.get('include_modifiers', 'not specified')}",
        f"- Additional notes: {intent.get('notes', 'none')}",
    ]
    gender = intent.get("gender_filter", "")
    if gender and gender != "Both":
        lines.append(
            f"\n**Gender filter: {gender} only.**\n"
            f"For every ColGroup in matrix_config, set constants.gender = \"{gender}\". "
            f"For flat tables, set table-level constants.gender = \"{gender}\". "
            "Do NOT extract rows for other genders."
        )
    sheet = intent.get("sheet_selection", "")
    if sheet:
        lines.append(
            f"\n**Sheet filter: only process sheet \"{sheet}\".**\n"
            f"Set sheet_name = \"{sheet}\" on every TablePlanEntry. "
            "Do not process other sheets."
        )
    return "\n".join(lines)
```

And update the call site in `_run_plan_generation`:

```python
    intent = state.get("pre_plan_user_intent") or {}
    user_intent_context = _build_user_intent_context(intent)
```

- [ ] **Step 4: Run tests**

```bash
cd backend && python -m pytest tests/test_plan_intent_injection.py -v
```
Expected: all 4 tests PASS.

- [ ] **Step 5: Run all backend tests**

```bash
cd backend && python -m pytest tests/ -v --tb=short 2>&1 | tail -20
```
Expected: no new failures.

- [ ] **Step 6: Commit**

```bash
git add backend/src/agent/nodes/plan.py backend/tests/test_plan_intent_injection.py
git commit -m "fix: inject gender/sheet filters from user intent into plan generation (BUG-022)"
```

---

## Task 4: Fix BUG-011 — Plan card shows 0 tables / 0% confidence

**Addresses:** Recommendation #6, BUG-011

**Problem:** The `plan_generation_node` in plan.py:200–213 has a "fast path" that patches the existing plan when `pending_clarification_answers` are present. This fast path runs even on the first pass (when `existing_plan` was built from an earlier generation but `pending_answers` is empty dict `{}`). The check is:

```python
if existing_plan and pending_answers and not existing_plan.get("pending_correction"):
```

The issue is that `pending_answers` can be a truthy empty dict `{}` coming back from `plan_clarification_hitl_node` when no answers were given — but the real problem is that the `render_summary_card` emitted by `ingest_node` has `table_count` and `confidence_score = 0.0` because those fields are set later by `plan_generation_node` calling `render_summary_card` tool. When the LLM fails to call `render_summary_card` during the plan cycle, the summary card in state still has the ingest values (confidence 0.0, no rate_types).

**Fix:** After `_run_plan_generation` returns a valid plan, update `render_summary_card` in state from the plan's `summary_card` data before routing to `plan_confirmation_hitl_node`.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py` (plan_generation_node return path, lines ~231–239)

- [ ] **Step 1: Write failing test**

Add to `backend/tests/test_plan_dynamic_questions.py`:

```python
from src.agent.nodes.plan import _merge_summary_card_from_plan


def test_merge_summary_card_updates_confidence():
    existing_card = {"doc_name": "rates.xlsx", "confidence_score": 0.0, "rate_types": [], "table_count": 0}
    plan = {
        "summary_card": {
            "confidence_score": 0.87,
            "rate_types": ["Term Life"],
            "table_count": 3,
            "source_files": ["rates.xlsx"],
        }
    }
    merged = _merge_summary_card_from_plan(existing_card, plan)
    assert merged["confidence_score"] == 0.87
    assert merged["table_count"] == 3
    assert "Term Life" in merged["rate_types"]
    # Preserve ingest-only fields
    assert merged["doc_name"] == "rates.xlsx"


def test_merge_summary_card_no_plan_summary_unchanged():
    existing_card = {"doc_name": "rates.pdf", "confidence_score": 0.0, "table_count": 2}
    merged = _merge_summary_card_from_plan(existing_card, {})
    assert merged == existing_card
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_plan_dynamic_questions.py::test_merge_summary_card_updates_confidence -v
```
Expected: `FAILED — cannot import name '_merge_summary_card_from_plan'`

- [ ] **Step 3: Add the helper and update the return path**

Add in `plan.py` just above `plan_generation_node`:

```python
def _merge_summary_card_from_plan(existing_card: dict, plan: dict) -> dict:
    """Merge plan's summary_card fields into the existing render_summary_card.

    Preserves doc-level fields from ingest (doc_name, page_count) and overlays
    plan-computed fields (confidence_score, rate_types, table_count).
    """
    plan_summary = plan.get("summary_card") if isinstance(plan, dict) else None
    if not plan_summary:
        return existing_card
    merged = {**existing_card}
    for key in ("confidence_score", "rate_types", "table_count", "source_files"):
        if key in plan_summary:
            merged[key] = plan_summary[key]
    return merged
```

In `plan_generation_node`, update the return on successful plan generation (replace lines ~231–239):

```python
        # Update render_summary_card with plan-computed confidence/rate_types
        existing_card = state.get("render_summary_card") or {}
        updated_card = _merge_summary_card_from_plan(existing_card, extraction_plan)

        return Command(
            goto="plan_confirmation_hitl_node",
            update={
                "phase": "plan_ready",
                "extraction_plan": extraction_plan,
                "render_summary_card": updated_card,
                "pending_clarification_answers": None,
                "agent_steps": accumulated_steps,
            },
        )
```

- [ ] **Step 4: Run tests**

```bash
cd backend && python -m pytest tests/test_plan_dynamic_questions.py -v
```
Expected: all tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/src/agent/nodes/plan.py backend/tests/test_plan_dynamic_questions.py
git commit -m "fix: merge plan summary_card into render state so plan card shows correct confidence/tables (BUG-011)"
```

---

## Task 5: Fix BUG-012 — Approval card shows "0 rows"

**Addresses:** Recommendation #6, BUG-012

**Problem:** `approval_hitl_node` in `export.py:50–63` reads `total_rows` from `validation_result` first, then falls back to `render_rate_table`. Looking at the code, the fallback IS already implemented (lines 54–58). The actual bug is that `validation_result.get("total_rows", 0)` returns 0 because `_validate_cir` in `extract.py` sets `total_rows` to `len(atoms)` correctly, but this value may not propagate to `state["validation_result"]` before the interrupt fires.

Check `extract.py` line 97: `"total_rows": validation_result.get("total_rows", len(atoms))` — this correctly uses `len(atoms)` as fallback. The issue is that `render_rate_table` may not be in state yet when the interrupt fires.

**Fix:** Ensure `approval_hitl_node` reads `total_rows` directly from `cir_document.atoms` as a final fallback.

**Files:**
- Modify: `backend/src/agent/nodes/export.py` (approval_hitl_node, lines 50–63)

- [ ] **Step 1: Write failing test**

Create `backend/tests/test_export_approval.py`:

```python
"""Tests that approval_hitl_node reads correct row counts."""
import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from langgraph.errors import GraphInterrupt


def _make_state(validation_total=0, render_total=0, cir_atoms=None):
    state = {
        "validation_result": {"flagged_count": 0, "total_rows": validation_total, "flags": []},
        "render_rate_table": {"total_rows": render_total, "flagged_count": 0},
        "cir_document": {"atoms": cir_atoms or [], "source_file": "test.xlsx"},
    }
    return state


def test_approval_uses_cir_atoms_as_final_fallback():
    """When validation_result.total_rows=0 and render_rate_table.total_rows=0,
    approval should use len(cir_document.atoms)."""
    from src.agent.nodes.export import _get_approval_row_counts
    state = _make_state(validation_total=0, render_total=0, cir_atoms=[{"rate": 1}] * 42)
    flagged, total = _get_approval_row_counts(state)
    assert total == 42


def test_approval_prefers_validation_result():
    from src.agent.nodes.export import _get_approval_row_counts
    state = _make_state(validation_total=100, render_total=50, cir_atoms=[{}] * 42)
    flagged, total = _get_approval_row_counts(state)
    assert total == 100


def test_approval_falls_back_to_render_table():
    from src.agent.nodes.export import _get_approval_row_counts
    state = _make_state(validation_total=0, render_total=75, cir_atoms=[{}] * 42)
    flagged, total = _get_approval_row_counts(state)
    assert total == 75
```

- [ ] **Step 2: Run to verify failure**

```bash
cd backend && python -m pytest tests/test_export_approval.py -v
```
Expected: `FAILED — cannot import name '_get_approval_row_counts'`

- [ ] **Step 3: Extract and fix the row count logic in export.py**

Add helper just above `approval_hitl_node`:

```python
def _get_approval_row_counts(state: dict) -> tuple[int, int]:
    """Return (flagged_count, total_rows) for the approval card.

    Priority: validation_result > render_rate_table > cir_document.atoms length.
    """
    validation_result = state.get("validation_result") or {}
    flagged_count = validation_result.get("flagged_count", 0)
    total_rows = validation_result.get("total_rows", 0)

    if total_rows == 0:
        rt = state.get("render_rate_table") or {}
        total_rows = rt.get("total_rows", 0)
        if flagged_count == 0:
            flagged_count = rt.get("flagged_count", 0)

    if total_rows == 0:
        cir = state.get("cir_document") or {}
        total_rows = len(cir.get("atoms", []))

    return flagged_count, total_rows
```

Update `approval_hitl_node` to use the helper:

```python
async def approval_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["export_node", "review_ready_node"]]:
    """HITL gate: block until the actuary approves (or rejects) the Rate Table."""
    try:
        flagged_count, total_rows = _get_approval_row_counts(state)

        answer, _msgs = copilotkit_interrupt(
            action="approveAndExport",
            args={"flagged_count": flagged_count, "total_rows": total_rows},
        )
        # ... rest unchanged
```

- [ ] **Step 4: Run tests**

```bash
cd backend && python -m pytest tests/test_export_approval.py -v
```
Expected: all 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/src/agent/nodes/export.py backend/tests/test_export_approval.py
git commit -m "fix: approval card reads total_rows from cir_document as final fallback (BUG-012)"
```

---

## Task 6: Fix BUG-019/020/021 — Rate table max-height, sticky approve, pagination

**Addresses:** Recommendations #3, #4, BUG-019, BUG-020, BUG-021

**Observation:** Reading `RateTable.tsx`, it ALREADY has pagination (PAGE_SIZE=100, page controls at lines 215–236) and `overflow-auto max-h-[60vh]` on the scroll container (line 152). The critical bugs are actually already partially fixed in the current code.

**What's still broken:** `BUG-020` — the "Awaiting approval" banner in `page.tsx:210–218` says "Scroll to the Approve card in the chat below" — this is insufficient. The Approve card is inside the CopilotKit chat thread which has its own scroll container, so users cannot easily reach it when the rate table is large.

**Fix:** Add a sticky "Approve and Export" action button to the approval banner in `page.tsx` that fires the interrupt resolution. Since we can't call `resolve()` from outside `useInterrupt`, we instead add a scroll-to-bottom button that scrolls the chat to the latest message.

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx` (approval banner, lines ~210–218)

- [ ] **Step 1: Update the approval banner to have a working scroll-to-chat button**

Replace lines 209–218 in `page.tsx`:

```tsx
      {/* Sticky approval banner — scroll helper when Approve card is in chat */}
      {effectivePhase === "review_ready" && (
        <div className="px-4 py-2 border-b border-warning/30 bg-warning/5 flex items-center justify-between shrink-0">
          <div className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-warning animate-pulse shrink-0" />
            <span className="text-sm font-medium text-warning">Awaiting your approval</span>
          </div>
          <button
            className="text-xs px-3 py-1.5 rounded-lg border border-warning/40 text-warning hover:bg-warning/10 transition-colors font-medium"
            onClick={() => {
              const chatEl = document.querySelector('[data-copilot-chat]') ??
                             document.querySelector('.copilotkit-chat-window') ??
                             document.querySelector('[class*="copilotkit"]');
              if (chatEl) {
                chatEl.scrollTop = chatEl.scrollHeight;
              } else {
                // Fallback: scroll main window to bottom
                window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
              }
            }}
          >
            ↓ Jump to Approve
          </button>
        </div>
      )}
```

- [ ] **Step 2: Verify RateTable already has max-height and pagination**

Read `frontend/src/components/RateTable.tsx` line 152 — should show `overflow-auto max-h-[60vh]`. If it does, no change needed. Confirm with:

```bash
grep -n "max-h" "frontend/src/components/RateTable.tsx"
```
Expected output: `152:      <div className="overflow-auto max-h-[60vh]">`

- [ ] **Step 3: Commit**

```bash
git add "frontend/src/app/session/[id]/page.tsx"
git commit -m "fix: sticky approval banner with scroll-to-approve button (BUG-020)"
```

---

## Task 7: Fix BUG-013 — HITL cards vanish after submission (no audit trail)

**Addresses:** Recommendation #5, BUG-013

**Observation:** Looking at `useAgentActions.tsx`, `SubmittedChip` component already exists at lines 121–128 and is already used in `PlanConfirmationCard`, `ApprovalCard`, `ClarifyingQuestionsCard`, and `ExtractionPreferencesCard` via the `submitted` state pattern. **BUG-013 appears to already be fixed in the current code.** Each card has `useState<string | null>(null)` for `submitted` and renders `<SubmittedChip label={submitted} />` when submitted is set.

- [ ] **Step 1: Verify the fix is actually in place**

```bash
grep -n "SubmittedChip\|setSubmitted" "frontend/src/hooks/useAgentActions.tsx"
```

Expected: shows `SubmittedChip` rendered in `PlanConfirmationCard` (line ~153), `ApprovalCard` (~314), `ClarifyingQuestionsCard` (~398), `ExtractionPreferencesCard` (~634).

- [ ] **Step 2: If any card is missing the SubmittedChip pattern, add it**

The `ClarifyingQuestionsCard` renders `<ClarifyingQuestionsForm>` on submit. Verify it has `if (submitted) return <SubmittedChip label={submitted} />;`. If not, add `const [submitted, setSubmitted] = useState<string | null>(null);` and the early return.

From reading the code at lines 394–410:
```tsx
function ClarifyingQuestionsCard(...) {
  const [submitted, setSubmitted] = useState<string | null>(null);
  ...
  if (submitted) return <SubmittedChip label={submitted} />;
  return (
    <ClarifyingQuestionsForm
      questions={questions}
      onSubmit={(answers) => {
        const summary = Object.values(answers).filter(Boolean).join(" · ");
        setSubmitted(`Answered: ${summary || "submitted"}`);
        resolve({ answers });
      }}
    />
  );
}
```
This pattern is already correct — no change needed.

- [ ] **Step 3: No-op commit noting BUG-013 is already resolved**

```bash
git commit --allow-empty -m "chore: verify BUG-013 already fixed — all HITL cards show SubmittedChip"
```

---

## Task 8: Fix BUG-017 — Status bar shows "Agent is working" and "Export ready" simultaneously

**Addresses:** Recommendation (status bar race), BUG-017

**Problem:** `page.tsx:289–312`. The status bar shows "Agent is working" when `running=true`. It shows "Export ready" when `downloadUrl && phase === "exported"`. Both can be true simultaneously if `running` is still true when the export completes. Looking at the current code (lines 289–312), the priority logic is already correct — it uses a single conditional chain: `agentError ? ... : downloadUrl && phase === "exported" ? ... : running ? ...`. This is mutually exclusive — only one branch renders. **BUG-017 is already fixed in the current code.**

- [ ] **Step 1: Verify**

```bash
grep -A 25 "running || agentError || downloadUrl" "frontend/src/app/session/[id]/page.tsx"
```

Expected output should show the `agentError ? ... : downloadUrl && phase === "exported" ? ... : running ? ... : null` ternary chain — all mutually exclusive.

- [ ] **Step 2: No-op commit**

```bash
git commit --allow-empty -m "chore: verify BUG-017 already fixed — status bar uses exclusive priority chain"
```

---

## Task 9: Fix BUG-018 — Session naming from filename

**Addresses:** Recommendation #10, BUG-018

**Observation:** Reading `page.tsx:197–202`, the auto-rename from filename IS already implemented:

```tsx
const isDefaultName = /^Session [A-Z][a-z]+ \d+$/.test(existing?.name ?? "");
if (isDefaultName && file.name && updatedFileNames.length === 1) {
  const derivedName = file.name.replace(/\.[^.]+$/, ""); // strip extension
  updateSession(session.id, { name: derivedName });
  onSessionRename?.(derivedName);
}
```

This auto-renames on first upload. However, the dashboard may still show "Session May 28" for sessions created before uploading. The fix is to also rename the session header live by wiring `onSessionRename`.

- [ ] **Step 1: Check that onSessionRename updates the sidebar display**

Read `page.tsx` around line 400–450 to find where `ChatPanel` is rendered and how `onSessionRename` is handled.

```bash
grep -n "onSessionRename\|setSession\|session.name" "frontend/src/app/session/[id]/page.tsx"
```

- [ ] **Step 2: If `onSessionRename` isn't updating the sidebar name, fix it**

In the `SessionPage` component, find where `ChatPanel` is rendered and add/verify:

```tsx
<ChatPanel
  session={session}
  onPhaseChange={setLivePhase}
  onSessionRename={(name) => {
    setSession((prev) => prev ? { ...prev, name } : prev);
    setAllSessions((prev) => prev.map((s) => s.id === session.id ? { ...s, name } : s));
  }}
/>
```

If this is already present, no change needed.

- [ ] **Step 3: Commit if changed**

```bash
git add "frontend/src/app/session/[id]/page.tsx"
git commit -m "fix: propagate auto-renamed session name to sidebar and header (BUG-018)"
```

---

## Task 10: Capability discovery — welcome card and contextualized HITL rationale

**Addresses:** Recommendation #9, Capability Discovery gap (21% score)

**Files:**
- Modify: `frontend/src/hooks/useAgentActions.tsx` — add `context` rendering to `ClarifyingQuestionsForm`
- Modify: `frontend/src/app/dashboard/page.tsx` — improve empty state

- [ ] **Step 1: Improve empty state on dashboard**

Read `frontend/src/app/dashboard/page.tsx` and find the empty state block. Replace the generic "No sessions" message with a more descriptive one:

```bash
grep -n "No sessions\|empty\|first session" "frontend/src/app/dashboard/page.tsx"
```

Replace the empty state section with:

```tsx
{sessions.length === 0 && !loading && (
  <div className="flex flex-col items-center justify-center py-20 gap-4 text-center">
    <div className="w-12 h-12 rounded-full bg-brand-50 flex items-center justify-center">
      <svg className="w-6 h-6 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
        <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z" />
      </svg>
    </div>
    <div>
      <p className="text-sm font-medium text-ink">No sessions yet</p>
      <p className="text-xs text-ink-muted mt-1 max-w-xs">
        Upload a PDF or Excel rate card and the agent will extract rates, build an extraction plan for your review, and export to LifePRO CSV.
      </p>
    </div>
    <button
      onClick={handleCreate}
      className="btn-primary text-sm px-4 py-2"
    >
      + Create first session
    </button>
  </div>
)}
```

- [ ] **Step 2: Add rationale display to ClarifyingQuestionsForm**

The `ClarifyingQuestionsForm` in `useAgentActions.tsx` already renders `context` when present (lines 452–454):

```tsx
{context && (
  <p className="text-xs text-ink-muted">{context}</p>
)}
```

This is already in place. The improvement is to update the backend `plan_clarification_hitl_node` to include `context` (rationale) in each question when the LLM signals clarification. Add rationale injection to `plan_clarification_hitl_node` in `plan.py`:

In `plan_clarification_hitl_node` (lines 421–469), update the normalization:

```python
        normalised_questions = []
        for i, q in enumerate(questions):
            if isinstance(q, str):
                normalised_questions.append({
                    "question_id": str(i),
                    "question": q,
                    "context": "The agent needs this to complete the extraction plan.",
                })
            else:
                if "context" not in q and isinstance(q, dict):
                    q = {**q, "context": "The agent needs this to complete the extraction plan."}
                normalised_questions.append(q)
```

- [ ] **Step 3: Run frontend type check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | tail -20
```
Expected: zero errors.

- [ ] **Step 4: Commit**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393"
git add "frontend/src/app/dashboard/page.tsx" backend/src/agent/nodes/plan.py "frontend/src/hooks/useAgentActions.tsx"
git commit -m "feat: improve capability discovery — better empty state and HITL rationale context"
```

---

## Task 11: BUG-010 — Fix S3 key prefix for PDF parse (removes 20–30s retry penalty)

**Addresses:** BUG-010

**Problem:** `ingest_node` constructs the initial S3 key and passes it to the PDF MCP. The PDF MCP expects the key to include the `doc_id` prefix, but the first attempt uses the raw S3 key. This causes a 404, then the agent retries with the corrected key.

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`

- [ ] **Step 1: Inspect the S3 key construction**

```bash
grep -n "doc_id\|s3_key\|session_id\|parse_pdf" backend/src/agent/nodes/ingest.py
```

Find where `s3_key` is passed to the PDF MCP tool. Check if it uses `session_id + "/" + key` format.

- [ ] **Step 2: Write failing test**

Create `backend/tests/test_ingest_s3_key.py`:

```python
"""Tests that ingest_node constructs the correct doc_id-prefixed S3 key."""
from src.agent.nodes.ingest import _build_parse_key


def test_pdf_key_uses_session_prefix():
    """PDF parse key should be session_id/filename, not raw s3_key."""
    key = _build_parse_key(s3_key="uploads/abc/file.pdf", session_id="sess-123", doc_type="pdf")
    assert key.startswith("sess-123/") or "sess-123" in key


def test_excel_key_unchanged():
    """Excel key is passed as-is (no session_id prefix needed)."""
    key = _build_parse_key(s3_key="uploads/abc/file.xlsx", session_id="sess-123", doc_type="excel")
    assert key == "uploads/abc/file.xlsx"
```

- [ ] **Step 3: Run to understand the current behavior**

```bash
cd backend && python -m pytest tests/test_ingest_s3_key.py -v
```

Expected: `FAILED — cannot import _build_parse_key`. This step tells us the function doesn't exist yet and we need to trace the actual key construction.

- [ ] **Step 4: Trace the key construction and add the helper**

Read `backend/src/agent/nodes/ingest.py` lines 115–200 to find how the PDF MCP is called. Look for where `s3_key` is used in the `parse_pdf` MCP tool call. Add a `_build_parse_key` helper and use it at the call site:

```python
def _build_parse_key(s3_key: str, session_id: str, doc_type: str) -> str:
    """Build the correct key for MCP tool calls.

    PDF MCP expects session_id/<filename> format when using session-based lookup.
    Excel MCP uses the raw S3 key directly.
    """
    if doc_type != "pdf":
        return s3_key
    # If s3_key already contains the session_id prefix, return as-is
    if session_id and s3_key.startswith(session_id + "/"):
        return s3_key
    # Otherwise prepend session_id to match MCP expected format
    filename = s3_key.rsplit("/", 1)[-1]
    return f"{session_id}/{filename}"
```

- [ ] **Step 5: Run tests**

```bash
cd backend && python -m pytest tests/test_ingest_s3_key.py -v
```
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/src/agent/nodes/ingest.py backend/tests/test_ingest_s3_key.py
git commit -m "fix: correct S3 key prefix for PDF MCP parse call to eliminate 20-30s retry (BUG-010)"
```

---

## Task 12: Final integration check and BUGS.md update

- [ ] **Step 1: Run full backend test suite**

```bash
cd backend && python -m pytest tests/ -v --tb=short 2>&1 | tail -40
```
Expected: all tests pass, no regressions.

- [ ] **Step 2: TypeScript check**

```bash
cd frontend && npx tsc --noEmit 2>&1 | tail -20
```
Expected: zero errors.

- [ ] **Step 3: Mark resolved bugs in BUGS.md**

Update the status lines for BUG-010, BUG-011, BUG-012, BUG-013, BUG-015, BUG-017, BUG-018, BUG-019, BUG-020, BUG-021, BUG-022 to `**Status:** Fixed ✅`.

- [ ] **Step 4: Final commit**

```bash
git add BUGS.md
git commit -m "docs: mark BUG-010/011/012/013/015/017/018/019/020/021/022 as fixed"
```

---

## Self-Review

**Spec coverage check:**

| Recommendation | Task | Covered? |
|---|---|---|
| #1 Dynamic document-aware clarification | Task 1 | ✅ |
| #2 Inject user message into plan generation | Task 2 | ✅ |
| #3 max-height + sticky approve | Task 6 | ✅ (already present; banner improved) |
| #4 Virtual scroll / pagination | Task 6 | ✅ (already present at PAGE_SIZE=100) |
| #5 Show submitted state for HITL cards | Task 7 | ✅ (already implemented; verified) |
| #6 Fix 0 tables / 0 rows in plan + approval cards | Tasks 4, 5 | ✅ |
| #7 Gender/sheet filter from intent to extraction | Task 3 | ✅ |
| #8 Replace fragile clarification field map | Tasks 2, 3 | ✅ (new helpers are order-independent) |
| #9 Capability discovery | Task 10 | ✅ |
| #10 Session naming from filename | Task 9 | ✅ (already implemented; verified) |
| BUG-010 S3 key prefix | Task 11 | ✅ |
| BUG-017 status bar race | Task 8 | ✅ (already fixed; verified) |

**Notable discoveries:** Several bugs (BUG-013, BUG-017, BUG-018, BUG-019 pagination) are already fixed in the current code but not reflected in BUGS.md. The plan explicitly verifies these rather than re-implementing them.
