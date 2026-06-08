# Theme 7 — Advanced Features: Post-Export Re-work + Plan Reuse

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two independent features: (1) Post-export re-work — after a successful export the session stays live and the user can trigger re-extraction with new feedback; (2) Plan reuse — after extraction the user can apply the same plan to a different sheet with one quick confirmation card (no full clarification loop).

**Architecture:**
- Post-export re-work (B14): After `export_node → END`, if the user sends a new message, `chat_node` currently has no path back to `extraction_node`. Fix: when phase is `exported` and a new human message arrives that looks like a correction, `chat_node` routes to `plan_generation_node` with `pending_correction` set. The `rejection_count` counter applies here too (already wired in Theme 1 via `approval_hitl_node`).
- Plan reuse (B16): A new `plan_reuse_hitl_node` is added to the graph. `chat_node` detects "apply same plan to Sheet X" messages and routes there. The node interrupts, shows a quick confirmation card, then routes straight to `extraction_node` with an updated `extraction_plan` (sheet_name swapped, rate_id/rate_type optionally overridden). No full LLM pass.
- Both features hook into the existing `chat_node` routing logic and the existing HITL + Command patterns from the `langgraph-human-in-the-loop` skill.

**Tech Stack:** Python 3.12 / LangGraph 1.0.1 / copilotkit 0.1.74 / CopilotKit 1.56.3 / TypeScript

---

## Gaps Covered

| Gap | Description |
|-----|-------------|
| B14 | Post-export re-work — user can correct and re-extract after download |
| B16 | Plan reuse — apply same plan to different sheet with one confirmation card |

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/nodes/chat.py` | Add routing for post-export re-work + plan reuse detection |
| `backend/src/agent/nodes/plan.py` | Add `plan_reuse_hitl_node` |
| `backend/src/agent/graph.py` | Add `plan_reuse_hitl_node` node + edges |
| `frontend/src/app/session/[id]/layout.tsx` | Handle `applyPlanToSheet` interrupt — render quick confirmation card |
| `backend/tests/test_advanced_features.py` | New: post-export routing + plan reuse routing tests |

---

## Task 1: Post-export re-work routing in chat_node (B14)

**Context:** Currently `chat_node` routes like this:
- `s3_keys` present → `ingest_node`
- `documents` present + no `extraction_plan` + HumanMessage → `plan_generation_node`
- otherwise → LLM reply → END

When phase is `exported`, documents and extraction_plan both exist. A new human message goes to "LLM reply → END" — the graph exits again. The user is stuck.

Fix: when `phase == "exported"` (or `phase == "review_ready"`) and a new HumanMessage arrives, treat it as a post-export correction: set `pending_correction` and route to `plan_generation_node`.

**Files:**
- Modify: `backend/src/agent/nodes/chat.py`
- Test: `backend/tests/test_advanced_features.py` (create)

- [ ] **Step 1: Read chat_node**

Read `backend/src/agent/nodes/chat.py` to understand the current routing conditions.

- [ ] **Step 2: Write tests**

```python
# backend/tests/test_advanced_features.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from langgraph.types import Command


def make_state(**kwargs):
    from langchain_core.messages import HumanMessage
    base = {
        "phase": "exported",
        "s3_keys": [],
        "documents": [{"doc_id": "doc1", "filename": "rates.xlsx", "type": "excel"}],
        "extraction_plan": {"tables": [{"table_id": 1, "rate_type": "PR", "schema_type": "age_duration"}]},
        "messages": [HumanMessage(content="The rates for age 40 look wrong — re-extract with smoker separated")],
        "model_id": None,
        "agent_steps": [],
        "download_url": "https://example.com/rates.csv",
    }
    base.update(kwargs)
    return base


@pytest.mark.asyncio
async def test_post_export_correction_routes_to_plan_generation():
    """B14: after export, new human message routes to plan_generation_node."""
    state = make_state(phase="exported")
    config = {"configurable": {"thread_id": "test"}}

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.copilotkit_emit_message", new_callable=AsyncMock):
        from src.agent.nodes.chat import chat_node
        result = await chat_node(state, config)

    # Should route back to plan_generation_node with pending_correction
    assert isinstance(result, Command)
    assert result.goto == "plan_generation_node"
    update = result.update if hasattr(result, "update") else {}
    assert update.get("extraction_plan", {}).get("pending_correction") is not None


@pytest.mark.asyncio
async def test_post_export_no_message_does_not_reroute():
    """B14: if no new human message, exported phase stays as LLM reply."""
    from langchain_core.messages import AIMessage
    state = make_state(phase="exported")
    state["messages"] = [AIMessage(content="Export complete.")]
    config = {"configurable": {"thread_id": "test"}}

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.copilotkit_emit_message", new_callable=AsyncMock):
        from src.agent.nodes.chat import chat_node
        result = await chat_node(state, config)

    # Should not route to plan_generation (no human correction message)
    if isinstance(result, Command):
        assert result.goto != "plan_generation_node"
```

- [ ] **Step 3: Run to verify tests fail**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_advanced_features.py::test_post_export_correction_routes_to_plan_generation -v 2>&1 | tail -8
```

- [ ] **Step 4: Add post-export re-routing to chat_node**

In `backend/src/agent/nodes/chat.py`, in the main routing block, after the `s3_keys` check and before the LLM reply fallback, add:

```python
        # Post-export re-work: if the session is exported/review_ready and a new human
        # message arrives, treat it as a correction and re-run plan generation.
        post_rework_phases = {"exported", "review_ready", "approved"}
        if phase in post_rework_phases and documents and extraction_plan:
            last_human = next(
                (m for m in reversed(messages) if isinstance(m, HumanMessage)), None
            )
            if last_human and last_human.content:
                raw = last_human.content
                if isinstance(raw, list):
                    raw = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
                correction_text = str(raw).strip()
                if correction_text:
                    await copilotkit_emit_message(
                        config,
                        f"Got it — re-running extraction with your corrections: *{correction_text}*",
                    )
                    return Command(
                        goto="plan_generation_node",
                        update={
                            "phase": "plan_generating",
                            "extraction_plan": {
                                **extraction_plan,
                                "pending_correction": correction_text,
                            },
                        },
                    )
```

Place this block AFTER the `s3_keys` → `ingest_node` routing and BEFORE the `documents + no plan` → `plan_generation_node` routing.

- [ ] **Step 5: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_advanced_features.py -v 2>&1 | tail -10
```

- [ ] **Step 6: Run full suite**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -8
```

---

## Task 2: Plan reuse — plan_reuse_hitl_node + graph wiring (B16)

**Context:** After a successful extraction, the user types "apply same plan to Sheet 2". `chat_node` detects this intent and routes to `plan_reuse_hitl_node`. That node:
1. Interrupts with a quick confirmation card showing the target sheet and allowing rate_id/rate_type override
2. On confirmation, clones the extraction plan with the new sheet_name
3. Routes straight to `extraction_node`

**Detection pattern:** Message contains "apply", "same plan", or "use this plan" combined with a sheet reference.

**Files:**
- Modify: `backend/src/agent/nodes/chat.py` (add reuse detection)
- Modify: `backend/src/agent/nodes/plan.py` (add `plan_reuse_hitl_node`)
- Modify: `backend/src/agent/graph.py` (add node + edges)
- Test: `backend/tests/test_advanced_features.py` (add tests)

- [ ] **Step 1: Write tests**

```python
# Add to backend/tests/test_advanced_features.py

def test_detect_plan_reuse_intent():
    """B16: messages like 'apply same plan to Sheet 2' should be detected as reuse intent."""
    from src.agent.nodes.chat import _detect_plan_reuse_intent

    assert _detect_plan_reuse_intent("apply same plan to Sheet 2") is not None
    assert _detect_plan_reuse_intent("use this plan for product 2") is not None
    assert _detect_plan_reuse_intent("apply plan to Sheet 7") is not None
    assert _detect_plan_reuse_intent("same plan Sheet 3") is not None
    assert _detect_plan_reuse_intent("extract COI rates from Table 1") is None
    assert _detect_plan_reuse_intent("get rates") is None


def test_plan_reuse_extracts_sheet_name():
    """B16: sheet/product name must be extracted from the reuse message."""
    from src.agent.nodes.chat import _detect_plan_reuse_intent

    result = _detect_plan_reuse_intent("apply same plan to Sheet 2")
    assert result is not None
    assert "2" in result or "sheet" in result.lower()


@pytest.mark.asyncio
async def test_plan_reuse_routes_to_reuse_node():
    """B16: reuse message with active plan routes to plan_reuse_hitl_node."""
    from langchain_core.messages import HumanMessage
    state = make_state(phase="review_ready")
    state["messages"] = [HumanMessage(content="apply same plan to Sheet 2")]
    config = {"configurable": {"thread_id": "test"}}

    with patch("src.agent.nodes.chat.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.chat.copilotkit_emit_message", new_callable=AsyncMock):
        from src.agent.nodes.chat import chat_node
        result = await chat_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "plan_reuse_hitl_node"
```

- [ ] **Step 2: Add _detect_plan_reuse_intent to chat.py**

Add this function to `backend/src/agent/nodes/chat.py`:

```python
import re as _re

_REUSE_PATTERNS = [
    r"apply\s+(?:same\s+)?plan\s+to\s+(.+)",
    r"use\s+(?:this|same)\s+plan\s+(?:for|on|to)\s+(.+)",
    r"same\s+plan\s+(?:for|on|to)?\s*(.+)",
    r"apply\s+plan\s+(?:to|on)\s+(.+)",
]

def _detect_plan_reuse_intent(text: str) -> Optional[str]:
    """Return the target sheet/product name if the message is a plan reuse request."""
    lower = text.lower().strip()
    for pattern in _REUSE_PATTERNS:
        m = _re.search(pattern, lower)
        if m:
            return m.group(1).strip()
    return None
```

- [ ] **Step 3: Add reuse routing in chat_node**

In `chat_node`, BEFORE the post-export re-work block, add:

```python
        # Plan reuse: user wants to apply the same plan to a different sheet
        if extraction_plan and documents:
            last_human = next(
                (m for m in reversed(messages) if isinstance(m, HumanMessage)), None
            )
            if last_human:
                raw = last_human.content
                if isinstance(raw, list):
                    raw = " ".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in raw)
                reuse_target = _detect_plan_reuse_intent(str(raw).strip())
                if reuse_target:
                    return Command(
                        goto="plan_reuse_hitl_node",
                        update={"reuse_target_sheet": reuse_target},
                    )
```

- [ ] **Step 4: Add reuse_target_sheet to AgentState**

In `backend/src/agent/state.py`, add:
```python
    # Target sheet name for plan reuse (set by chat_node when reuse intent detected)
    reuse_target_sheet: Optional[str] = None
```

- [ ] **Step 5: Add plan_reuse_hitl_node to plan.py**

```python
async def plan_reuse_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["extraction_node", "chat_node"]]:
    """HITL gate: confirm plan reuse with optional rate_id/rate_type override."""
    try:
        from copilotkit.langgraph import copilotkit_emit_state
        target_sheet = state.get("reuse_target_sheet", "")
        extraction_plan = state.get("extraction_plan") or {}
        tables = extraction_plan.get("tables", [])

        # Get current rate_id and rate_type from plan
        first_table = tables[0] if tables else {}
        current_rate_id = (first_table.get("matrix_config") or {}).get("constants", {}).get("rate_id", "")
        current_rate_type = first_table.get("rate_type", "")

        await copilotkit_emit_state(config, {"phase": "plan_ready"})

        answer, _msgs = copilotkit_interrupt(
            action="applyPlanToSheet",
            args={
                "target_sheet": target_sheet,
                "current_rate_id": current_rate_id,
                "current_rate_type": current_rate_type,
            },
        )

        try:
            parsed = json.loads(answer) if isinstance(answer, str) else answer
        except (json.JSONDecodeError, TypeError):
            parsed = answer

        if not isinstance(parsed, dict) or parsed.get("action") == "cancelled":
            return Command(goto="chat_node", update={"reuse_target_sheet": None})

        new_rate_id = parsed.get("rate_id") or current_rate_id
        new_rate_type = parsed.get("rate_type") or current_rate_type

        # Clone the plan with updated sheet_name and optionally rate_id/rate_type
        import copy
        new_plan = copy.deepcopy(extraction_plan)
        for table in new_plan.get("tables", []):
            table["sheet_name"] = target_sheet
            table["rate_type"] = new_rate_type
            mc = table.setdefault("matrix_config", {})
            constants = mc.setdefault("constants", {})
            constants["rate_id"] = new_rate_id
        new_plan.pop("pending_correction", None)

        await copilotkit_emit_message(
            config,
            f"Applying plan to **{target_sheet}** — starting extraction…",
        )

        return Command(
            goto="extraction_node",
            update={
                "extraction_plan": new_plan,
                "reuse_target_sheet": None,
                "cir_document": None,
                "sidecar": None,
                "validation_result": None,
            },
        )

    except GraphInterrupt:
        raise
    except Exception as exc:
        logger.exception("plan_reuse_hitl_node failed")
        return Command(
            goto="chat_node",
            update={"reuse_target_sheet": None, "phase": "error", "error": str(exc)},
        )
```

- [ ] **Step 6: Add plan_reuse_hitl_node to graph.py**

In `backend/src/agent/graph.py`:
1. Import `plan_reuse_hitl_node` from `src.agent.nodes.plan`
2. Add `builder.add_node("plan_reuse_hitl_node", plan_reuse_hitl_node)`
3. Add `builder.add_edge("plan_reuse_hitl_node", ...)` — not needed since it uses Command routing, but document the node in the topology docstring

- [ ] **Step 7: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_advanced_features.py -v 2>&1 | tail -12
```

- [ ] **Step 8: Run full suite**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -8
```

---

## Task 3: Frontend — applyPlanToSheet confirmation card (B16 frontend)

**Context:** When `plan_reuse_hitl_node` fires the `applyPlanToSheet` interrupt, the frontend needs to render a quick confirmation card. This is handled in `layout.tsx` `MessageRenderer` — add a new case for `applyPlanToSheet` interrupt action.

**Files:**
- Modify: `frontend/src/app/session/[id]/layout.tsx`
- Test: TypeScript check

- [ ] **Step 1: Add PlanReuseCard component inline in layout.tsx**

Add this component above `MessageRenderer`:

```typescript
function PlanReuseCard({
  targetSheet,
  currentRateId,
  currentRateType,
  onApply,
  onCancel,
}: {
  targetSheet: string;
  currentRateId: string;
  currentRateType: string;
  onApply: (rateId: string, rateType: string) => void;
  onCancel: () => void;
}) {
  const [rateId, setRateId] = useState(currentRateId);
  const [rateType, setRateType] = useState(currentRateType);

  return (
    <div className="mx-4 my-2 rounded-lg border border-surface-border bg-white overflow-hidden max-w-lg animate-fade-up">
      <div className="flex items-center gap-2 px-4 py-3 border-b border-surface-border bg-surface-raised">
        <svg className="w-4 h-4 text-brand-500 shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <path strokeLinecap="round" strokeLinejoin="round" d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
        </svg>
        <h3 className="text-sm font-semibold text-ink">Apply plan to {targetSheet}?</h3>
      </div>
      <div className="px-4 py-3 flex flex-col gap-3">
        <p className="text-xs text-ink-muted">I'll use the same column mappings and schema. You can update Rate ID and Rate Type for this sheet.</p>
        <div className="grid grid-cols-2 gap-3">
          <div>
            <label className="text-[0.68rem] font-semibold text-ink-muted uppercase tracking-wide block mb-1">Rate ID *</label>
            <input
              type="text"
              value={rateId}
              onChange={(e) => setRateId(e.target.value)}
              className="w-full px-3 py-1.5 text-sm border border-surface-border rounded bg-white text-ink outline-none focus:border-brand-500"
              placeholder="e.g. B0805IB07B"
            />
          </div>
          <div>
            <label className="text-[0.68rem] font-semibold text-ink-muted uppercase tracking-wide block mb-1">Rate Type *</label>
            <input
              type="text"
              value={rateType}
              onChange={(e) => setRateType(e.target.value)}
              className="w-full px-3 py-1.5 text-sm border border-surface-border rounded bg-white text-ink outline-none focus:border-brand-500"
              placeholder="e.g. PR, DB, CV"
            />
          </div>
        </div>
      </div>
      <div className="flex items-center justify-between px-4 py-3 border-t border-surface-border bg-surface-sunken">
        <button
          type="button"
          onClick={onCancel}
          className="text-xs text-ink-faint px-3 py-1.5 rounded hover:bg-surface-border transition-colors"
        >
          Cancel
        </button>
        <button
          type="button"
          disabled={!rateId.trim() || !rateType.trim()}
          onClick={() => onApply(rateId.trim(), rateType.trim())}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded text-[0.8rem] font-semibold text-white transition-colors disabled:opacity-40 disabled:cursor-not-allowed"
          style={{ background: "var(--exl-midnight)" }}
        >
          Apply &amp; Extract →
        </button>
      </div>
    </div>
  );
}
```

Note: `useState` must be imported at the top of layout.tsx — add it if not already imported.

- [ ] **Step 2: Handle applyPlanToSheet in MessageRenderer**

In `MessageRenderer`, in the `position === "after" && message.role === "assistant"` block, add handling for the `applyPlanToSheet` interrupt:

```typescript
    const isReuseActive = activeInterrupt?.action === "applyPlanToSheet";

    if (isLastAssistant && isReuseActive) {
      const args = activeInterrupt?.args as { target_sheet?: string; current_rate_id?: string; current_rate_type?: string } | undefined;
      return (
        <PlanReuseCard
          targetSheet={args?.target_sheet ?? ""}
          currentRateId={args?.current_rate_id ?? ""}
          currentRateType={args?.current_rate_type ?? ""}
          onApply={(rateId, rateType) => activeInterrupt?.resolve({ rate_id: rateId, rate_type: rateType })}
          onCancel={() => activeInterrupt?.resolve({ action: "cancelled" })}
        />
      );
    }
```

- [ ] **Step 3: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -20
```
Expected: 0 errors.

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| B14: Post-export re-work — chat message after export re-runs extraction | Task 1 |
| B16: Plan reuse detection in chat_node | Task 2 |
| B16: plan_reuse_hitl_node clones plan with new sheet | Task 2 |
| B16: applyPlanToSheet confirmation card in frontend | Task 3 |

### 2. Placeholder scan
No TBD or vague steps.

### 3. Type consistency
- `reuse_target_sheet: Optional[str] = None` in state.py (Task 2 Step 4), read in `plan_reuse_hitl_node` (Task 2 Step 5)
- `_detect_plan_reuse_intent(text: str) -> Optional[str]` in chat.py (Task 2 Step 2), called in chat_node (Task 2 Step 3)
- `PlanReuseCard` props: `targetSheet`, `currentRateId`, `currentRateType`, `onApply`, `onCancel` — all defined and used in Task 3
