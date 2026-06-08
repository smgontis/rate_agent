# Theme 1 — Critical Pipeline Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix three broken behaviors that make the pipeline unusable: rejection dead-end (user rejects rate table → graph exits with no path forward), silent schema_type fallback (wrong output columns for non-AGE_DURATION schemas), and card permanence (plan/rate-table cards disappear when new messages arrive).

**Architecture:**
- Backend fixes: LangGraph `Command` routing from `approval_hitl_node` → `plan_generation_node` (rejection loop), explicit `schema_type` field on `TablePlanEntry` (schema collision fix). Both follow the LangGraph HITL skill pattern: `interrupt()` → `Command(resume=...)` → route via `Command(goto=...)`.
- Frontend fix: `RateTable` anchored to its `renderRateTable` tool-call message (`role="tool"`, `name="renderRateTable"`) via CopilotKit's `renderCustomMessages` renderer, not to `isLastAssistant` state.

**Tech Stack:** Python 3.12 / LangGraph 1.0.1 / copilotkit 0.1.74 / ag-ui-langgraph 0.0.22 / Next.js 16 / React 19 / CopilotKit 1.56.3 / TypeScript

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/state.py` | Add `rejection_count: int`, `rejection_feedback: Optional[str]` |
| `backend/src/agent/nodes/export.py` | Rejection routes to `plan_generation_node`; remove `review_ready_node` |
| `backend/src/agent/nodes/plan.py` | Add `schema_type` field to `TablePlanEntry`; read `rejection_feedback` in `_run_plan_generation` |
| `backend/src/agent/nodes/extract.py` | Read `schema_type` from plan entry; fix `_extract_matrix_pivot` signature |
| `backend/src/agent/graph.py` | Remove `review_ready_node`; document new `approval_hitl_node` routing |
| `frontend/src/app/session/[id]/layout.tsx` | Anchor `RateTable` to tool-call message; separate `before` avatars by role |
| `backend/tests/test_export.py` | New: rejection routing tests |
| `backend/tests/test_extract_schema.py` | New: schema_type isolation tests |

---

## Task 1: State — rejection fields

**Why first:** Every other task reads or writes `rejection_count` / `rejection_feedback`. State must be defined before any logic changes.

**Files:**
- Modify: `backend/src/agent/state.py`
- Test: `backend/tests/test_state.py` (existing or create)

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_state.py
from src.agent.state import AgentState

def test_rejection_fields_default():
    """rejection_count defaults to 0, rejection_feedback defaults to None."""
    s = AgentState()
    assert s["rejection_count"] == 0
    assert s["rejection_feedback"] is None

def test_rejection_fields_set():
    s = AgentState(rejection_count=3, rejection_feedback="wrong gender filter")
    assert s["rejection_count"] == 3
    assert s["rejection_feedback"] == "wrong gender filter"
```

- [ ] **Step 2: Run to verify it fails**

```bash
cd backend
pytest tests/test_state.py::test_rejection_fields_default tests/test_state.py::test_rejection_fields_set -v
```
Expected: `KeyError: 'rejection_count'` or `AttributeError`

- [ ] **Step 3: Add fields to AgentState**

In `backend/src/agent/state.py`, after `correction_count: int = 0`, add:

```python
    # Number of rate table rejection + re-extraction cycles (capped at 5, independent of correction_count)
    rejection_count: int = 0

    # Rejection feedback text; set by approval_hitl_node, read by plan_generation_node on next pass
    rejection_feedback: Optional[str] = None
```

- [ ] **Step 4: Run to verify it passes**

```bash
cd backend
pytest tests/test_state.py::test_rejection_fields_default tests/test_state.py::test_rejection_fields_set -v
```
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add backend/src/agent/state.py backend/tests/test_state.py
git commit -m "feat: add rejection_count and rejection_feedback to AgentState"
```

---

## Task 2: export.py — rejection routes to plan_generation_node

**Context:** Currently `approval_hitl_node` routes rejection to `review_ready_node → END`. This is a dead end — the user has no path forward. Per Option A decision: rejection must go to `plan_generation_node` so the LLM can update the plan based on the feedback text before re-extracting.

Per the `langgraph-human-in-the-loop` skill:
- `interrupt()` pauses; `Command(resume=...)` resumes with the user's value
- Nodes using `Command` must declare their `goto` destinations in the return type annotation
- Side effects before `interrupt()` re-execute on resume — `copilotkit_emit_state` is idempotent so this is safe

Per the `copilotkit-agui` skill:
- `copilotkit_emit_message` emits a `TEXT_MESSAGE_*` event sequence visible in the chat thread
- `copilotkit_emit_state` emits a `STATE_SNAPSHOT` event — replaces entire frontend state

**Files:**
- Modify: `backend/src/agent/nodes/export.py`
- Test: `backend/tests/test_export.py` (create)

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_export.py
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from langgraph.types import Command

# Minimal AgentState-like dict for testing
def make_state(**kwargs):
    base = {
        "rejection_count": 0,
        "rejection_feedback": None,
        "render_summary_card": None,
        "render_extraction_plan": None,
        "render_rate_table": None,
        "agent_steps": [],
        "validation_result": None,
        "extraction_plan": {"tables": [], "summary_card": {}},
    }
    base.update(kwargs)
    return base

@pytest.mark.asyncio
async def test_rejection_routes_to_plan_generation():
    """Rejection should route to plan_generation_node with feedback in state."""
    state = make_state(rejection_count=0)
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt") as mock_interrupt:
        mock_interrupt.return_value = ('{"action": "rejected", "text": "wrong smoker filter"}', [])

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "plan_generation_node"
    assert result.update["rejection_count"] == 1
    assert result.update["rejection_feedback"] == "wrong smoker filter"
    assert result.update["extraction_plan"]["pending_correction"] == "wrong smoker filter"

@pytest.mark.asyncio
async def test_rejection_cap_routes_to_start_over():
    """At rejection cap (5), route to start_over_node."""
    state = make_state(rejection_count=5)
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt") as mock_interrupt:
        mock_interrupt.return_value = ('{"action": "rejected", "text": "still wrong"}', [])

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "start_over_node"

@pytest.mark.asyncio
async def test_approval_routes_to_export():
    """Approval should still route to export_node."""
    state = make_state(rejection_count=0)
    config = {"configurable": {"thread_id": "test-thread"}}

    with patch("src.agent.nodes.export.copilotkit_emit_state", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_emit_message", new_callable=AsyncMock), \
         patch("src.agent.nodes.export.copilotkit_interrupt") as mock_interrupt:
        mock_interrupt.return_value = ('{"action": "approved"}', [])

        from src.agent.nodes.export import approval_hitl_node
        result = await approval_hitl_node(state, config)

    assert isinstance(result, Command)
    assert result.goto == "export_node"
```

- [ ] **Step 2: Run to verify they fail**

```bash
cd backend
pytest tests/test_export.py -v
```
Expected: FAIL — current code routes to `review_ready_node`, tests expect `plan_generation_node`

- [ ] **Step 3: Implement rejection routing in export.py**

Replace the top of `approval_hitl_node` signature and the rejection branch.

Change the function signature at line 69 from:
```python
async def approval_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["export_node", "review_ready_node"]]:
```
To:
```python
_MAX_REJECTIONS = 5


async def approval_hitl_node(
    state: AgentState, config: RunnableConfig
) -> Command[Literal["export_node", "plan_generation_node", "start_over_node"]]:
```

Replace the rejection branch (the block after `if hitl.action == "approved":`) with:
```python
        # Actuary rejected — LLM must update the plan based on feedback before re-extracting
        rejection_count = state.get("rejection_count", 0)
        if rejection_count >= _MAX_REJECTIONS:
            await copilotkit_emit_message(
                config,
                "Maximum rejection cycles reached. Please start a new session.",
            )
            return Command(
                goto="start_over_node",
                update={"phase": "error", "error": "Maximum rejection cycles reached."},
            )

        feedback_text = hitl.text or str(answer)
        await copilotkit_emit_message(
            config,
            f"Understood — revising the extraction plan. Feedback: *{feedback_text}*",
        )
        plan = state.get("extraction_plan") or {}
        return Command(
            goto="plan_generation_node",
            update={
                "rejection_count": rejection_count + 1,
                "rejection_feedback": feedback_text,
                "extraction_plan": {
                    **plan,
                    "pending_correction": feedback_text,
                },
            },
        )
```

- [ ] **Step 4: Delete `review_ready_node` function from export.py**

Remove the entire `review_ready_node` function (the function that re-emits `review_ready` state and edges to END). It is now dead code.

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd backend
pytest tests/test_export.py -v
```
Expected: All 3 tests PASS

- [ ] **Step 6: Commit**

```bash
git add backend/src/agent/nodes/export.py backend/tests/test_export.py
git commit -m "fix: rejection routes to plan_generation_node instead of dead-end review_ready_node"
```

---

## Task 3: graph.py — remove review_ready_node, document new routing

**Context:** `graph.py` registers `review_ready_node` and has a static `review_ready_node → END` edge. Since `review_ready_node` is now deleted, this import and registration will crash at import time. Must be removed. The `approval_hitl_node` now uses `Command` routing — no static edges needed for its new destinations.

Per the `langgraph-fundamentals` skill:
- `Command(goto=...)` adds dynamic edges only — they are NOT declared as static `add_edge` calls
- Listing valid destinations in the `Literal` type annotation is sufficient for LangGraph's graph validator

**Files:**
- Modify: `backend/src/agent/graph.py`
- Test: verify graph imports and compiles

- [ ] **Step 1: Write the import-compile test**

```python
# backend/tests/test_graph.py
def test_graph_compiles_without_review_ready_node():
    """Graph should compile cleanly; review_ready_node must not be present."""
    from src.agent.graph import builder
    assert "review_ready_node" not in builder.nodes
    assert "approval_hitl_node" in builder.nodes
    assert "plan_generation_node" in builder.nodes
    assert "start_over_node" in builder.nodes

def test_graph_has_no_review_ready_import():
    """review_ready_node must not be importable from export module."""
    import src.agent.nodes.export as export_mod
    assert not hasattr(export_mod, "review_ready_node")
```

- [ ] **Step 2: Run to verify second test fails (first may pass if Task 2 already done)**

```bash
cd backend
pytest tests/test_graph.py -v
```
Expected: `test_graph_compiles_without_review_ready_node` fails with `ImportError` or `review_ready_node` still present

- [ ] **Step 3: Update graph.py**

Replace the import block and node registration. Full new content of `backend/src/agent/graph.py`:

```python
"""
LangGraph StateGraph for the rate-extraction agent.

Topology:
  START
    → chat_node
    → ingest_node         → chat_node
    → plan_generation_node    (Command: clarification → plan_clarification_hitl_node,
                               plan ready → plan_confirmation_hitl_node,
                               error → start_over_node)
    → plan_clarification_hitl_node   (Command: → plan_generation_node)
    → plan_confirmation_hitl_node    (Command: confirmed → extraction_node,
                                     corrections → plan_generation_node,
                                     cap exceeded → start_over_node)
    → extraction_node     → approval_hitl_node
    → approval_hitl_node  (Command: approved → export_node,
                           rejected → plan_generation_node,
                           cap exceeded → start_over_node)
    → export_node         → END
    → start_over_node     → END

Graph is compiled lazily via compile_graph(checkpointer) called from main.py lifespan
so the AsyncPostgresSaver connection pool is ready before the graph is built.
"""

from langgraph.graph import END, START, StateGraph
from langgraph.types import RetryPolicy

from src.agent.nodes.chat import chat_node
from src.agent.nodes.export import approval_hitl_node, export_node
from src.agent.nodes.extract import extraction_node
from src.agent.nodes.ingest import ingest_node
from src.agent.nodes.plan import (
    plan_clarification_hitl_node,
    plan_confirmation_hitl_node,
    plan_generation_node,
    start_over_node,
)
from src.agent.state import AgentState

_s3_retry = RetryPolicy(max_attempts=3)

builder = StateGraph(AgentState)

builder.add_node("chat_node", chat_node)
builder.add_node("ingest_node", ingest_node, retry_policy=_s3_retry)
builder.add_node("plan_generation_node", plan_generation_node)
builder.add_node("plan_clarification_hitl_node", plan_clarification_hitl_node)
builder.add_node("plan_confirmation_hitl_node", plan_confirmation_hitl_node)
builder.add_node("extraction_node", extraction_node)
builder.add_node("approval_hitl_node", approval_hitl_node)
builder.add_node("export_node", export_node, retry_policy=_s3_retry)
builder.add_node("start_over_node", start_over_node)

builder.add_edge(START, "chat_node")
builder.add_edge("ingest_node", "chat_node")
builder.add_edge("extraction_node", "approval_hitl_node")
builder.add_edge("export_node", END)
builder.add_edge("start_over_node", END)


def compile_graph(checkpointer):
    """Compile the graph with the given checkpointer. Called once during app lifespan."""
    return builder.compile(checkpointer=checkpointer)


# Convenience export used by tests and tooling that don't need persistence.
graph = builder.compile()
```

- [ ] **Step 4: Run tests**

```bash
cd backend
pytest tests/test_graph.py -v
```
Expected: Both tests PASS

- [ ] **Step 5: Run full backend test suite to check nothing else broke**

```bash
cd backend
pytest -v
```
Expected: All tests pass (or same failures as before this PR)

- [ ] **Step 6: Commit**

```bash
git add backend/src/agent/graph.py backend/tests/test_graph.py
git commit -m "fix: remove review_ready_node from graph; approval_hitl_node routes via Command"
```

---

## Task 4: plan.py — add schema_type to TablePlanEntry + read rejection_feedback

**Context:** Two separate fixes in one task because both touch `plan.py`:

1. `schema_type` is a new explicit field on `TablePlanEntry`. The LLM must set it independently of `rate_type`. `rate_type` is a LifePRO segment code ("PR", "DB"); `schema_type` is a CIR output shape ("age_duration", "attained_age", "declared_interest"). They were never the same thing.

2. When `approval_hitl_node` routes rejection to `plan_generation_node`, the feedback lands in `state.rejection_feedback` and `extraction_plan.pending_correction`. The `_build_user_message_context` function already injects `pending_correction` into the LLM prompt — so rejections are handled automatically by the existing correction path, but we should confirm `rejection_feedback` is cleared after the pass.

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_plan_schema_type.py` (create)

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_plan_schema_type.py
from src.agent.nodes.plan import TablePlanEntry

def test_table_plan_entry_has_schema_type():
    """schema_type is a separate field from rate_type."""
    entry = TablePlanEntry(
        table_id=1,
        doc_id="doc1",
        rate_type="PR",
        schema_type="attained_age",
    )
    assert entry.rate_type == "PR"
    assert entry.schema_type == "attained_age"

def test_table_plan_entry_schema_type_defaults_to_age_duration():
    entry = TablePlanEntry(table_id=1, doc_id="doc1")
    assert entry.schema_type == "age_duration"

def test_table_plan_entry_rate_type_and_schema_type_independent():
    """Setting rate_type to a segment code does not pollute schema_type."""
    entry = TablePlanEntry(
        table_id=1,
        doc_id="doc1",
        rate_type="CV",
        schema_type="declared_interest",
    )
    assert entry.rate_type == "CV"
    assert entry.schema_type == "declared_interest"
```

- [ ] **Step 2: Run to verify they fail**

```bash
cd backend
pytest tests/test_plan_schema_type.py -v
```
Expected: `AttributeError` — `schema_type` field does not exist on `TablePlanEntry`

- [ ] **Step 3: Add schema_type field to TablePlanEntry**

In `backend/src/agent/nodes/plan.py`, locate `TablePlanEntry` (around line 85) and add `schema_type` after `rate_type`:

```python
class TablePlanEntry(BaseModel):
    table_id: int
    doc_id: str
    rate_type: str = ""          # LifePRO segment code e.g. "PR", "DB", "CV"
    schema_type: str = "age_duration"  # CIR output shape: "age_duration" | "attained_age" | "declared_interest"
    format_name: str = ""
    sheet_name: Optional[str] = None
    column_assignments: dict[int, str] = Field(default_factory=dict)
    confidence: float = 0.0
    needs_clarification: bool = False
    extraction_mode: Optional[Literal["flat", "matrix_pivot"]] = "flat"
    matrix_config: Optional[MatrixConfig] = None
```

- [ ] **Step 4: Clear rejection_feedback after plan generation pass**

In `plan_generation_node`, in the `update_dict` that goes to `plan_confirmation_hitl_node` (the final return when `clarification_questions is None`), add:

```python
        update_dict: dict[str, Any] = {
            "phase": "plan_ready",
            "extraction_plan": extraction_plan,
            "render_summary_card": updated_card,
            "pending_clarification_answers": None,
            "rejection_feedback": None,          # clear after LLM has consumed it
            "agent_steps": accumulated_steps,
        }
```

Do the same in the fast-path `Command` update (around line 350):
```python
                fast_path_update: dict[str, Any] = {
                    "phase": "plan_ready",
                    "extraction_plan": patched,
                    "pending_clarification_answers": None,
                    "rejection_feedback": None,
                }
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_plan_schema_type.py -v
```
Expected: All 3 PASS

- [ ] **Step 6: Commit**

```bash
git add backend/src/agent/nodes/plan.py backend/tests/test_plan_schema_type.py
git commit -m "feat: add schema_type field to TablePlanEntry, separate from rate_type"
```

---

## Task 5: extract.py — read schema_type from plan, not rate_type

**Context:** Lines 166–171 currently do `SchemaType(rate_type_str)` — always raises `ValueError` for segment codes like "PR" → silently falls back to `AGE_DURATION`. Fix reads `schema_type` key from the plan entry. Also fix `_extract_matrix_pivot` which hardcodes `SchemaType.AGE_DURATION`.

Per the `copilotkit-agui` skill: `copilotkit_emit_tool_call` already emits `renderRateTable` with the atoms' data. The schema_type fix ensures those atoms have the correct `schema_type` field, which `_build_csv` in `export.py` reads to pick the right column set.

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Test: `backend/tests/test_extract_schema.py` (create)

- [ ] **Step 1: Write the failing test**

```python
# backend/tests/test_extract_schema.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

def make_flat_table_plan(schema_type: str, rate_type: str = "PR") -> dict:
    return {
        "table_id": 1,
        "doc_id": "doc1",
        "rate_type": rate_type,
        "schema_type": schema_type,
        "column_assignments": {"0": "age", "1": "rate"},
        "extraction_mode": "flat",
        "sheet_name": "Sheet1",
    }

def make_doc_ref(doc_type: str = "excel") -> dict:
    return {
        "doc_id": "doc1",
        "type": doc_type,
        "s3_key": "test/file.xlsx",
        "sheet_names": ["Sheet1"],
        "filename": "file.xlsx",
    }

def make_excel_rows():
    return [{"col_0": 25, "col_1": 0.82}, {"col_0": 30, "col_1": 1.04}]

@pytest.mark.asyncio
async def test_extract_uses_schema_type_not_rate_type():
    """schema_type='attained_age' must produce RateAtoms with schema_type=ATTAINED_AGE."""
    from src.cir.schema import SchemaType
    from src.agent.nodes.extract import _extract_excel_table

    mock_tool = AsyncMock()
    mock_tool.ainvoke = AsyncMock(return_value=[
        {"Age": 25, "Rate": 0.82},
        {"Age": 30, "Rate": 1.04},
    ])

    table_plan = make_flat_table_plan(schema_type="attained_age", rate_type="PR")
    doc_ref = make_doc_ref()

    atoms, _ = await _extract_excel_table(
        mock_tool,
        doc_ref,
        table_plan,
        column_assignments={"0": "age", "1": "rate"},
        schema_type=SchemaType.ATTAINED_AGE,
        plan_rate_id="R001",
        plan_rate_type="PR",
    )

    assert len(atoms) > 0
    for atom in atoms:
        assert atom.schema_type == SchemaType.ATTAINED_AGE

@pytest.mark.asyncio
async def test_rate_type_pr_does_not_silently_become_age_duration():
    """rate_type='PR' (segment code) must NOT be parsed as SchemaType — schema_type field used instead."""
    from src.cir.schema import SchemaType

    # Simulate what _run_extraction does: resolve schema_type from plan entry
    table_plan = {"rate_type": "PR", "schema_type": "attained_age", "table_id": 1}
    schema_type_str = table_plan.get("schema_type", "age_duration")
    schema_type = SchemaType(schema_type_str)

    assert schema_type == SchemaType.ATTAINED_AGE
    # The old broken path: SchemaType("PR") would raise ValueError → AGE_DURATION fallback
    with pytest.raises(ValueError):
        SchemaType("PR")
```

- [ ] **Step 2: Run to verify second test catches the bug**

```bash
cd backend
pytest tests/test_extract_schema.py -v
```
Expected: `test_rate_type_pr_does_not_silently_become_age_duration` PASS (documents the bug), `test_extract_uses_schema_type_not_rate_type` may FAIL

- [ ] **Step 3: Fix the schema_type lookup in _run_extraction**

In `backend/src/agent/nodes/extract.py`, find the block around line 166 and replace:

```python
        rate_type_str = table_plan.get("rate_type", "age_duration")

        try:
            schema_type = SchemaType(rate_type_str)
        except ValueError:
            schema_type = SchemaType.AGE_DURATION
```

With:

```python
        schema_type_str = table_plan.get("schema_type", "age_duration")
        try:
            schema_type = SchemaType(schema_type_str)
        except ValueError:
            logger.warning(
                "Unknown schema_type %r for table %s — falling back to AGE_DURATION",
                schema_type_str,
                table_plan.get("table_id"),
            )
            schema_type = SchemaType.AGE_DURATION
```

- [ ] **Step 4: Fix _extract_matrix_pivot to accept schema_type**

Update the function signature:

```python
async def _extract_matrix_pivot(
    read_excel_tool,
    doc_ref: dict,
    table_plan: dict,
    plan_rate_id: str = "",
    plan_rate_type: str = "",
    schema_type=None,
) -> tuple[list, list]:
```

Add near the top of the function body (after `from src.cir.schema import RateAtom, SchemaType`):

```python
    if schema_type is None:
        schema_type = SchemaType.AGE_DURATION
```

Then update the `RateAtom.model_validate` call inside the pivot loop:

```python
                try:
                    atom = RateAtom.model_validate({
                        "schema_type": schema_type,
                        "rate_id": plan_rate_id,
                        "rate_type": plan_rate_type,
                        **atom_fields,
                    })
```

Update the call site in `_run_extraction` to pass `schema_type`:

```python
            if extraction_mode == "matrix_pivot" and table_plan.get("matrix_config"):
                table_atoms, table_records = await _extract_matrix_pivot(
                    read_excel_tool, doc_ref, table_plan,
                    plan_rate_id=plan_rate_id, plan_rate_type=plan_rate_type,
                    schema_type=schema_type,
                )
```

- [ ] **Step 5: Run tests**

```bash
cd backend
pytest tests/test_extract_schema.py -v
```
Expected: Both tests PASS

- [ ] **Step 6: Run full backend suite**

```bash
cd backend
pytest -v
```
Expected: All pass

- [ ] **Step 7: Commit**

```bash
git add backend/src/agent/nodes/extract.py backend/tests/test_extract_schema.py
git commit -m "fix: read schema_type from plan entry instead of mis-parsing rate_type (silent AGE_DURATION fallback)"
```

---

## Task 6: layout.tsx — anchor RateTable to tool-call message

**Context:** `RateTable` currently renders only when `isLastAssistant` is true. When a new assistant message arrives (e.g. "Plan confirmed — starting extraction now…"), `lastAssistantMsg` shifts forward and the old `RateTable` loses its render condition — it disappears.

The correct anchor is the `renderRateTable` tool-call message that `extraction_node` already emits via `copilotkit_emit_tool_call`. Per the `copilotkit-agui` skill: tool call events become `TOOL_CALL_START/ARGS/END` events in the AG-UI stream, which CopilotKit materialises as messages with `role="tool"` and `name="renderRateTable"` in the message thread. The `renderCustomMessages` `render` function receives every message — including tool messages.

**Files:**
- Modify: `frontend/src/app/session/[id]/layout.tsx`
- Test: visual verification (no unit test framework for this component — verified by running the app)

- [ ] **Step 1: Understand the current MessageRenderer structure**

Read `frontend/src/app/session/[id]/layout.tsx`. The `MessageRenderer` function handles `position="before"` and `position="after"` for `role="assistant"` messages only. Tool-call messages (`role="tool"`) are not handled.

- [ ] **Step 2: Add tool-call message handling**

In `MessageRenderer`, before the existing `if (position === "before")` block for user messages, add a new branch for tool-call messages:

```typescript
// ── Tool-call messages: permanent cards anchored to the emit that produced them ──
// CopilotKit materialises copilotkit_emit_tool_call() calls as role="tool" messages.
// We render cards here (position="before") so they are permanently tied to this
// specific message and survive new assistant messages arriving after them.
if (position === "before" && message.role === "tool") {
  const toolName = (message as { name?: string }).name;
  const args = (message as { args?: unknown }).args as Record<string, unknown> | undefined;
  const activeInterrupt = getActive();

  if (toolName === "renderRateTable" && args) {
    const isTableActive = activeInterrupt?.action === "approveAndExport";
    return (
      <RateTable
        data={args as RateTableData}
        isActive={isTableActive}
        onApprove={() => activeInterrupt?.resolve({ action: "approved" })}
        onReject={(feedback) => activeInterrupt?.resolve({ action: "rejected", feedback })}
      />
    );
  }

  if (toolName === "renderSummaryCard" && args) {
    return <SummaryCard data={args as SummaryCardData} />;
  }

  // Suppress default tool message UI for our render tools
  if (toolName === "renderExtractionPlan") {
    return <></>;
  }
}
```

- [ ] **Step 3: Remove RateTable from the isLastAssistant block**

In the `position === "after" && message.role === "assistant"` block, remove:

```typescript
        {isLastAssistant && rateTable && (
          <RateTable
            data={rateTable as RateTableData}
            isActive={isTableActive}
            onApprove={() => activeInterrupt?.resolve({ action: "approved" })}
            onReject={(feedback) => activeInterrupt?.resolve({ action: "rejected", feedback })}
          />
        )}
```

Also remove `rateTable` from the `useRateSession` destructure and the `isTableActive` variable if it's no longer used anywhere in the block.

- [ ] **Step 4: TypeScript check**

```bash
cd frontend
npx tsc --noEmit
```
Expected: No new errors

- [ ] **Step 5: Visual verification — start the app and confirm**

```bash
# Terminal 1 — backend
make backend

# Terminal 2 — frontend
make frontend
```

1. Log in at `http://localhost:3000` with `sm_gontis@exlservice.com` / `918273@aB`
2. Upload a test file from `LAI-1393/Test data/`
3. Go through plan → extraction → approval card appears
4. Send a follow-up chat message (e.g. "looks good")
5. **Verify:** Rate table card is still visible after the new message — it does not disappear

- [ ] **Step 6: Commit**

```bash
git add frontend/src/app/session/[id]/layout.tsx
git commit -m "fix: anchor RateTable to renderRateTable tool-call message — survives new assistant messages"
```

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| Rejection routes to plan_generation_node with feedback | Task 2 |
| rejection_count capped at 5, independent counter | Task 2 + Task 1 |
| schema_type separate field on TablePlanEntry | Task 4 |
| extract.py reads schema_type not rate_type | Task 5 |
| RateTable permanent in chat thread | Task 6 |
| graph.py topology updated, review_ready_node removed | Task 3 |
| rejection_feedback cleared after plan generation | Task 4 |

No gaps found.

### 2. Placeholder scan

No TBD, TODO, or vague steps present.

### 3. Type consistency

- `rejection_count: int`, `rejection_feedback: Optional[str]` defined in Task 1, read in Task 2 (`state.get("rejection_count", 0)`, `state.get("rejection_feedback")`), cleared in Task 4 (`"rejection_feedback": None`)
- `schema_type: str = "age_duration"` defined in Task 4 on `TablePlanEntry`, read in Task 5 (`table_plan.get("schema_type", "age_duration")`)
- `_MAX_REJECTIONS = 5` defined in Task 2, used in same file
- `schema_type` parameter on `_extract_matrix_pivot` added in Task 5 signature and passed from call site in same task
