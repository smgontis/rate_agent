# Theme 2 — Dynamic Clarification Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the hardcoded clarification fast-path with a fully dynamic schema-driven loop: LLM emits typed questions (confirmation vs resolution, mandatory fields, proposed values, confidence gate), backend enforces mandatory fields, frontend renders the correct widget per question type, and the loop only stops when confidence ≥ 0.90 AND needs_clarification = False for every table.

**Architecture:**
- Backend: Extend `ask_clarifying_questions` tool schema with `question_type`, `field`, `proposed_value`, `required`. Remove `_CLARIFICATION_FIELD_MAP` fast-path. Add mandatory field injection (rate_id, rate_type always in Round 1). Add confidence gate in loop-stopping condition. Fix B11 (`_ui` NameError in `plan_generation_node`). Fix B5 (agent_steps reset per phase).
- Frontend: Extend `ClarifyQuestion` interface with new fields. Render confirmation widget (pre-selected proposed value) vs resolution widget (blank input). Disable Skip/Submit until mandatory fields filled. Dynamic card header ("Confirm my plan" vs "Clarification needed").
- All CopilotKit interrupt/state interactions follow `copilotkit-agui` skill: `copilotkit_emit_state` → STATE_SNAPSHOT, `copilotkit_interrupt` → HITL pause/resume via AG-UI protocol.
- All LangGraph HITL patterns follow `langgraph-human-in-the-loop` skill: side effects before `interrupt()` are idempotent (`emit_state` is safe), `Command(resume=...)` resumes, node re-executes from top on resume.

**Tech Stack:** Python 3.12 / LangGraph 1.0.1 / copilotkit 0.1.74 / Next.js 16 / React 19 / CopilotKit 1.56.3 / TypeScript

---

## Gaps Covered

| Gap | Description |
|-----|-------------|
| B4 | Remove `_CLARIFICATION_FIELD_MAP` fast-path — bypasses dynamic loop |
| B5 | `agent_steps` accumulates across phases — reset at start of each phase node |
| B7 | Clarification questions missing `field`, `question_type`, `proposed_value`, `required` |
| B8 | Mandatory fields (`rate_id`, `rate_type`) not backend-enforced in Round 1 |
| B9 | No confidence gate — loop should require confidence ≥ 0.90 to stop |
| B11 | `_ui` NameError in `plan_generation_node` line 388 (`_ui.get(...)` → `state.get(...)`) |
| F1 | `ClarifyQuestion` interface missing `field`, `question_type`, `proposed_value`, `required` |
| F2 | Skip button always enabled — must be disabled until mandatory fields filled |
| F3 | No confirmation question widget (pre-selected proposed value) |
| F4 | Card header always "Clarification needed" — should be "Confirm my plan" when all confirmations |

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/tools/agent_tools.py` | Extend `ask_clarifying_questions` schema: add `question_type`, `field`, `proposed_value`, `required` |
| `backend/src/agent/nodes/plan.py` | Remove `_CLARIFICATION_FIELD_MAP` + fast-path; fix B11 `_ui` ref; fix B5 steps reset; add mandatory field injection; add confidence gate |
| `backend/src/agent/nodes/plan.py` (`plan_clarification_hitl_node`) | Pass new question fields through to interrupt args |
| `frontend/src/components/ClarificationCard.tsx` | Extend `ClarifyQuestion`, confirmation widget, mandatory gate on Skip/Submit, dynamic header |
| `backend/tests/test_clarification_loop.py` | New: mandatory field injection, confidence gate, fast-path removal tests |
| `frontend/src/components/ClarificationCard.test.tsx` | New: Skip disabled, Submit disabled, header switching, confirmation widget tests |

---

## Task 1: Extend ask_clarifying_questions tool schema (B7)

**Why first:** `plan.py` and the frontend both depend on the new question fields. Define the contract here before implementing either side.

**Files:**
- Modify: `backend/src/agent/tools/agent_tools.py`
- Test: `backend/tests/test_clarification_loop.py` (create)

The current tool docstring describes `question_id`, `question`, `context`, `table_id`, `options`. We need four new fields the LLM must populate:

| Field | Type | Purpose |
|-------|------|---------|
| `question_type` | `"confirmation" \| "resolution"` | Confirmation = LLM has a proposed value; Resolution = LLM needs user input |
| `field` | `str` | Which CIR field this resolves: `"rate_id"`, `"rate_type"`, `"schema_type"`, `"gender"`, `"band"`, `"uw_class"` |
| `proposed_value` | `str \| None` | Only for confirmation questions — the value LLM proposes |
| `required` | `bool` | True for `rate_id` and `rate_type` — Skip button disabled until these are filled |

- [ ] **Step 1: Write the test**

```python
# backend/tests/test_clarification_loop.py
import json
from src.agent.tools.agent_tools import ask_clarifying_questions

def test_ask_clarifying_questions_returns_clarify_signal():
    questions = [
        {
            "question_id": "rate_id",
            "question": "What is the Rate ID?",
            "question_type": "resolution",
            "field": "rate_id",
            "required": True,
        }
    ]
    result = ask_clarifying_questions.invoke({"questions": questions})
    assert result.startswith("__CLARIFY__:")
    parsed = json.loads(result.split(":", 1)[1])
    assert parsed[0]["question_id"] == "rate_id"
    assert parsed[0]["required"] is True

def test_ask_clarifying_questions_confirmation_type():
    questions = [
        {
            "question_id": "schema_type",
            "question": "I detected AGE_DURATION — does that look right?",
            "question_type": "confirmation",
            "field": "schema_type",
            "proposed_value": "age_duration",
            "options": ["age_duration", "attained_age", "declared_interest"],
            "required": False,
        }
    ]
    result = ask_clarifying_questions.invoke({"questions": questions})
    parsed = json.loads(result.split(":", 1)[1])
    assert parsed[0]["question_type"] == "confirmation"
    assert parsed[0]["proposed_value"] == "age_duration"
```

- [ ] **Step 2: Run to verify they pass already** (tool just passes through — schema is in docstring only)

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py::test_ask_clarifying_questions_returns_clarify_signal tests/test_clarification_loop.py::test_ask_clarifying_questions_confirmation_type -v
```
Expected: PASS (the tool passes dicts through untouched — new fields are accepted)

- [ ] **Step 3: Update the tool docstring to document new fields**

In `backend/src/agent/tools/agent_tools.py`, replace the `ask_clarifying_questions` docstring:

```python
@tool
def ask_clarifying_questions(questions: list[dict]) -> str:
    """Batch clarifying questions for the actuary. Returns __CLARIFY__ signal for HITL interrupt.

    Each question must be a dict with:
      question_id (str): unique stable key, e.g. "rate_id", "schema_type", "gender"
      question (str): the question text shown to the actuary
      question_type (str): "confirmation" if LLM has a proposed value, "resolution" if unknown
      field (str): which CIR field this resolves: "rate_id", "rate_type", "schema_type",
                   "gender", "band", "uw_class", "duration", "effective_date", etc.
      proposed_value (str, optional): for confirmation questions only — the value LLM proposes
      required (bool): True for rate_id and rate_type — these are always mandatory
      context (str, optional): hint text shown below the question
      table_id (str, optional): which table this question relates to
      options (list[str], optional): if provided, render as pill buttons instead of text input.

    MANDATORY FIELDS — rate_id and rate_type MUST appear in every Round 1 call:
      - rate_id: always resolution (never inferred) — actuary owns this value
      - rate_type: always resolution — LifePRO segment code owned by actuary (PR, DB, CV, DI, CM)

    CONFIDENCE GATE — only call ask_clarifying_questions if confidence < 0.90 or
    any table still has needs_clarification=True. Do NOT ask questions if both gates pass.

    Example Round 1 (mandatory fields + schema detection):
      [{
        "question_id": "rate_id",
        "question": "What is the Rate ID for this extraction?",
        "question_type": "resolution",
        "field": "rate_id",
        "required": True
      }, {
        "question_id": "rate_type",
        "question": "What LifePRO rate type (segment code) applies?",
        "question_type": "resolution",
        "field": "rate_type",
        "required": True,
        "context": "e.g. PR, DB, CV, DI, CM"
      }, {
        "question_id": "schema_type",
        "question": "I detected the output schema as AGE_DURATION — does that look right?",
        "question_type": "confirmation",
        "field": "schema_type",
        "proposed_value": "age_duration",
        "options": ["age_duration", "attained_age", "declared_interest"],
        "required": False
      }]
    """
    return "__CLARIFY__:" + json.dumps(questions)
```

- [ ] **Step 4: Run tests again**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py -v
```
Expected: PASS

---

## Task 2: Fix B11 (_ui NameError) and B5 (agent_steps reset) in plan.py

**Why now:** B11 is a runtime crash — `plan_generation_node` line 388 references `_ui` which only exists inside `_run_plan_generation`. B5 causes steps from the parse phase to bleed into the plan phase panel. Both must be fixed before the loop logic changes.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_clarification_loop.py` (add tests)

**B11 details:** In `plan_generation_node`, around line 388:
```python
render_plan = _ui.get("render_extraction_plan") or state.get("render_extraction_plan")
```
`_ui` is a local variable inside `_run_plan_generation` — not in scope here. The Theme 1 subagent already fixed this to `state.get("render_extraction_plan")`. Verify the fix is in place.

**B5 details:** `_run_plan_generation` line 827:
```python
_steps: list[dict] = list(_ui.get("agent_steps", []))
```
This reads prior steps from the UI state dict passed in, which includes steps from the ingest phase. Each phase node must start with an empty steps list.

- [ ] **Step 1: Add tests**

```python
# Add to backend/tests/test_clarification_loop.py

def test_plan_generation_node_render_plan_uses_state_not_ui():
    """B11: render_extraction_plan must come from state, not from _ui (which is out of scope)."""
    import inspect
    import src.agent.nodes.plan as plan_mod
    source = inspect.getsource(plan_mod.plan_generation_node)
    # Must NOT reference _ui outside of _run_plan_generation
    # The assignment of render_plan must use state.get(...)
    assert '_ui.get("render_extraction_plan")' not in source
    assert 'state.get("render_extraction_plan")' in source

def test_run_plan_generation_resets_steps():
    """B5: _run_plan_generation must initialise _steps = [] not read from ui_state."""
    import inspect
    import src.agent.nodes.plan as plan_mod
    source = inspect.getsource(plan_mod._run_plan_generation)
    # Must NOT seed steps from ui_state["agent_steps"]
    assert '_ui.get("agent_steps"' not in source
    assert 'list(_ui.get("agent_steps"' not in source
```

- [ ] **Step 2: Run to see current state**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py::test_plan_generation_node_render_plan_uses_state_not_ui tests/test_clarification_loop.py::test_run_plan_generation_resets_steps -v
```

- [ ] **Step 3: Fix B11 if not already fixed**

In `plan_generation_node`, find the line:
```python
render_plan = _ui.get("render_extraction_plan") or state.get("render_extraction_plan")
```
Change to:
```python
render_plan = state.get("render_extraction_plan")
```

- [ ] **Step 4: Fix B5**

In `_run_plan_generation`, find:
```python
_steps: list[dict] = list(_ui.get("agent_steps", []))
```
Change to:
```python
_steps: list[dict] = []
```

- [ ] **Step 5: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py -v
```
Expected: All pass

---

## Task 3: Remove fast-path and add mandatory field injection + confidence gate (B4, B8, B9)

**Context:**
- **B4:** The `_CLARIFICATION_FIELD_MAP` fast-path (lines 133–168) patches `rate_id`/`rate_type`/`issue_year` by question index (0→rate_id, 1→rate_type) — completely bypasses the dynamic loop. Must be deleted.
- **B8:** Backend must guarantee `rate_id` and `rate_type` appear in every Round 1 call. The LLM prompt will instruct this, but backend also inspects the questions list and injects them if missing.
- **B9:** Loop stops only when `needs_clarification=False` AND `confidence >= 0.90` for every table. Currently only `needs_clarification` is checked.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_clarification_loop.py` (add tests)

Per `langgraph-human-in-the-loop` skill: the HITL node calls `interrupt()` and the graph re-runs from the top of that node on resume. Removing the fast-path means every clarification answer goes back through a full LLM pass — this is correct by design (LLM re-evaluates with updated answers).

- [ ] **Step 1: Write tests**

```python
# Add to backend/tests/test_clarification_loop.py
import json

def test_fast_path_removed():
    """B4: _CLARIFICATION_FIELD_MAP and _patch_plan_with_clarifications must not exist."""
    import src.agent.nodes.plan as plan_mod
    assert not hasattr(plan_mod, "_CLARIFICATION_FIELD_MAP")
    assert not hasattr(plan_mod, "_patch_plan_with_clarifications")

def test_mandatory_fields_injected_when_missing():
    """B8: if LLM omits rate_id or rate_type from questions, backend must inject them."""
    from src.agent.nodes.plan import _ensure_mandatory_questions
    # LLM only asked about schema_type — rate_id and rate_type missing
    questions = [
        {"question_id": "schema_type", "question": "Schema?", "question_type": "confirmation",
         "field": "schema_type", "proposed_value": "age_duration", "required": False}
    ]
    result = _ensure_mandatory_questions(questions)
    fields = [q["field"] for q in result]
    assert "rate_id" in fields
    assert "rate_type" in fields

def test_mandatory_fields_not_duplicated_when_present():
    """B8: if LLM already included rate_id and rate_type, do not add duplicates."""
    from src.agent.nodes.plan import _ensure_mandatory_questions
    questions = [
        {"question_id": "rate_id", "question": "Rate ID?", "question_type": "resolution",
         "field": "rate_id", "required": True},
        {"question_id": "rate_type", "question": "Rate type?", "question_type": "resolution",
         "field": "rate_type", "required": True},
    ]
    result = _ensure_mandatory_questions(questions)
    rate_id_count = sum(1 for q in result if q["field"] == "rate_id")
    rate_type_count = sum(1 for q in result if q["field"] == "rate_type")
    assert rate_id_count == 1
    assert rate_type_count == 1

def test_confidence_gate_fires_clarification_when_low_confidence():
    """B9: loop must continue if confidence < 0.90 even when needs_clarification=False."""
    from src.agent.nodes.plan import _needs_another_round
    plan = {
        "tables": [
            {"needs_clarification": False, "confidence": 0.85}
        ]
    }
    assert _needs_another_round(plan) is True

def test_confidence_gate_stops_loop_when_both_pass():
    """B9: loop stops when confidence >= 0.90 AND needs_clarification=False."""
    from src.agent.nodes.plan import _needs_another_round
    plan = {
        "tables": [
            {"needs_clarification": False, "confidence": 0.92}
        ]
    }
    assert _needs_another_round(plan) is False

def test_confidence_gate_any_table_unclear_continues():
    """B9: if any table has needs_clarification=True, loop must continue."""
    from src.agent.nodes.plan import _needs_another_round
    plan = {
        "tables": [
            {"needs_clarification": False, "confidence": 0.95},
            {"needs_clarification": True, "confidence": 0.91},
        ]
    }
    assert _needs_another_round(plan) is True
```

- [ ] **Step 2: Run to verify they fail**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py -k "fast_path or mandatory or confidence" -v
```
Expected: `test_fast_path_removed` FAIL (fast-path still exists), `test_mandatory_fields_*` FAIL (`_ensure_mandatory_questions` not defined), `test_confidence_gate_*` FAIL (`_needs_another_round` not defined)

- [ ] **Step 3: Delete fast-path from plan.py**

Remove these lines entirely from `backend/src/agent/nodes/plan.py`:
1. The `_CLARIFICATION_FIELD_MAP` dict (lines 132–137)
2. The `_patch_plan_with_clarifications` function (lines 140–168)
3. The fast-path block in `plan_generation_node` (the `if existing_plan and pending_answers and not existing_plan.get("pending_correction"):` block, roughly lines 344–363)

- [ ] **Step 4: Add _ensure_mandatory_questions helper**

Add after the `_CLARIFICATION_FIELD_MAP` deletion point:

```python
_MANDATORY_FIELDS = [
    {
        "question_id": "rate_id",
        "question": "What is the Rate ID for this extraction?",
        "question_type": "resolution",
        "field": "rate_id",
        "required": True,
    },
    {
        "question_id": "rate_type",
        "question": "What LifePRO rate type (segment code) applies? e.g. PR, DB, CV, DI, CM",
        "question_type": "resolution",
        "field": "rate_type",
        "required": True,
    },
]


def _ensure_mandatory_questions(questions: list[dict]) -> list[dict]:
    """Guarantee rate_id and rate_type appear in questions list.

    Injects them at the front if the LLM omitted them. Does not duplicate
    if already present.
    """
    existing_fields = {q.get("field") for q in questions}
    injected = [
        m for m in _MANDATORY_FIELDS
        if m["field"] not in existing_fields
    ]
    return injected + questions
```

- [ ] **Step 5: Add _needs_another_round helper**

```python
def _needs_another_round(plan: dict) -> bool:
    """Return True if the clarification loop must continue.

    Stops only when ALL of:
    - every table has needs_clarification=False
    - every table has confidence >= 0.90
    """
    tables = plan.get("tables", [])
    if not tables:
        return False
    for table in tables:
        if table.get("needs_clarification", False):
            return True
        if table.get("confidence", 0.0) < 0.90:
            return True
    return False
```

- [ ] **Step 6: Wire _ensure_mandatory_questions into plan_clarification_hitl_node**

In `plan_clarification_hitl_node`, after building `normalised_questions`, add:

```python
        normalised_questions = _ensure_mandatory_questions(normalised_questions)
```

- [ ] **Step 7: Wire _needs_another_round into _run_plan_generation**

In `_run_plan_generation`, find where the tool result for `ask_clarifying_questions` is processed (around line 883–895). After calling the tool and getting back questions, the existing code returns early with `(clarification_questions, ...)`. This is fine — the loop already fires another LLM pass for each answer round.

The confidence gate is checked on the PLAN (not during question generation). In `plan_generation_node`, replace the current check:

```python
        still_unclear = any(
            t.get("needs_clarification") for t in patched.get("tables", [])
        )
```

— but note: this block is in the fast-path which is being deleted. Instead, after `_run_plan_generation` returns `extraction_plan`, add the gate:

When `clarification_questions is None` (plan complete, no more questions from LLM), check if `_needs_another_round(extraction_plan)` is True. If so, ask the LLM to produce more questions by looping back — but this would require an extra LLM call. **Simpler approach:** inject the confidence gate INTO `_run_plan_generation` by checking after each plan parse attempt.

In `_run_plan_generation`, at the point where `clarification_questions is None` and a plan was extracted (the `return extraction_plan, None, {}` line), check confidence first:

Find in `_run_plan_generation`:
```python
        if not response.tool_calls:
            return _extract_plan_from_response(response, documents), None, {}
```

Change to:
```python
        if not response.tool_calls:
            candidate_plan = _extract_plan_from_response(response, documents)
            if _needs_another_round(candidate_plan):
                # Confidence too low — inject a prompt and let the LLM ask more questions
                messages.append(HumanMessage(
                    content=(
                        "The plan confidence is below 0.90 or some tables still need clarification. "
                        "Use ask_clarifying_questions to gather any remaining information. "
                        "Do NOT output the final plan yet."
                    )
                ))
                continue
            return candidate_plan, None, {}
```

- [ ] **Step 8: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py -v
```
Expected: All pass

- [ ] **Step 9: Run full backend suite**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -10
```
Expected: 0 new failures

---

## Task 4: Pass new question fields through plan_clarification_hitl_node (B7)

**Context:** The HITL node currently normalises questions to `{question_id, question, context}` only. The new fields (`question_type`, `field`, `proposed_value`, `required`) must be passed through to the frontend interrupt args unchanged.

Per `copilotkit-agui` skill: `copilotkit_interrupt(action=..., args=...)` sends the args as the interrupt payload, which the frontend reads via `event.value.args`. The frontend `ClarifyQuestion` interface (Task 5) depends on these fields being present.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py` (`plan_clarification_hitl_node`)
- Test: add to `backend/tests/test_clarification_loop.py`

- [ ] **Step 1: Write test**

```python
# Add to backend/tests/test_clarification_loop.py
def test_normalised_questions_preserve_new_fields():
    """New fields must survive normalisation in plan_clarification_hitl_node."""
    from src.agent.nodes.plan import _normalise_questions
    raw = [
        {
            "question_id": "rate_id",
            "question": "Rate ID?",
            "question_type": "resolution",
            "field": "rate_id",
            "required": True,
        },
        "What is the gender filter?",  # legacy string format
    ]
    result = _normalise_questions(raw)
    assert result[0]["question_type"] == "resolution"
    assert result[0]["field"] == "rate_id"
    assert result[0]["required"] is True
    # String question gets defaults
    assert result[1]["question_type"] == "resolution"
    assert result[1]["required"] is False
```

- [ ] **Step 2: Run to verify it fails**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py::test_normalised_questions_preserve_new_fields -v
```
Expected: FAIL — `_normalise_questions` not defined

- [ ] **Step 3: Extract normalisation into standalone function**

In `backend/src/agent/nodes/plan.py`, extract the normalisation loop from `plan_clarification_hitl_node` into a module-level function:

```python
def _normalise_questions(questions: list) -> list[dict]:
    """Normalise question objects from LLM tool call into full ClarifyQuestion dicts.

    Accepts both string questions (legacy) and dict questions.
    Preserves all new fields: question_type, field, proposed_value, required.
    """
    result = []
    for i, q in enumerate(questions):
        if isinstance(q, str):
            result.append({
                "question_id": str(i),
                "question": q,
                "question_type": "resolution",
                "field": "",
                "required": False,
                "context": "The agent needs this to complete the extraction plan.",
            })
        else:
            normalised = {
                "question_id": q.get("question_id", str(i)),
                "question": q.get("question", ""),
                "question_type": q.get("question_type", "resolution"),
                "field": q.get("field", ""),
                "required": q.get("required", False),
                "context": q.get("context", "The agent needs this to complete the extraction plan."),
            }
            if "options" in q:
                normalised["options"] = q["options"]
            if "proposed_value" in q:
                normalised["proposed_value"] = q["proposed_value"]
            if "table_id" in q:
                normalised["table_id"] = q["table_id"]
            result.append(normalised)
    return result
```

- [ ] **Step 4: Replace inline loop in plan_clarification_hitl_node**

Replace the existing normalisation loop with:
```python
        normalised_questions = _normalise_questions(questions)
        normalised_questions = _ensure_mandatory_questions(normalised_questions)
```

- [ ] **Step 5: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_clarification_loop.py -v
```
Expected: All pass

---

## Task 5: Frontend — extend ClarifyQuestion interface and update ClarificationCard (F1, F2, F3, F4)

**Context:**
- **F1:** `ClarifyQuestion` interface needs `field`, `question_type`, `proposed_value`, `required`
- **F2:** Skip button and Submit button must be disabled until mandatory fields have values. Mandatory = `required === true`
- **F3:** Confirmation question widget: `proposed_value` pre-selected, user sees "Looks good ✓" or types another value
- **F4:** Card header: "Confirm my plan" when all questions have `question_type === "confirmation"`, "Clarification needed" otherwise

Per `copilotkit-develop` skill: the interrupt args arrive from `useInterrupt` `event.value.args`. The `ClarificationCard` receives `questions` from the interrupt handler in the session page — no changes needed to the interrupt wiring, only to the card component itself.

**Files:**
- Modify: `frontend/src/components/ClarificationCard.tsx`
- Test: `frontend/src/components/ClarificationCard.test.tsx` (create — TypeScript + React Testing Library or Jest with jsdom)

Note: If RTL/jest is not configured in the frontend, skip the unit test file and verify visually via TypeScript check instead. Check with `ls frontend/src/__tests__` or `cat frontend/package.json | grep jest`.

- [ ] **Step 1: Check test infrastructure**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
cat package.json | grep -E "jest|testing-library|vitest"
```

If no test framework: skip test file creation, verify via TypeScript only.

- [ ] **Step 2: Extend ClarifyQuestion interface**

In `frontend/src/components/ClarificationCard.tsx`, replace the existing `ClarifyQuestion` interface:

```typescript
export interface ClarifyQuestion {
  question_id: string;
  question: string;
  /** "confirmation" = LLM has a proposed value; "resolution" = LLM needs user input */
  question_type?: "confirmation" | "resolution";
  /** Which CIR field this resolves */
  field?: string;
  /** Pre-selected value for confirmation questions */
  proposed_value?: string;
  /** If true, Skip and Submit are disabled until this field has a value */
  required?: boolean;
  /** Hint text shown below the question label */
  context?: string;
  /** If provided, render pill buttons instead of a text input */
  options?: string[];
  table_id?: string;
}
```

- [ ] **Step 3: Add isMandatoryFilled helper**

Add inside the component, before the `return`:

```typescript
  function isMandatoryFilled(): boolean {
    return questions
      .filter((q) => q.required === true)
      .every((q) => {
        if (q.options) {
          const sel = selections[q.question_id] ?? "";
          if (sel.toLowerCase() === "other") {
            return !!(inputRefs.current[`${q.question_id}-other`]?.value.trim());
          }
          return sel.length > 0;
        }
        return !!(inputRefs.current[q.question_id]?.value.trim());
      });
  }
```

Because `inputRefs` reads the DOM directly and this runs on render, we need a `useState` flag that updates when inputs change. Add a `mandatoryFilled` state:

```typescript
  const [mandatoryFilled, setMandatoryFilled] = useState(false);

  function checkMandatory() {
    setMandatoryFilled(
      questions
        .filter((q) => q.required === true)
        .every((q) => {
          if (q.options) {
            const sel = selections[q.question_id] ?? "";
            return sel.length > 0 && sel.toLowerCase() !== "other"
              ? true
              : !!(inputRefs.current[`${q.question_id}-other`]?.value.trim());
          }
          return !!(inputRefs.current[q.question_id]?.value.trim());
        })
    );
  }
```

Call `checkMandatory()` inside `pickOption` and via `onChange` on each text input.

- [ ] **Step 4: Dynamic header**

Replace the hardcoded `"Clarification needed"` span with:

```typescript
  const allConfirmations = questions.every((q) => q.question_type === "confirmation");
  const headerText = allConfirmations ? "Confirm my plan" : "Clarification needed";
```

And in the JSX:
```typescript
          {headerText}
```

- [ ] **Step 5: Confirmation question widget**

In the question rendering block, add a branch for confirmation questions above the existing `q.options` check:

```typescript
              {q.question_type === "confirmation" && q.proposed_value !== undefined ? (
                <div className="flex flex-wrap gap-1.5 mt-1.5">
                  {/* Pre-selected proposed value pill */}
                  <button
                    type="button"
                    onClick={() => {
                      pickOption(q.question_id, q.proposed_value!);
                      checkMandatory();
                    }}
                    className="inline-flex items-center gap-1 px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                    style={{
                      border: `1.5px solid ${selections[q.question_id] !== undefined && selections[q.question_id] !== "__other__" ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                      background: selections[q.question_id] !== undefined && selections[q.question_id] !== "__other__" ? "var(--exl-midnight)" : "var(--surface)",
                      color: selections[q.question_id] !== undefined && selections[q.question_id] !== "__other__" ? "#fff" : "var(--ink-muted)",
                    }}
                  >
                    {selections[q.question_id] !== undefined && selections[q.question_id] !== "__other__"
                      ? `${selections[q.question_id] || q.proposed_value} ✓`
                      : q.proposed_value}
                  </button>
                  {/* Option pills if provided */}
                  {q.options?.filter((o) => o !== q.proposed_value).map((opt) => (
                    <button
                      key={opt}
                      type="button"
                      onClick={() => { pickOption(q.question_id, opt); checkMandatory(); }}
                      className="inline-flex items-center px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                      style={{
                        border: `1.5px solid ${selections[q.question_id] === opt ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                        background: selections[q.question_id] === opt ? "var(--exl-midnight)" : "var(--surface)",
                        color: selections[q.question_id] === opt ? "#fff" : "var(--ink-muted)",
                      }}
                    >
                      {opt}
                    </button>
                  ))}
                  {/* Free-text override */}
                  <button
                    type="button"
                    onClick={() => { pickOption(q.question_id, "__other__"); checkMandatory(); }}
                    className="inline-flex items-center px-3.5 py-1.5 rounded-full text-[0.8rem] font-medium transition-all"
                    style={{
                      border: `1.5px solid ${selections[q.question_id] === "__other__" ? "var(--exl-midnight)" : "var(--surface-border)"}`,
                      background: selections[q.question_id] === "__other__" ? "var(--exl-midnight)" : "var(--surface)",
                      color: selections[q.question_id] === "__other__" ? "#fff" : "var(--ink-muted)",
                    }}
                  >
                    Other…
                  </button>
                  {selections[q.question_id] === "__other__" && (
                    <input
                      ref={(el) => { inputRefs.current[`${q.question_id}-other`] = el; }}
                      type="text"
                      placeholder="Type a value…"
                      onChange={checkMandatory}
                      className="mt-2 w-full px-3 py-2 text-sm rounded border border-surface-border bg-surface-sunken text-ink outline-none focus:border-[var(--exl-midnight-70)]"
                      autoFocus
                    />
                  )}
                </div>
              ) : q.options ? (
```

And close the ternary after the existing `q.options` block by adding `) : (` before the plain text input and closing `)` at the end.

Also update `buildAnswers` to handle `__other__` for confirmation questions:

```typescript
  function buildAnswers(): Record<string, string> {
    const answers: Record<string, string> = {};
    questions.forEach(({ question_id, options, question_type, proposed_value }) => {
      const sel = selections[question_id];
      if (question_type === "confirmation" && proposed_value !== undefined) {
        if (sel === "__other__") {
          answers[question_id] = inputRefs.current[`${question_id}-other`]?.value.trim() || "";
        } else if (sel !== undefined) {
          answers[question_id] = sel;
        } else {
          // User didn't touch it — use proposed value as default
          answers[question_id] = proposed_value;
        }
      } else if (options) {
        if (sel?.toLowerCase() === "other") {
          answers[question_id] = inputRefs.current[`${question_id}-other`]?.value.trim() || "other";
        } else {
          answers[question_id] = sel ?? "";
        }
      } else {
        answers[question_id] = inputRefs.current[question_id]?.value.trim() || "";
      }
    });
    return answers;
  }
```

- [ ] **Step 6: Disable Skip and Submit when mandatory not filled**

Update the `hasMandatory` derived value and apply to both buttons:

```typescript
  const hasMandatory = questions.some((q) => q.required === true);

  // Skip button: disabled if there are mandatory fields and they aren't filled
  // Submit button: same rule
```

In the footer JSX, update both buttons:

```typescript
          <button
            type="button"
            onClick={() => handleSubmit(true)}
            disabled={hasMandatory && !mandatoryFilled}
            className={`text-[0.78rem] px-2 py-1 rounded transition-colors ${
              hasMandatory && !mandatoryFilled
                ? "text-ink-faint/40 cursor-not-allowed"
                : "text-ink-faint hover:text-ink-muted hover:bg-surface"
            }`}
          >
            Skip — use defaults
          </button>
          <button
            type="button"
            onClick={() => handleSubmit(false)}
            disabled={hasMandatory && !mandatoryFilled}
            className={`inline-flex items-center gap-1.5 px-4 py-2 rounded text-[0.8rem] font-semibold text-white transition-colors ${
              hasMandatory && !mandatoryFilled
                ? "opacity-40 cursor-not-allowed"
                : "hover:bg-[var(--exl-orange)] active:scale-95"
            }`}
            style={{ background: "var(--exl-midnight)", letterSpacing: "var(--letter-spacing)" }}
          >
            <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
            Submit answers
          </button>
```

- [ ] **Step 7: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -30
```
Expected: 0 errors in ClarificationCard.tsx

- [ ] **Step 8: Also add onChange to plain text inputs to trigger checkMandatory**

All `<input type="text">` elements in the card need `onChange={checkMandatory}` so the mandatory-filled state updates as the user types.

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| B4: Remove _CLARIFICATION_FIELD_MAP fast-path | Task 3 Step 3 |
| B5: agent_steps reset at start of each phase | Task 2 Step 4 |
| B7: question_type, field, proposed_value, required in question schema | Task 1 + Task 4 |
| B8: rate_id + rate_type always in Round 1 (backend-enforced) | Task 3 Step 4 (_ensure_mandatory_questions) |
| B9: confidence >= 0.90 gate in loop stopping condition | Task 3 Step 5 (_needs_another_round) |
| B11: _ui NameError fixed in plan_generation_node | Task 2 Step 3 |
| F1: ClarifyQuestion interface extended | Task 5 Step 2 |
| F2: Skip/Submit disabled until mandatory filled | Task 5 Step 6 |
| F3: Confirmation question widget with proposed_value | Task 5 Step 5 |
| F4: Dynamic header ("Confirm my plan" vs "Clarification needed") | Task 5 Step 4 |

### 2. Placeholder scan

No TBD or vague steps.

### 3. Type consistency

- `_ensure_mandatory_questions(questions: list[dict]) -> list[dict]` defined in Task 3, called in Task 4
- `_normalise_questions(questions: list) -> list[dict]` defined in Task 4, replaces inline loop in `plan_clarification_hitl_node`
- `_needs_another_round(plan: dict) -> bool` defined in Task 3, called in `_run_plan_generation`
- `ClarifyQuestion.question_type`, `.field`, `.proposed_value`, `.required` defined in Task 5 Step 2, used in Steps 4–6
- `mandatoryFilled: boolean` state defined in Task 5 Step 3, used in Step 6
