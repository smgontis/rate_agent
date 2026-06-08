---
date: 2026-05-14
topic: langgraph-node-bug-fixes
---

# LangGraph Node Bug Fixes

## Problem Frame

Four bugs were identified in the LangGraph node implementations via a fundamentals audit. Two are runtime crashes (NameError, re-ingest loop), one causes incorrect UI state (premature phase signal), and one causes silently lost user input (interrupt inside tool loop). Together they degrade or break the plan confirmation and correction flows.

> **Note (review finding):** Bug 1 may already be fixed in the current codebase — the line 172 variable reference reads `answer`, not `response`, in the current HEAD. Planning should verify this before implementing R1.

## Requirements

**Bug 1 — NameError crash in correction path**
- R1. Verify `plan_confirmation_hitl_node` uses `answer` (returned by `copilotkit_interrupt` at line 152) and not `response` when building `correction_text` at line 172. If `response` is still present, replace it with `answer`. If already fixed, close R1 with no changes.

**Bug 2 — Premature `plan_ready` phase signal**
- R2. `plan_generation_node` must not emit `phase: plan_ready` before plan generation begins. Remove the stray `copilotkit_emit_state(config, {"phase": "plan_ready"})` at line 106; only the `phase: plan_generating` emit that follows it should remain.

**Bug 3 — `interrupt()` inside LLM tool dispatch loop**
- R3. `copilotkit_interrupt` for clarifying questions must not be called inside the `_run_plan_generation` tool loop. When the graph suspends mid-loop and later resumes, it re-enters `plan_generation_node` from the top, discarding all loop progress and user clarification context.
- R4. Pending clarification questions must be stored in state before the interrupt, and the graph must be resumed via a dedicated node named `plan_clarification_hitl_node` that mirrors the existing `plan_confirmation_hitl_node` pattern. `plan_generation_node` returns `Command(goto='plan_clarification_hitl_node', ...)` when clarification is pending, and `Command(goto='plan_confirmation_hitl_node', ...)` when the plan is ready.
- R5. The static edge `plan_generation_node → plan_confirmation_hitl_node` (graph.py line 58) must be removed and replaced by `Command`-based routing from `plan_generation_node`, since `plan_generation_node` must now branch conditionally.
- R6. `AgentState` must gain an optional `pending_clarification_questions: Optional[list[dict]] = None` field. `plan_generation_node` writes pending questions to it; `plan_clarification_hitl_node` clears it to `None` after the user answers. Answers are JSON-serialised and injected as context into the next `plan_generation_node` entry. Empty answers (`{}`) are treated as "proceed with best guess."

**Bug 4 — `s3_keys` not cleared on reset**
- R7. `start_over_node` must reset `s3_keys` to `[]` alongside the existing `documents: []` reset. Without this, `chat_node`'s `if s3_keys and not documents:` guard fires on the next graph entry and re-ingests the old files.

## Success Criteria
- A plan correction where `hitl.text` is empty no longer raises `NameError` (or R1 is confirmed already fixed).
- The frontend does not flash a plan-ready UI state before plan generation completes.
- A user answering a clarification question during plan generation sees their answer injected into the system prompt on the next `plan_generation_node` entry; the LLM does not receive a bare "Analyze documents" prompt without the clarification context.
- After `start_over_node` runs, the next graph entry does not re-trigger ingest.

## Scope Boundaries
- Bugs 1, 2, and 4 require no changes to graph topology — those are node-internal or state field fixes. Bug 3 is the exception:
- Bug 3 requires a new `plan_clarification_hitl_node`, a new `AgentState` field, removal of the static edge `plan_generation_node → plan_confirmation_hitl_node`, and addition of `Command`-based routing in `plan_generation_node`.
- Do not change the `documents` list reducer strategy — overwrite semantics are correct for the happy path.

## Key Decisions
- **Bug 3 HITL node pattern**: Use the same `Command(goto=..., update=...)` pattern as `plan_confirmation_hitl_node` rather than trying to resume the tool loop. Reason: LangGraph always re-enters from the top of a node on resume; storing loop state in state and re-driving the LLM is simpler and more durable than attempting mid-loop checkpointing.
- **Bug 3 static edge removal**: The existing `builder.add_edge("plan_generation_node", "plan_confirmation_hitl_node")` must be replaced by `Command` returns in `plan_generation_node`. No new `add_edge` back to `plan_generation_node` is needed since LangGraph `Command` routing does not require pre-declared edges.
- **Bug 4 fix location**: Clear `s3_keys` in `start_over_node`, not in `chat_node`. Reason: `chat_node` routing logic should stay a read-only guard; state resets belong in terminal/reset nodes.

## Dependencies / Assumptions
- `pending_clarification_questions` field must be added to `AgentState` (R6) before `plan_generation_node` or `plan_clarification_hitl_node` can reference it.
- Frontend already handles the `clarifyQuestions` interrupt action (used in the existing inline interrupt call at `plan.py:363`); `plan_clarification_hitl_node` reuses the same action name and the same `{answers: Record<string,string>}` resolve shape.

## Outstanding Questions

### Deferred to Planning
- [Affects R4][Technical] Should `plan_clarification_hitl_node` cap repeated clarification cycles (analogous to `_MAX_CORRECTIONS` in `plan_confirmation_hitl_node`), or is one clarification round sufficient?
- [Affects R6][Technical] Should clarification answers from prior rounds persist across multiple plan correction cycles, or be cleared on each new `plan_generation_node` entry?

## Next Steps
-> `/ce-plan` for structured implementation planning
