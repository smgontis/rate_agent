---
title: "fix: Emit PDF summary card eagerly from ingest node"
type: fix
status: active
date: 2026-05-13
---

# fix: Emit PDF summary card eagerly from ingest node

## Overview

After a user uploads documents and the pipeline starts, the chat panel shows no
document feedback until the LLM finishes its plan generation loop (which can take
30–60 s). The `SummaryCard` frontend component and `renderSummaryCard` backend tool
already exist and work — but they are only triggered during Step 3 of the LLM plan
loop, not at ingest time.

`parse_pdf` (Lambda MCP) already returns `page_count` and `table_count` at ingest
time. This plan stores that metadata on `DocumentRef` and emits an early
`render_summary_card` state immediately after parsing, giving the user instant
feedback while the LLM continues in the background.

## Problem Frame

`ingest_node` (line 48 of `backend/src/agent/nodes/ingest.py`) emits only
`{"phase": "plan_ready"}` after parsing completes. The `page_count` and
`table_count` values returned by `parse_pdf` are discarded — `DocumentRef` has no
fields for them. The `SummaryCard` component therefore stays hidden until the LLM
calls `renderSummaryCard` during plan generation, which is 5–10 LLM rounds later.

## Requirements Trace

- R1. Immediately after `ingest_node` completes parsing, the chat panel shows a
  summary card with document name, page count, table count, and a neutral confidence
  placeholder.
- R2. `DocumentRef` preserves `page_count` and `table_count` so downstream nodes
  (and tests) can reference them without re-reading.
- R3. The LLM-generated `renderSummaryCard` call in plan generation Step 3 is
  unchanged — it overwrites the ingest card with richer data (actual rate types,
  real confidence score).

## Scope Boundaries

- Does not change `plan_generation_node`, the system prompt, or the LLM tool loop.
- Does not add rate type detection or confidence scoring at ingest time — those
  remain LLM responsibilities.
- Does not change the Docker ingest path's `DocumentRef` construction for
  `page_count`/`table_count` beyond adding the fields with default `0` (data is
  not readily available in the inline-PDF path without extra parsing).
- Does not change `ExtractionPlanCard` or the HITL confirmation card.

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/nodes/ingest.py:36-53` — `ingest_node`: emits `{"phase": "plan_ready"}` then returns; no render card emitted
- `backend/src/agent/nodes/ingest.py:106-123` — `_parse_pdf_lambda`: calls `parse_pdf` MCP, receives `{doc_id, filename, page_count, table_count}`, but only stores `doc_id`
- `backend/src/agent/nodes/ingest.py:126-143` — `_parse_excel_lambda`: calls `get_workbook_metadata`, receives sheet metadata, stores only `doc_id`
- `backend/src/agent/state.py:52-58` — `DocumentRef`: fields are `doc_id, filename, type, s3_key, local_path, session_id` — no `page_count` or `table_count`
- `backend/src/agent/tools/render_tools.py:18-36` — `render_summary_card` tool: parameters are `doc_name, page_count, table_count, rate_types, confidence_score`
- `frontend/src/components/SummaryCard.tsx:6-12` — `SummaryCardSchema`: validates same five fields
- `backend/src/agent/nodes/plan.py:323-329` — dispatch loop intercepts `renderSummaryCard` calls: `copilotkit_emit_state(runnable_config, {"render_summary_card": tool_args})`
- `backend/src/agent/prompts/plan.py:104-106` — Step 3: LLM is instructed to call `renderSummaryCard(...)` then `renderExtractionPlan(...)` before the HITL interrupt

### Key Pattern to Follow

The dispatch loop in `plan.py:323-329` shows the exact emit pattern for
`render_summary_card` state. `ingest_node` must emit the same state key
(`"render_summary_card"`) with the same field shape so the frontend
`useRenderTool("renderSummaryCard")` hook picks it up identically.

```python
# Existing pattern in plan.py (directional, not code to copy verbatim):
await copilotkit_emit_state(runnable_config, {"render_summary_card": tool_args})
```

## Key Technical Decisions

- **State key name**: Emit `{"render_summary_card": {...}}` (snake_case key) — this
  is what `plan.py`'s dispatch loop already uses and what the frontend
  `useRenderTool` hook reads. Do not use `"renderSummaryCard"` (camelCase) as the
  state key — that is the tool name, not the state key.

- **Placeholder values for unknown fields**: At ingest time, `rate_types` is unknown
  and `confidence_score` is undefined. Emit `rate_types=[]` and
  `confidence_score=0.0`. The LLM's Step 3 call will overwrite the card with real
  values once plan generation completes. A score of 0.0 renders as "Low" confidence
  in the frontend — acceptable as a transient state while the LLM runs.

- **Multi-file aggregation**: When multiple files are uploaded, emit one summary card
  per file (one `copilotkit_emit_state` call per document). The frontend's
  `useRenderTool` renders the last received card. This is simpler than aggregating
  and consistent with how the LLM calls the tool per-document in plan generation.
  If aggregation is preferred in future, it can be added later.

- **`DocumentRef.page_count` / `table_count`**: Add these as optional fields with
  default `0`. The Docker/inline path does not easily surface these values without
  additional MCP calls, so they default to `0` on that path and are populated only
  by the Lambda path. This is not a regression — these fields are additive.

## Open Questions

### Resolved During Planning

- **Does the frontend `useRenderTool` hook accept state emitted outside an LLM tool
  call?** Yes — `copilotkit_emit_state` streams state through the AG-UI protocol
  regardless of whether it originates from a tool call or node code directly.
  `ingest_node` already uses `copilotkit_emit_state` for `{"phase": "parsing"}` on
  line 39 with no issues.

- **Will the LLM's later `renderSummaryCard` call overwrite the ingest card?** Yes —
  both emit to the same state key `"render_summary_card"`. The LLM card will
  overwrite with richer data (actual rate types, real confidence). This is the
  desired behavior.

- **Does `get_workbook_metadata` return useful counts for Excel?** Yes — it returns
  `{sheets: [{name, rows, cols}]}`. `table_count` can be set to the number of
  sheets; `page_count` is not meaningful for Excel and should emit as `0`.

### Deferred to Implementation

- Whether to add a `page_count` and `table_count` to the inline-PDF
  (`use_inline_pdf=true`) Docker path — the parsed JSON from `pdf_parser.parse_pdf`
  contains `total_pages` and a page-level table list. Implementer can populate if
  convenient, otherwise leave as `0`.

## Implementation Units

- [ ] **Unit 1: Add `page_count` and `table_count` to `DocumentRef` and populate from Lambda MCP responses**

**Goal:** Store the metadata already returned by `parse_pdf` and `get_workbook_metadata`
so `ingest_node` can emit a summary card without additional MCP round-trips.

**Requirements:** R2

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/state.py`
- Modify: `backend/src/agent/nodes/ingest.py`

**Approach:**
- In `DocumentRef`: add `page_count: int = 0` and `table_count: int = 0` with
  defaults so existing serialised state dicts remain compatible.
- In `_parse_pdf_lambda`: the `result` dict from `parse_tool.ainvoke(...)` already
  contains `page_count` and `table_count` (confirmed from `lambda/server.py:107-108`).
  Pass them to the `DocumentRef` constructor.
- In `_parse_excel_lambda`: `metadata_tool.ainvoke({"s3_key": s3_key})` returns a
  dict with a `sheets` list. Set `table_count = len(result.get("sheets", []))` and
  `page_count = 0`.
- Docker paths (`_parse_pdf_docker`, `_parse_excel_docker`): leave `page_count` and
  `table_count` as `0` (default) — no change needed unless the implementer finds
  it convenient to populate from inline-PDF parse output.

**Patterns to follow:**
- `backend/src/agent/state.py:52-58` — existing `DocumentRef` field definitions
- `backend/src/agent/nodes/ingest.py:113-122` — existing `_parse_pdf_lambda` return path

**Test scenarios:**
- Happy path Lambda PDF: `_parse_pdf_lambda` called with mock MCP returning `{doc_id: "x", page_count: 23, table_count: 4}` → `DocumentRef.page_count == 23` and `DocumentRef.table_count == 4`
- Happy path Lambda Excel: `_parse_excel_lambda` called with mock MCP returning `{sheets: [{name: "Sheet1"}, {name: "Sheet2"}]}` → `DocumentRef.table_count == 2`
- Edge case: MCP returns result missing `page_count` key → `DocumentRef.page_count` defaults to `0`, no KeyError
- Backward compat: Existing `AgentState` checkpoint dicts without `page_count`/`table_count` fields can be loaded without Pydantic validation error (default `0` handles this)

**Verification:**
- `DocumentRef(doc_id="x", filename="f.pdf", type="pdf", s3_key="k", local_path="", session_id="s")` instantiates with `page_count=0` and `table_count=0`
- After `_parse_pdf_lambda`, the returned `DocumentRef.model_dump()` dict includes `page_count` and `table_count` with non-zero values when MCP returns them

---

- [ ] **Unit 2: Emit `render_summary_card` state from `ingest_node` after parsing**

**Goal:** Immediately after all documents are parsed, emit one `render_summary_card`
state per document so the frontend `SummaryCard` component renders without waiting
for the LLM plan loop.

**Requirements:** R1

**Dependencies:** Unit 1 (needs `page_count`/`table_count` on `DocumentRef`)

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- In `ingest_node`, after `documents = await _parse_all_documents(...)` succeeds and
  before the `copilotkit_emit_state(config, {"phase": "plan_ready"})` call on line 48,
  iterate over `documents` and emit one state update per document:
  ```
  for each doc in documents:
      emit {"render_summary_card": {
          "doc_name": doc["filename"],
          "page_count": doc["page_count"],   # populated by Unit 1
          "table_count": doc["table_count"],  # populated by Unit 1
          "rate_types": [],
          "confidence_score": 0.0,
      }}
  ```
- Wrap the emit loop in a `try/except` so a render failure does not block ingest
  from returning successfully. Log a warning on failure.
- The `phase: plan_ready` emit must remain — do not remove or reorder it.

**Patterns to follow:**
- `backend/src/agent/nodes/ingest.py:39` — existing `copilotkit_emit_state` pattern
- `backend/src/agent/nodes/plan.py:323-329` — same state key and emit approach used
  in the plan dispatch loop

**Test scenarios:**
- Happy path: `ingest_node` called with state containing two `s3_keys` (one PDF, one
  Excel); mock `_parse_all_documents` returns two `DocumentRef` dicts with
  `page_count=10, table_count=2` and `page_count=0, table_count=3` respectively →
  `copilotkit_emit_state` called with `render_summary_card` payload twice, once per
  document, before the `phase: plan_ready` emit
- Happy path: `doc["filename"]` appears as `doc_name` in the emitted state — not
  `doc_id` or `s3_key`
- Edge case: `render_summary_card` emit raises an exception → ingest still returns
  `{"phase": "plan_ready", "documents": [...]}` successfully (error is swallowed
  with a log warning)
- Edge case: `documents` list is empty → no render card emitted, returns `phase:
  error` with "No s3_keys provided" (existing behavior unchanged)
- Integration: After `ingest_node` runs in a test graph, the emitted state includes
  a `render_summary_card` key before the `plan_ready` phase key

**Verification:**
- In a live dev session, upload one PDF → the `SummaryCard` renders in the chat
  panel within 2–3 s of upload-complete (before plan generation begins)
- Backend logs show "render_summary_card emitted" (or no error) during the ingest
  phase

## System-Wide Impact

- **Unchanged invariants**: The LLM's `renderSummaryCard` tool call in plan.py Step 3
  is not changed. It will overwrite the ingest-time card with richer data (real rate
  types, real confidence score). The `ExtractionPlanCard`, HITL card, and export flow
  are unaffected.
- **State key consistency**: Both the ingest-time emit and the plan-time dispatch loop
  use `"render_summary_card"` (snake_case) as the state key. This must not diverge.
- **`DocumentRef` schema change**: `page_count` and `table_count` are additive with
  defaults of `0`. Existing PostgreSQL checkpoints serialised without these fields
  will deserialise cleanly via Pydantic's default handling.
- **No graph topology change**: `ingest_node` still transitions to `plan_generation_node`
  via the same routing logic.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `parse_pdf` MCP result dict missing `page_count` key on some code paths | Use `.get("page_count", 0)` — not direct key access — in `_parse_pdf_lambda` |
| `get_workbook_metadata` result shape differs from expected `{sheets: [...]}` | Use `.get("sheets", [])` with `len(...)` — fails gracefully to `table_count=0` |
| Emitting `confidence_score=0.0` shows "Low" badge transiently before LLM overwrites | Acceptable UX trade-off; the LLM card replaces it within ~10–30 s. If unacceptable, omit the confidence bar from the ingest-time card by sending `confidence_score=-1` and adding a guard in `SummaryCard.tsx` — defer to implementation judgment |
| Docker/inline path leaves `page_count=0` — ingest card shows "0 pages" | Document as known limitation; Lambda path is the production target |

## Sources & References

- Agent-native audit (this session): identified ingest-time silent action anti-pattern
- `backend/src/agent/nodes/ingest.py` — primary change file
- `backend/src/agent/state.py` — `DocumentRef` schema
- `backend/src/agent/nodes/plan.py:323-329` — existing `render_summary_card` emit pattern
- `backend/src/agent/tools/render_tools.py` — tool schema (parameter names must match)
- `frontend/src/components/SummaryCard.tsx` — `SummaryCardSchema` (field names must match)
- `lambda/server.py:107-108` — confirms `parse_pdf` returns `page_count` and `table_count`
