---
title: "fix: LangGraph node bug fixes (phase signal, clarification HITL, reset guard)"
type: fix
status: active
date: 2026-05-14
origin: docs/brainstorms/2026-05-14-langgraph-node-bug-fixes-requirements.md
---

# fix: LangGraph Node Bug Fixes

## Overview

Four bugs in the LangGraph agent nodes degrade or break the plan confirmation and correction flows:
- A stray `plan_ready` phase emit causes the frontend to flash the confirmation card prematurely (Bug 2).
- The `copilotkit_interrupt` for clarifying questions fires inside the LLM tool loop; on resume, the entire loop restarts discarding context (Bug 3).
- `start_over_node` does not reset `s3_keys`, causing a re-ingest loop after session reset (Bug 4).
- Bug 1 (`response` NameError) was verified as **already fixed** in HEAD — line 172 already uses `answer`. Unit 1 is a verify-and-close with no code changes expected.

A pre-existing CI breakage was also found during review: three test mocks in `test_agent_graph.py` return a bare string for `copilotkit_interrupt` but the nodes do a 2-tuple unpack — these are fixed in Unit 0 before any other changes.

## Problem Frame

During a LangGraph fundamentals audit, four issues were identified across `backend/src/agent/nodes/plan.py`, `backend/src/agent/state.py`, and `backend/src/agent/graph.py`. The most structural is Bug 3: `copilotkit_interrupt` is called inside `_run_plan_generation`, a plain async helper function. LangGraph checkpoints at the node boundary, not mid-function, so on resume `plan_generation_node` re-enters from scratch, discarding all LLM rounds and the user's clarification answers. The fix requires a dedicated HITL node following the established `plan_confirmation_hitl_node` pattern.

(See origin: `docs/brainstorms/2026-05-14-langgraph-node-bug-fixes-requirements.md`)

## Requirements Trace

- R1. Verify `plan_confirmation_hitl_node` uses `answer` not `response` at line 172 — **already fixed in HEAD**.
- R2. Remove stray `copilotkit_emit_state({"phase": "plan_ready"})` at plan.py line 106.
- R3. Remove `copilotkit_interrupt` from inside `_run_plan_generation` tool loop.
- R4. Add dedicated `plan_clarification_hitl_node`; `plan_generation_node` routes to it when clarification is pending.
- R5. Remove static edge `plan_generation_node → plan_confirmation_hitl_node`; replace with `Command`-based routing from `plan_generation_node`.
- R6. Add two new `AgentState` fields: `pending_clarification_questions: Optional[list[dict[str, Any]]] = None` and `pending_clarification_answers: Optional[dict[str, str]] = None`.
- R7. Add `s3_keys: []` to `start_over_node` reset dict.

## Scope Boundaries

- Bugs 1, 2, and 4 are node-internal or state field fixes — no graph topology changes.
- Bug 3 changes graph topology: new node, removed static edge, `Command` returns from `plan_generation_node`.
- Do not change `documents` list reducer strategy (overwrite semantics are correct).
- No frontend changes required — `plan_clarification_hitl_node` reuses the existing `clarifyQuestions` action name and `{answers: Record<string,string>}` resolve shape already handled in `useAgentActions.tsx`.
- No changes to `plan_confirmation_hitl_node` logic — it is the reference pattern, not a target.
- Pre-existing broken test mocks (`test_agent_graph.py` lines 321, 342, 364) are **in scope** — fixing them in Unit 0 before any other changes to avoid compounding CI noise.

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/nodes/plan.py` — all four bugs live here (lines 106, 152–210, 222–231, 359–370)
- `backend/src/agent/nodes/export.py` — `approval_hitl_node` is a second reference for the HITL Command pattern
- `backend/src/agent/graph.py` — topology: static edge at line 58 must be removed; new node must be registered
- `backend/src/agent/state.py` — `AgentState` field addition site
- `backend/tests/test_agent_graph.py` — tests for `plan_confirmation_hitl_node` at lines 308–370; `test_graph_compiles_all_nodes` at line 77 must be updated

### HITL Node Reference Pattern (`plan_confirmation_hitl_node`)

```
1. Guard clause (check count/condition) → early Command return if triggered
2. answer, _msgs = copilotkit_interrupt(action=..., args=...)  [2-tuple unpack]
3. Parse answer (json.loads if str, then domain parsing)
4. Return Command(goto=..., update={...}) for each outcome
5. except GraphInterrupt: raise   [MUST come before except Exception]
6. except Exception: return Command(goto="start_over_node", update={"phase":"error",...})
```

### Institutional Learnings

- `copilotkit_interrupt` returns a 2-tuple `(answer, _msgs)` — never unpack as single value.
- `except GraphInterrupt: raise` MUST be the first `except` clause; bare `except Exception` swallows the HITL pause silently routing to error handler. (See `memory/feedback_copilotkit_interrupt_api.md`)
- All HITL nodes must return `Command(goto=..., update={...})`, never a plain dict.
- Phase must be emitted via `copilotkit_emit_state` before blocking on `copilotkit_interrupt` so the frontend can render the card.

### Inline Clarification Interrupt (Current — to be removed from `_run_plan_generation`)

```python
# Current lines 359–370 in _run_plan_generation — REMOVE THIS BLOCK
clarify_answer, _msgs = copilotkit_interrupt(
    action="clarifyQuestions",
    args={"questions": questions},
)
messages.append(ToolMessage(content=str(clarify_answer), tool_call_id=tc["id"]))
```

The `questions` list has shape `list[dict]` with keys `question_id`, `question`, `table_id?`, `context?`.
Frontend resolves with `{"answers": {"question_id": "answer_text", ...}}`.

## Key Technical Decisions

- **Bug 3 — Two separate state fields (not one)**: The doc review identified a type collision: a single `pending_clarification_questions` field cannot hold both `list[dict]` (questions written by `plan_generation_node`) and `dict[str, str]` (answers written by `plan_clarification_hitl_node`). The fix uses two distinct fields:
  - `pending_clarification_questions: Optional[list[dict[str, Any]]] = None` — written by `plan_generation_node`, cleared to `None` by `plan_clarification_hitl_node`
  - `pending_clarification_answers: Optional[dict[str, str]] = None` — written by `plan_clarification_hitl_node`, cleared to `None` by `plan_generation_node` after injecting as context

- **Bug 3 — `_run_plan_generation` returns a tuple**: Instead of embedding a sentinel key in the plan dict (which could contaminate `extraction_plan` if stripping is forgotten), `_run_plan_generation` returns `tuple[dict, Optional[list[dict]]]`. The first element is the plan dict; the second is either `None` (plan complete) or the questions list (clarification needed). `plan_generation_node` checks the second element to route.

- **Bug 3 — `plan_generation_node` error paths must return `Command`**: After removing the static edge `plan_generation_node → plan_confirmation_hitl_node`, plain dict returns from `plan_generation_node` have no routing target — LangGraph raises `InvalidUpdateError` at runtime. All error/early return paths in `plan_generation_node` must be `Command(goto="start_over_node", update={"phase": "error", "error": ...})`. The one existing `Command` path (Bug 3 fix) plus error wrapping makes the function fully `Command`-returning.

- **Bug 3 — Phase emit before clarification interrupt**: `plan_clarification_hitl_node` emits `{"phase": "plan_ready"}` before calling `copilotkit_interrupt` — this signals to the frontend that the plan phase is in a ready/pause state while the user answers questions. Using `plan_generating` here would show a spinner while the user is reading and answering, which is wrong UX.

- **Bug 3 — Answers injected as HumanMessage on re-entry**: On re-entry to `plan_generation_node` after clarification, `pending_clarification_answers` is read and JSON-serialised into a `HumanMessage` appended to the start of the messages list. The field is cleared to `None` by setting it in the `Command` update so it does not re-inject on subsequent rounds.

- **Bug 3 — No clarification cycle cap**: No cap on repeated clarification cycles in this implementation. One clarification round is the expected case; infinite loops are prevented by `_MAX_LLM_ROUNDS` in `plan_generation_node`.

- **Bug 3 — Answers from prior rounds do not persist across plan correction cycles**: `pending_clarification_answers` is cleared after injection. Each `plan_generation_node` re-entry starts fresh.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification.*

```
Before (Bug 3):
  plan_generation_node (returns dict)
    └─[static edge]─→ plan_confirmation_hitl_node

  Inside _run_plan_generation:
    if ask_clarifying_questions tool:
      copilotkit_interrupt(...)  ← WRONG: mid-function, restarts from scratch on resume

After (Bug 3):
  plan_generation_node (returns Command)
    ├─[clarification pending]─→ plan_clarification_hitl_node
    │                              └─[Command(goto="plan_generation_node")]─→ plan_generation_node
    └─[plan ready]─────────────→ plan_confirmation_hitl_node

  _run_plan_generation returns tuple[dict, Optional[list[dict]]]:
    if ask_clarifying_questions tool:
      return ({}, questions)  ← second element is the questions list

  plan_generation_node checks tuple[1]:
    if questions: Command(goto="plan_clarification_hitl_node", update={"pending_clarification_questions": questions})
    else: Command(goto="plan_confirmation_hitl_node", update={"extraction_plan": plan_dict})

  On re-entry to plan_generation_node:
    if pending_clarification_answers:
      inject answers as HumanMessage
      clear field (pending_clarification_answers=None in Command update)
    proceed with LLM loop
```

**State field lifecycle:**
```
pending_clarification_questions:
  None (default)
  → [plan_generation_node writes questions] → list[dict]
  → [plan_clarification_hitl_node reads and clears] → None

pending_clarification_answers:
  None (default)
  → [plan_clarification_hitl_node writes answers_dict] → dict[str, str]
  → [plan_generation_node reads, injects as HumanMessage, clears] → None
```

## Implementation Units

- [ ] **Unit 0: Fix pre-existing broken test mocks**

**Goal:** Fix three test mocks in `test_agent_graph.py` that return a bare string for `copilotkit_interrupt` but the HITL nodes unpack as a 2-tuple — this breaks CI independently of this plan's changes.

**Requirements:** Pre-existing CI fix (not from requirements doc)

**Dependencies:** None (fix first, before any other changes)

**Files:**
- Modify: `backend/tests/test_agent_graph.py`

**Approach:**
- Lines 321, 342, 364 (approximately): `mock_interrupt.return_value = "confirmed"` → `mock_interrupt.return_value = ("confirmed", [])`.
- Same change at all three sites — any mock of `copilotkit_interrupt` that currently returns a bare string.
- No other changes to test logic.

**Test scenarios:**
- All three affected tests pass after the mock fix.

**Verification:**
- `grep -n 'return_value.*"confirmed"' backend/tests/test_agent_graph.py` returns no bare-string cases.
- `pytest backend/tests/test_agent_graph.py -v` passes with no failures from the HITL node tests.

---

- [ ] **Unit 1: Verify Bug 1 (R1) — no code change expected**

**Goal:** Confirm `plan_confirmation_hitl_node` already uses `answer` at line 172 and close R1.

**Requirements:** R1

**Dependencies:** None

**Files:**
- Verify: `backend/src/agent/nodes/plan.py` (read lines 165–180)

**Approach:**
- Read line 172. If it is `hitl.text or str(answer)` → R1 is confirmed fixed, no changes needed.
- If it is `hitl.text or str(response)` → replace `response` with `answer`.

**Test scenarios:**
- Test expectation: none — this is a verify-only step with no behavioral change.

**Verification:**
- Line 172 contains `answer`, not `response`. No diff produced.

---

- [ ] **Unit 2: Remove stray `plan_ready` emit (R2)**

**Goal:** Remove the premature `copilotkit_emit_state({"phase": "plan_ready"})` at line 106 so the frontend does not flash the confirmation card before plan generation begins.

**Requirements:** R2

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`

**Approach:**
- Delete the single line `await copilotkit_emit_state(config, {"phase": "plan_ready"})` at approximately line 106.
- The next emit (lines 107–115) emits `{"phase": "plan_generating", ...}` and must remain.
- No other changes to `plan_generation_node`.

**Patterns to follow:**
- `backend/src/agent/nodes/export.py` — `export_node` emits `{"phase": "exporting"}` as its first emit, then does work. Same single-emit-at-start pattern.

**Test scenarios:**
- Happy path: `plan_generation_node` emits exactly one phase signal at startup (`plan_generating`), not two.
- Error path: if `plan_generation_node` errors before LLM call, only `plan_generating` was emitted (no phantom `plan_ready`).

**Verification:**
- `grep -n "plan_ready" backend/src/agent/nodes/plan.py` returns no results inside `plan_generation_node`.

---

- [ ] **Unit 3: Add two clarification state fields to `AgentState` (R6)**

**Goal:** Add two typed fields that carry questions out of `plan_generation_node` and answers back in — using distinct fields for distinct types prevents the type collision identified in doc review.

**Requirements:** R6

**Dependencies:** None (independent; must land before Units 4 and 5)

**Files:**
- Modify: `backend/src/agent/state.py`

**Approach:**
- Add both fields after `correction_count`:
  ```python
  pending_clarification_questions: Optional[list[dict[str, Any]]] = None
  pending_clarification_answers: Optional[dict[str, str]] = None
  ```
- `pending_clarification_questions` carries the questions list from `plan_generation_node` to `plan_clarification_hitl_node`.
- `pending_clarification_answers` carries the answers dict from `plan_clarification_hitl_node` back to `plan_generation_node`.
- No reducer needed on either field — overwrite semantics (last write wins) are correct.
- Ensure `Any` is imported from `typing` if not already present.

**Patterns to follow:**
- `backend/src/agent/state.py` lines 73–99 — existing `Optional[dict[str, Any]] = None` fields.

**Test scenarios:**
- Test expectation: none — pure schema addition, no behavioral change in this unit.

**Verification:**
- `AgentState` has both `pending_clarification_questions: Optional[list[dict[str, Any]]] = None` and `pending_clarification_answers: Optional[dict[str, str]] = None`.
- `make generate-phases` runs cleanly (field additions do not affect Phase enum codegen).

---

- [ ] **Unit 4: Refactor `plan_generation_node` and `_run_plan_generation` for clarification HITL (R3, R4, R5)**

**Goal:** Remove the inline `copilotkit_interrupt` from `_run_plan_generation`; refactor `plan_generation_node` to return `Command` routing to `plan_clarification_hitl_node` when questions are pending or `plan_confirmation_hitl_node` when the plan is ready. All error paths must also return `Command` since there is no longer a static edge.

**Requirements:** R3, R4, R5

**Dependencies:** Unit 3 (needs both state fields)

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**

*In `_run_plan_generation` (the tool loop helper):*
- Change return type to `tuple[dict, Optional[list[dict]]]`.
- When `ask_clarifying_questions` fires: extract the `questions` list from the tool args and `return ({}, questions)` immediately — second element signals clarification needed.
- On normal completion: `return (extraction_plan_dict, None)` — second element `None` signals plan ready.
- Remove the `copilotkit_interrupt` block entirely (approximately lines 359–370).

*In `plan_generation_node`:*
- Read `pending_clarification_answers` from state at the top. If non-None, construct a `HumanMessage` with the JSON-serialised answers and prepend it to the messages list before the LLM loop; clear it in the final `Command` update by setting `pending_clarification_answers=None`.
- Unpack `_run_plan_generation` result as `plan_dict, questions = await _run_plan_generation(...)`.
- If `questions` is not None: return `Command(goto="plan_clarification_hitl_node", update={"pending_clarification_questions": questions, "phase": "plan_ready"})`.
- If `questions` is None: return `Command(goto="plan_confirmation_hitl_node", update={"extraction_plan": plan_dict, "phase": "plan_ready", "pending_clarification_answers": None})`.
- **All error/early-return paths** must return `Command(goto="start_over_node", update={"phase": "error", "error": ...})` — plain dict returns have no routing after the static edge is removed. This includes: no-documents early return, `_run_plan_generation` exception, and any other error branch.
- Return type annotation: `Command[Literal["plan_clarification_hitl_node", "plan_confirmation_hitl_node", "start_over_node"]]`.
- Keep `except GraphInterrupt: raise` — it remains relevant because `plan_clarification_hitl_node` raises `GraphInterrupt` when it suspends.

**Patterns to follow:**
- `plan_confirmation_hitl_node` return type annotation: `Command[Literal["plan_generation_node", "start_over_node", "extraction_node"]]`
- `_run_plan_generation` for fallback/error: `_fallback_plan(documents)` pattern is already in place

**Test scenarios:**
- Happy path: `plan_generation_node` completes without clarification → returns `Command(goto="plan_confirmation_hitl_node", update={"phase": "plan_ready", "extraction_plan": {...}, "pending_clarification_answers": None})`.
- Clarification path: LLM calls `ask_clarifying_questions` → `_run_plan_generation` returns `({}, [{"question_id": "q1", ...}])` → `plan_generation_node` returns `Command(goto="plan_clarification_hitl_node", update={"pending_clarification_questions": [...]})`.
- Re-entry path: `pending_clarification_answers` is `{"q1": "answer text"}` → HumanMessage injected → LLM loop runs from round 0 with context → plan generated.
- Empty answers path: `pending_clarification_answers` is `{}` → inject as "no clarification provided, proceed with best guess" message → LLM proceeds.
- Error path: LLM call raises exception → `Command(goto="start_over_node", update={"phase": "error", "error": str(exc)})`.
- No documents path: early return `Command(goto="start_over_node", update={"phase": "error", "error": "No documents..."})`.

**Verification:**
- `plan_generation_node` type annotation includes `start_over_node` as a goto literal.
- No `copilotkit_interrupt` call exists inside `_run_plan_generation`.
- `grep -n "copilotkit_interrupt" backend/src/agent/nodes/plan.py` returns only the `plan_confirmation_hitl_node` call site (and the new `plan_clarification_hitl_node` added in Unit 5).
- No plain dict returns in `plan_generation_node`.

---

- [ ] **Unit 5: Add `plan_clarification_hitl_node` and update graph (R4, R5)**

**Goal:** Add the new HITL node that pauses for user clarification answers and resumes `plan_generation_node` with answers written to `pending_clarification_answers`; update graph topology.

**Requirements:** R4, R5

**Dependencies:** Units 3 and 4

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Modify: `backend/src/agent/graph.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**

*`plan_clarification_hitl_node` in `plan.py`:*
- Signature: `async def plan_clarification_hitl_node(state: AgentState, config: RunnableConfig) -> Command[Literal["plan_generation_node"]]`
- Emit `{"phase": "plan_ready"}` via `copilotkit_emit_state` so the frontend shows the plan-ready state (not a spinner) while the user reads and answers questions.
- Read `pending_clarification_questions` from state to get the questions list for the interrupt args.
- Call `answer, _msgs = copilotkit_interrupt(action="clarifyQuestions", args={"questions": questions})`.
- Parse: `clarify_answer = json.loads(answer) if isinstance(answer, str) else answer`. Extract `answers_dict = clarify_answer.get("answers", clarify_answer)`.
- Return `Command(goto="plan_generation_node", update={"pending_clarification_answers": answers_dict, "pending_clarification_questions": None})`.
- `except GraphInterrupt: raise` before `except Exception`.
- Error fallback: `Command(goto="plan_generation_node", update={"pending_clarification_answers": None, "pending_clarification_questions": None})` — re-enter plan generation without answers rather than routing to `start_over_node`.

*`graph.py`:*
- Import `plan_clarification_hitl_node` from `src.agent.nodes.plan`.
- `builder.add_node("plan_clarification_hitl_node", plan_clarification_hitl_node)`.
- Remove `builder.add_edge("plan_generation_node", "plan_confirmation_hitl_node")` (line 58).
- No new static edges needed — routing is fully `Command`-driven.

*`test_agent_graph.py`:*
- `test_graph_compiles_all_nodes`: add `"plan_clarification_hitl_node"` to the expected nodes list.

**Patterns to follow:**
- `plan_confirmation_hitl_node` in `backend/src/agent/nodes/plan.py` — full HITL node pattern reference.
- `approval_hitl_node` in `backend/src/agent/nodes/export.py` — second reference for tuple unpack + Command pattern.
- Graph node registration: `builder.add_node("plan_confirmation_hitl_node", plan_confirmation_hitl_node)` at graph.py line 48.

**Test scenarios:**
- Happy path: interrupt fires, user submits `{answers: {q1: "text"}}`, node returns `Command(goto="plan_generation_node", update={"pending_clarification_answers": {"q1": "text"}, "pending_clarification_questions": None})`.
- String answer path: `answer` is a JSON string `'{"answers": {"q1": "text"}}'` → parsed correctly.
- Empty answers path: `answer` is `{"answers": {}}` → `answers_dict` is `{}` → stored as `{}`, handled gracefully on re-entry.
- GraphInterrupt re-raised: the interrupt propagates to LangGraph rather than being swallowed.
- Graph compiles: `test_graph_compiles_all_nodes` passes with `plan_clarification_hitl_node` included.
- Graph has no static edge `plan_generation_node → plan_confirmation_hitl_node`.

**Verification:**
- `grep -n "plan_clarification_hitl_node" backend/src/agent/graph.py` shows `add_node` registration.
- `grep -n "add_edge.*plan_generation_node.*plan_confirmation" backend/src/agent/graph.py` returns no results.
- `test_graph_compiles_all_nodes` passes.

---

- [ ] **Unit 6: Fix `start_over_node` reset guard (R7)**

**Goal:** Add `s3_keys: []` and both clarification state fields to `start_over_node`'s return dict so that after a session reset, the re-ingest guard does not fire and no stale clarification state survives the reset.

**Requirements:** R7

**Dependencies:** Unit 3 (needs both clarification fields in state before referencing them in reset)

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- In `start_over_node` (approximately lines 222–231), add to the return dict:
  - `"s3_keys": []`
  - `"pending_clarification_questions": None`
  - `"pending_clarification_answers": None`
- Alongside the existing `"documents": []` field.
- No other changes.

**Patterns to follow:**
- The existing `"documents": []` field in the same dict — same pattern, same intent.

**Test scenarios:**
- Happy path: after `start_over_node` returns, `state["s3_keys"]` is `[]` and both clarification fields are `None`.
- Guard path: on the next graph entry after reset, `chat_node`'s `if s3_keys and not documents` condition evaluates to `False` (both empty), so it proceeds to conversational response rather than triggering ingest.
- Stale clarification guard: re-entering `plan_generation_node` after a reset does not inject stale clarification answers.

**Verification:**
- `grep -n "s3_keys" backend/src/agent/nodes/plan.py` shows `"s3_keys": []` in the `start_over_node` return dict.
- `grep -n "pending_clarification" backend/src/agent/nodes/plan.py` shows both `None` resets in `start_over_node`.

## System-Wide Impact

- **Interaction graph:** Removing the static edge `plan_generation_node → plan_confirmation_hitl_node` means `graph.py` compilation will fail at startup if `plan_generation_node` returns a plain dict. All return paths must be `Command`.
- **State lifecycle risks:** `pending_clarification_questions` must be cleared to `None` by `plan_clarification_hitl_node` on every exit path. `pending_clarification_answers` must be cleared to `None` by `plan_generation_node` after injection (included in the `Command` update).
- **API surface parity:** No frontend changes needed. The `clarifyQuestions` interrupt action and `{answers: Record<string,string>}` resolve shape are already wired in `useAgentActions.tsx`.
- **Unchanged invariants:** `plan_confirmation_hitl_node` logic is not touched.
- **Integration coverage:** The full happy-path cycle (ingest → plan_generation → clarification HITL → plan_generation re-entry → plan_confirmation HITL → extraction) cannot be verified by unit tests alone — requires an E2E session with a document that triggers the LLM to call `ask_clarifying_questions`.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `plan_generation_node` return type change breaks existing tests that assert `dict` return | Update `test_plan_generation_node_returns_plan` to expect a `Command` return with goto target |
| Stale `pending_clarification_questions` if `plan_clarification_hitl_node` error path forgets to clear | Both success and error `Command` returns include `"pending_clarification_questions": None` |
| Stale `pending_clarification_answers` if `plan_generation_node` success path forgets to clear | Include `"pending_clarification_answers": None` in the `Command` update to `plan_confirmation_hitl_node` |
| `except GraphInterrupt: raise` missing in new HITL node | Use `plan_confirmation_hitl_node` as verbatim reference; verify in test assertions |

## Sources & References

- **Origin document:** [docs/brainstorms/2026-05-14-langgraph-node-bug-fixes-requirements.md](docs/brainstorms/2026-05-14-langgraph-node-bug-fixes-requirements.md)
- **Reference HITL pattern:** `backend/src/agent/nodes/plan.py` — `plan_confirmation_hitl_node`
- **Reference HITL pattern:** `backend/src/agent/nodes/export.py` — `approval_hitl_node`
- **Graph topology:** `backend/src/agent/graph.py`
- **State schema:** `backend/src/agent/state.py`
- **Frontend clarifyQuestions handler:** `frontend/src/hooks/useAgentActions.tsx` lines 340–370
- **Institutional learnings:** `memory/feedback_copilotkit_interrupt_api.md` — HITL 2-tuple return, GraphInterrupt re-raise requirement