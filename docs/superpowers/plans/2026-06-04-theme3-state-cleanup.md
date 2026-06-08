# Theme 3 — State & Agent Steps Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Clean up AgentState by (1) renaming the single correction counter to `plan_correction_count` and capping it at 5 to match the design, (2) removing `render_summary_card` and `render_rate_table` from state entirely since both cards are now permanently emitted via `copilotkit_emit_tool_call` into the message thread, and (3) removing the now-dead sticky ref pattern in the frontend that kept those cards alive via state.

**Architecture:**
- B5 and F9 (agent_steps reset per phase) were already fixed in Theme 2 — not covered here.
- The `render_extraction_plan` key stays in state for now — the plan card does not yet emit via tool_call (that migration is Theme 5). Only `render_summary_card` and `render_rate_table` are removed.
- All `copilotkit_emit_state` calls that currently include render_* keys will have those removed — the cards are already in the message thread permanently via tool_call.
- Per the `copilotkit-agui` skill: `STATE_SNAPSHOT` events (from `copilotkit_emit_state`) only need to carry data the frontend must react to dynamically (phase, progress, download_url, etc.) — not card data that already lives as permanent tool-call messages.

**Tech Stack:** Python 3.12 / LangGraph 1.0.1 / copilotkit 0.1.74 / Next.js 16 / React 19 / CopilotKit 1.56.3 / TypeScript

---

## Gaps Covered

| Gap | Description |
|-----|-------------|
| B1 | `correction_count` → `plan_correction_count`, cap 10 → 5 |
| B3 | `render_summary_card`, `render_rate_table` removed from AgentState |
| B17 | `ingest.py` redundant `render_summary_card` state write removed |
| F6 | `useRateSession` summaryCard via state-based sticky ref becomes dead code |
| F8 | `summaryRef` and `tableRef` sticky refs removed from useRateSession |

*B5 / F9 already done in Theme 2.*

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/state.py` | Rename `correction_count` → `plan_correction_count`; remove `render_summary_card`, `render_rate_table` |
| `backend/src/agent/nodes/plan.py` | Update all `correction_count` → `plan_correction_count` references; remove `render_summary_card` from emit_state calls |
| `backend/src/agent/nodes/ingest.py` | Remove `ui_state["render_summary_card"]` write and `result["render_summary_card"]` return key |
| `backend/src/agent/nodes/extract.py` | Remove `ui["render_rate_table"]` write and `return_dict["render_rate_table"]` |
| `backend/src/agent/nodes/export.py` | Remove `render_summary_card` and `render_rate_table` reads from `approval_hitl_node` pre-interrupt emit |
| `frontend/src/hooks/useRateSession.tsx` | Remove `summaryRef`, `tableRef` sticky refs; remove `summaryCard`/`rateTable` from return |
| `frontend/src/app/session/[id]/layout.tsx` | Remove state-based summaryCard fallback render |
| `backend/tests/test_state_cleanup.py` | New: state field tests |

---

## Task 1: Rename correction_count → plan_correction_count, cap 5 (B1)

**Why first:** All other nodes and tests reference this field. Rename in state schema first so everything downstream has the correct name.

**Files:**
- Modify: `backend/src/agent/state.py`
- Modify: `backend/src/agent/nodes/plan.py`
- Modify: existing test files that reference `correction_count`
- Test: `backend/tests/test_state_cleanup.py` (create)

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_state_cleanup.py
from src.agent.state import AgentState


def test_plan_correction_count_field_exists():
    """B1: field must be named plan_correction_count, not correction_count."""
    s = AgentState()
    assert s["plan_correction_count"] == 0
    assert "correction_count" not in s


def test_plan_correction_count_set():
    s = AgentState(plan_correction_count=3)
    assert s["plan_correction_count"] == 3
```

- [ ] **Step 2: Run to verify failure**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_state_cleanup.py::test_plan_correction_count_field_exists tests/test_state_cleanup.py::test_plan_correction_count_set -v
```
Expected: FAIL — `correction_count` exists, `plan_correction_count` does not

- [ ] **Step 3: Rename in state.py**

In `backend/src/agent/state.py`, find:
```python
    # Number of plan correction cycles (capped at 10)
    correction_count: int = 0
```
Replace with:
```python
    # Number of plan correction cycles (capped at 5, independent of rejection_count)
    plan_correction_count: int = 0
```

- [ ] **Step 4: Update all references in plan.py**

In `backend/src/agent/nodes/plan.py`:

1. Find `_MAX_CORRECTIONS = _app_config.max_corrections` — this variable drives the cap. Check `backend/src/config.py` to see what `max_corrections` is set to. If it is 10, update it to 5. If configurable, leave as-is but ensure the default is 5.

2. In `plan_confirmation_hitl_node`, replace every `state.get("correction_count", 0)` with `state.get("plan_correction_count", 0)` and every `"correction_count": correction_count + 1` with `"plan_correction_count": correction_count + 1`.

3. In any other place in plan.py that reads or writes `correction_count`, update to `plan_correction_count`.

- [ ] **Step 5: Search for remaining correction_count references**

```bash
grep -rn "correction_count" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend/src/" --include="*.py"
grep -rn "correction_count" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend/tests/" --include="*.py"
```

Update every occurrence in src/ (except `plan_correction_count` itself) and in tests/.

- [ ] **Step 6: Check and update config.py cap**

```bash
grep -n "max_corrections" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend/src/config.py"
```

If `max_corrections` defaults to 10, change to 5.

- [ ] **Step 7: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_state_cleanup.py -v
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -10
```
Expected: test_state_cleanup passes; no new failures in full suite.

---

## Task 2: Remove render_summary_card and render_rate_table from state (B3, B17)

**Context:** Both cards are now permanently emitted via `copilotkit_emit_tool_call` into the message thread (ingest.py for summary, extract.py for rate table). Keeping them in state means:
1. They can be wiped by any `copilotkit_emit_state` call that omits them — the root cause of the original BUG
2. They pollute the checkpoint with redundant data
3. They cause confusion about what is the source of truth

`render_extraction_plan` stays in state — plan.py still uses it and the plan card tool_call migration is deferred to Theme 5.

Per the `copilotkit-agui` skill: `copilotkit_emit_state` emits a `STATE_SNAPSHOT` event that replaces the frontend's entire state view. Including stale card data in this snapshot is harmful — it means the frontend could render a card twice (once from the message thread, once from state). Removing them from state means `emit_state` is clean.

**Files:**
- Modify: `backend/src/agent/state.py`
- Modify: `backend/src/agent/nodes/ingest.py`
- Modify: `backend/src/agent/nodes/extract.py`
- Modify: `backend/src/agent/nodes/export.py`
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_state_cleanup.py` (add tests)

- [ ] **Step 1: Add tests**

```python
# Add to backend/tests/test_state_cleanup.py

def test_render_summary_card_not_in_state():
    """B3: render_summary_card must not exist in AgentState."""
    s = AgentState()
    assert "render_summary_card" not in s


def test_render_rate_table_not_in_state():
    """B3: render_rate_table must not exist in AgentState."""
    s = AgentState()
    assert "render_rate_table" not in s


def test_render_extraction_plan_still_in_state():
    """render_extraction_plan stays in state (plan card migration is deferred)."""
    s = AgentState()
    assert "render_extraction_plan" in s
```

- [ ] **Step 2: Run to verify first two fail**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_state_cleanup.py -v
```
Expected: `test_render_summary_card_not_in_state` and `test_render_rate_table_not_in_state` FAIL

- [ ] **Step 3: Remove fields from state.py**

In `backend/src/agent/state.py`, remove these two lines:
```python
    render_summary_card: Optional[dict[str, Any]] = None
    render_rate_table: Optional[dict[str, Any]] = None
```

Keep: `render_extraction_plan: Optional[dict[str, Any]] = None`

- [ ] **Step 4: Clean ingest.py (B17)**

In `backend/src/agent/nodes/ingest.py`:

1. Remove the line: `ui_state["render_summary_card"] = card` (inside the per-doc loop, before `copilotkit_emit_state`)
2. Remove `result["render_summary_card"] = summary_card` from the return dict at the bottom

The `copilotkit_emit_tool_call(config, name="renderSummaryCard", args=card)` call stays — that's the permanent emission.

- [ ] **Step 5: Clean extract.py**

In `backend/src/agent/nodes/extract.py`:

1. Remove the line `ui["render_rate_table"] = rate_table_data` (before the `emit_state` call)
2. Remove the block:
```python
        if ui.get("render_rate_table"):
            return_dict["render_rate_table"] = ui["render_rate_table"]
```

The `copilotkit_emit_tool_call(config, name="renderRateTable", args=rate_table_data)` stays.

- [ ] **Step 6: Clean export.py**

In `approval_hitl_node`, remove the `render_summary_card` and `render_rate_table` reads from the pre-interrupt emit block:

```python
        pre_interrupt_ui: dict[str, Any] = {"phase": "review_ready"}
        if state.get("render_extraction_plan"):
            pre_interrupt_ui["render_extraction_plan"] = state["render_extraction_plan"]
        if state.get("agent_steps"):
            pre_interrupt_ui["agent_steps"] = state["agent_steps"]
        await copilotkit_emit_state(config, pre_interrupt_ui)
```

(Remove the `render_summary_card` and `render_rate_table` blocks from this emit.)

Also remove from `export_node` — it reads `render_summary_card` and `render_rate_table` in its emit:
```python
        if state.get("render_summary_card"):
            ui["render_summary_card"] = state["render_summary_card"]
        if state.get("render_rate_table"):
            ui["render_rate_table"] = state["render_rate_table"]
```
Remove both of these blocks.

- [ ] **Step 7: Clean plan.py**

Search for all reads of `render_summary_card` in plan.py:
```bash
grep -n "render_summary_card" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend/src/agent/nodes/plan.py"
```

Remove every block that reads `state.get("render_summary_card")` and adds it to a UI dict. These appear in:
- `plan_generation_node` — remove from `ui_state` initialisation and update_dict
- `plan_confirmation_hitl_node` — remove from `pre_interrupt_ui`
- `plan_clarification_hitl_node` — remove from `ui` dict

Keep all `render_extraction_plan` reads — those are still valid.

Also remove the `_merge_summary_card_from_plan` function call and the `updated_card` variable if `render_summary_card` is no longer written to state. (The merge was only needed to persist the card in state — no longer needed since the card is a permanent tool-call message.)

- [ ] **Step 8: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_state_cleanup.py -v
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -15
```
Expected: All 5 state_cleanup tests pass; no new failures in full suite.

---

## Task 3: Clean up useRateSession sticky refs and layout.tsx fallback (F6, F8)

**Context:** `useRateSession` has sticky refs for `summaryRef`, `planRef`, and `tableRef`. These were needed when cards lived in state (partial `emit_state` calls could wipe earlier values). Now:
- `render_summary_card` is removed from state (Task 2) → `summaryRef` is dead code
- `render_rate_table` is removed from state (Task 2) → `tableRef` is dead code
- `render_extraction_plan` still in state → `planRef` stays

The checkpoint restore effect also fetches these keys from `/api/state/${threadId}`. After Task 2, the endpoint won't have `render_summary_card` or `render_rate_table` — those restores become no-ops. Clean them up.

In `layout.tsx`, the `isFirstAssistant && summaryCard && <SummaryCard ...>` block was a fallback for old sessions. Since `summaryCard` from `useRateSession` will now always be `null` (no state key to read from), this block never renders — it's dead code.

**Files:**
- Modify: `frontend/src/hooks/useRateSession.tsx`
- Modify: `frontend/src/app/session/[id]/layout.tsx`
- Test: TypeScript check

- [ ] **Step 1: Read useRateSession.tsx**

Read `frontend/src/hooks/useRateSession.tsx` in full. Identify:
- `summaryRef` — reads `state.render_summary_card` (will always be undefined after Task 2)
- `tableRef` — reads `state.render_rate_table` (will always be undefined after Task 2)
- `planRef` — reads `state.render_extraction_plan` (still valid — keep)
- Checkpoint restore: `data.render_summary_card` and `data.render_rate_table` blocks (remove)
- Return value: `summaryCard: summaryRef.current`, `rateTable: tableRef.current` (remove or return null)

- [ ] **Step 2: Update useRateSession.tsx**

Replace the file with a cleaned version:

1. Remove `summaryRef` and the line `if (state?.render_summary_card) summaryRef.current = state.render_summary_card`
2. Remove `tableRef` and the line `if (state?.render_rate_table) tableRef.current = state.render_rate_table`
3. In the checkpoint restore `useEffect`, remove the `render_summary_card` and `render_rate_table` blocks. Keep only:
   ```typescript
   fetch(`/api/state/${threadId}`)
     .then((r) => r.json())
     .then((data) => {
       let changed = false;
       if (data.render_extraction_plan && !planRef.current) {
         planRef.current = data.render_extraction_plan;
         changed = true;
       }
       if (changed) setCheckpointTick((n) => n + 1);
     })
     .catch(() => { /* checkpoint unavailable — no-op */ });
   ```
4. Remove `summaryCard: summaryRef.current` and `rateTable: tableRef.current` from the return object.
5. Remove `SummaryCardData`, `RateTableData` interface imports/declarations if they become unused. Check if they're still needed elsewhere.

Also remove the debug `console.log` line:
```typescript
  if (state && typeof window !== "undefined") {
    console.log("[useRateSession] raw state keys:", Object.keys(state), "render_summary_card:", state.render_summary_card);
  }
```

And update the `AgentState` interface — remove `render_summary_card` and `render_rate_table` fields:
```typescript
interface AgentState {
  phase: string;
  error: string | null;
  download_url: string | null;
  progress_message: string | null;
  validation_result: { total_rows: number; flagged_count: number; } | null;
  cir_document: unknown;
  sidecar: Record<string, unknown>;
  render_extraction_plan: ExtractionPlanData | null;
  agent_steps: AgentStep[] | null;
}
```

- [ ] **Step 3: Update layout.tsx**

In `frontend/src/app/session/[id]/layout.tsx`, in the `position === "after" && message.role === "assistant"` block, find and remove the state-based SummaryCard fallback:

```typescript
        {/* SummaryCard: fallback for sessions before tool-call emission was added */}
        {isFirstAssistant && summaryCard && <SummaryCard data={summaryCard as SummaryCardData} />}
```

Also remove the `summaryCard` destructure from `useRateSession`:
```typescript
  const { agentSteps, running, extractionPlan } = useRateSession(threadId);
```

(Remove `summaryCard` from the destructure.)

Also remove `isFirstAssistant` logic if it is now only used for the removed SummaryCard fallback:
- If `firstAssistantMsg` and `isFirstAssistant` are only used for the summaryCard render, remove them entirely
- If they're still needed for something else, keep them

- [ ] **Step 4: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -30
```
Expected: 0 errors. Fix any errors in layout.tsx or useRateSession.tsx.

- [ ] **Step 5: Verify no other files import removed return values**

```bash
grep -rn "summaryCard\|rateTable" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend/src" --include="*.tsx" --include="*.ts" | grep -v "node_modules"
```

Any file that destructures `summaryCard` or `rateTable` from `useRateSession` needs to be updated to remove those destructures.

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| B1: correction_count → plan_correction_count, cap 5 | Task 1 |
| B3: render_summary_card removed from AgentState | Task 2 Step 3 |
| B3: render_rate_table removed from AgentState | Task 2 Step 3 |
| B17: ingest.py render_summary_card state writes removed | Task 2 Step 4 |
| B17: extract.py render_rate_table state writes removed | Task 2 Step 5 |
| F6: summaryCard no longer returned from useRateSession | Task 3 Step 2 |
| F8: summaryRef and tableRef sticky refs removed | Task 3 Step 2 |

### 2. Placeholder scan

No TBD or vague steps.

### 3. Type consistency

- `plan_correction_count: int = 0` defined in Task 1 (state.py), read in Task 1 (plan.py `state.get("plan_correction_count", 0)`)
- `render_summary_card` and `render_rate_table` removed in Task 2, all reads removed in Tasks 2+3
- `planRef` kept in useRateSession — reads `state.render_extraction_plan` which still exists
- `summaryCard` removed from `useRateSession` return in Task 3, removed from `layout.tsx` destructure in Task 3
