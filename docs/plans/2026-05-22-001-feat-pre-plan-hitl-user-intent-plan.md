---
title: "feat: Pre-Planning HITL — Capture User Intent Before Plan Generation"
type: feat
status: active
date: 2026-05-22
origin: docs/brainstorms/pre-plan-hitl-requirements.md
---

# feat: Pre-Planning HITL — Capture User Intent Before Plan Generation

## Overview

Inserts a new HITL node (`pre_plan_hitl_node`) between `ingest_node` and `plan_generation_node` in the LangGraph graph. After ingest completes and the summary card is shown, the graph pauses and asks the actuary four intent-capture questions (rate types, table scope, modifiers, free-text notes) before the LLM starts planning. The captured intent is injected as a new `## User Extraction Intent` section in the plan generation system prompt and persists across all correction cycles for the session.

## Problem Frame

`plan_generation_node` runs 4 LLM rounds (~1–2 min) using only raw MCP document output — no user direction. When the LLM guesses wrong, the actuary corrects via `plan_confirmation_hitl_node`, triggering another 1–2 min cycle, repeatable up to 10 times. Actuaries know their documents; a 30-second pre-planning form avoids the most common wrong-first-plan scenarios. (see origin: `docs/brainstorms/pre-plan-hitl-requirements.md`)

## Requirements Trace

- R1. After upload + ingest, the UI pauses and shows the 4-question form before any LLM planning starts
- R2. User answers are stored in `AgentState.pre_plan_user_intent`
- R3. The plan generation prompt includes a `## User Extraction Intent` section when intent is present; the section is omitted when intent is absent/empty
- R4. If the node errors before the interrupt, planning still proceeds (no regression to pipeline); `GraphInterrupt` is always re-raised
- R5. Intent persists for the full session — all correction re-runs of `plan_generation_node` benefit from it
- R6. `start_over_node` resets `pre_plan_user_intent` to `None` on session reset
- R7. `plan_clarification_hitl_node` and the correction loop are unaffected
- R8. **Outcome:** Average `correction_count` per session decreases measurably within the first 10 sessions, observable via the `skill_experiences` table

## Scope Boundaries

- Frontend component (`useExtractionPreferencesInterrupt`, `ExtractionPreferencesForm`) — separate session, out of scope here
- No new `Phase` enum value needed — node emits `phase='plan_ready'` (existing `PLAN_READY` value) to keep phase stable while the form is shown; emitting `parsing` would cause a visible phase regression since `ingest_node` already exited at `plan_ready`
- No per-user intent history/personalisation — deferred (use `get_user_preferences` pattern later)
- No adaptive question set based on document type — non-goal
- No changes to extraction, approval, or export nodes

### Deferred to Separate Tasks

- Frontend interrupt handler + form component: separate frontend session already handed off

## Context & Research

### Relevant Code and Patterns

- **HITL node canonical pattern:** `plan_clarification_hitl_node` in `backend/src/agent/nodes/plan.py` (lines 336–384) — exact template to follow: emit state → interrupt → parse answer → `Command` return → `except GraphInterrupt: raise` → `except Exception` fallback
- **State field pattern:** `pending_clarification_answers: Optional[dict[str, str]] = None` in `backend/src/agent/state.py` — type and default to mirror
- **System prompt injection:** `_run_plan_generation()` in `backend/src/agent/nodes/plan.py` (lines 539–550) — existing `.format()` call with 5 kwargs; new `{user_intent_context}` kwarg must be added atomically
- **start_over_node reset dict:** `backend/src/agent/nodes/plan.py` (lines 396–408) — list of fields to reset; `pre_plan_user_intent` must be added here
- **emit_state cumulative snapshot rule:** every `copilotkit_emit_state` call must include all render keys in state (especially `render_summary_card`) — established in `docs/plans/2026-05-21-001-fix-copilotkit-agui-frontend-integration-plan.md`
- **Graph wiring pattern:** `backend/src/agent/graph.py` (lines 35–61) — add_node without retry_policy for HITL nodes; import from `src.agent.nodes.plan`

### Institutional Learnings

- **GraphInterrupt must always be re-raised first** — `except GraphInterrupt: raise` must precede `except Exception` or the graph silently swallows the pause (`memory/feedback_copilotkit_interrupt_api.md`)
- **`copilotkit_interrupt` must use `action=` and `args=` kwargs** — never `message=` or JSON string; returns 2-tuple `(answer, _msgs)` (`memory/feedback_copilotkit_interrupt_api.md`)
- **HITL interrupt must live in a dedicated node function** — calling it inside a helper causes checkpoint boundary bug: graph re-enters from node start on resume, discarding all prior work (`docs/plans/2026-05-14-003-fix-langgraph-node-bugs-plan.md` Bug 3)
- **All Command-routed node return paths must be `Command`** — plain `dict` raises `InvalidUpdateError` when no static edge is registered (`docs/plans/2026-05-14-003-fix-langgraph-node-bugs-plan.md`)
- **`start_over_node` must reset all new state fields** — prior incident: missing `s3_keys` and clarification fields caused stale-data injection after session reset

## Key Technical Decisions

- **State field type `Optional[dict[str, Any]]`** — stores the parsed answers dict `{ rate_types, table_scope, include_modifiers, notes }` directly (same type as `pending_clarification_answers` but dict-of-any rather than dict-of-str to allow future structured extensions without a field rename)
- **Persist across correction cycles (not cleared after first use)** — unlike `pending_clarification_answers` (one-shot), user intent applies to all re-plans; clearing after first consumption would silently degrade subsequent correction cycles back to the original guessing behaviour
- **System prompt slot injection (not HumanMessage)** — intent is session-global and applies on every re-entry to `plan_generation_node`; system prompt slot renders fresh on every cycle without extra state-field handling. `pending_clarification_answers` uses HumanMessage because it is per-cycle context.
- **Reuse `PARSING` phase** — no new `Phase` enum entry; no `make generate-phases` run; semantically reasonable since the form appears immediately after ingest's `PARSING` phase ends
- **Fallback emits a visible chat message** — silent fallback would reinstate the correction-loop experience with no user awareness; `copilotkit_emit_message` on the error path surfaces the degraded state explicitly
- **Defensive response parsing** — `parsed.get("answers", parsed)` handles both `{ answers: {...} }` wrapper and bare dict, matching `plan_clarification_hitl_node` lines 361–364

## Open Questions

### Resolved During Planning

- **Should intent be cleared after first plan_generation_node?** No — persist for the full session so all correction cycles benefit (see Requirements R5)
- **Which Phase value does the node emit?** Reuse `PARSING` — no new enum entry needed
- **Does _run_plan_generation need a new kwarg?** No — read `pre_plan_user_intent` directly from `state` (already a parameter); build the context string inside the function, pass to `.format()`
- **Two dict vs flat dict for state field type?** Use `Optional[dict[str, Any]]` storing the flat answers dict — mirrors `pending_clarification_answers` naming pattern but structured type for forward compatibility

### Deferred to Implementation

- **`rate_types` answer formatting when "Other" is selected:** The form sends `"Term Life, Other: Group Credit Life"` — the exact string format is implementation detail for the frontend session; backend just injects it verbatim into the prompt
- **Prompt wording for `## User Extraction Intent`:** Exact LLM prompt copy is implementation detail within the plan's intent injection sketch below; tune after first end-to-end test

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

**New graph topology:**

```
START → chat_node
          └── ingest_node
                └── pre_plan_hitl_node        ← NEW
                      └── plan_generation_node
                            ├── plan_clarification_hitl_node → plan_generation_node
                            └── plan_confirmation_hitl_node
                                  ├── extraction_node → ...
                                  └── start_over_node → END
```

**`pre_plan_hitl_node` node skeleton (directional):**

```
async def pre_plan_hitl_node(state, config) -> Command[Literal["plan_generation_node"]]:
    try:
        emit_state: { phase: "plan_ready", render_summary_card: state.render_summary_card }
        answer, _msgs = copilotkit_interrupt(
            action="askExtractionPreferences",
            args={ "questions": [...4 question dicts...] }
        )
        parsed = json.loads(answer) if isinstance(answer, str) else answer
        answers = parsed.get("answers", parsed) if isinstance(parsed, dict) else {}
        return Command(goto="plan_generation_node", update={ "pre_plan_user_intent": answers })
    except GraphInterrupt:
        raise
    except Exception:
        log + emit_message("Preference form unavailable — proceeding without intent guidance...")
        return Command(goto="plan_generation_node", update={ "pre_plan_user_intent": {} })
```

**Intent injection in system prompt (directional):**

```
## User Extraction Intent
{user_intent_context}
```

Where `user_intent_context` is built in `_run_plan_generation()`:
- If `pre_plan_user_intent` is empty `{}` or `None` → `user_intent_context = ""` → section omitted (guard with `if user_intent_context:` in the prompt template or use conditional string building)
- If present → formatted multi-line string listing rate_types, table_scope, include_modifiers, notes

## Implementation Units

- [ ] **Unit 1: Add `pre_plan_user_intent` to `AgentState`**

**Goal:** Extend the state schema with the new intent field so it can be written by `pre_plan_hitl_node` and read by `plan_generation_node`.

**Requirements:** R2, R5, R6

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/state.py`

**Approach:**
- Add `pre_plan_user_intent: Optional[dict[str, Any]] = None` after `pending_clarification_answers` (the two fields are conceptually paired — written by a HITL node, consumed by `plan_generation_node`)
- The `Any` value type (vs `str`) allows the dict values to be strings or lists in future without a field rename

**Patterns to follow:**
- `pending_clarification_answers: Optional[dict[str, str]] = None` in `backend/src/agent/state.py`

**Test scenarios:**
- Test expectation: none — pure schema addition with a default; no logic to test at this layer. Covered implicitly by Units 2–4.

**Verification:**
- `AgentState` can be instantiated with and without `pre_plan_user_intent`; field defaults to `None`

---

- [ ] **Unit 2: Add `pre_plan_hitl_node` function in `plan.py`**

**Goal:** Implement the HITL node that pauses the graph after ingest, shows the 4-question intent form, parses the response, and routes to `plan_generation_node`.

**Requirements:** R1, R2, R4

**Dependencies:** Unit 1 (state field must exist)

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py` (or the closest existing integration test file)

**Approach:**
- Add `pre_plan_hitl_node` as a top-level async function in `plan.py` — do NOT place the interrupt call inside a helper (checkpoint boundary bug documented in learning)
- Signature: `async def pre_plan_hitl_node(state: AgentState, config: RunnableConfig) -> Command[Literal["plan_generation_node"]]:`
- Before the interrupt: `await copilotkit_emit_state(config, {"phase": "plan_ready", "render_summary_card": state.get("render_summary_card")})` — emit `plan_ready` (not `parsing`) so phase stays stable; must include `render_summary_card` to preserve ingest summary card
- Interrupt call: `copilotkit_interrupt(action="askExtractionPreferences", args={"questions": [...]})` — the questions list must be exactly these 4 dicts:
  ```python
  [
      {"id": "rate_types",        "type": "multiple_choice", "question": "What type of rates are in this document?",       "options": ["Term Life", "Whole Life", "Term Rider"], "allow_other": True},
      {"id": "table_scope",       "type": "yes_no",          "question": "Is this a group table (vs individual)?"},
      {"id": "include_modifiers", "type": "yes_no",          "question": "Should flat extras / modifiers be extracted?"},
      {"id": "notes",             "type": "text",            "question": "Anything else to guide extraction? (optional)"},
  ]
  ```
- Parse: defensive pattern from `plan_clarification_hitl_node` (lines 361–364): `json.loads` guard → `.get("answers", raw)` fallback
- Happy path: `Command(goto="plan_generation_node", update={"pre_plan_user_intent": answers})`
- Error path (before interrupt, `except Exception`): emit `copilotkit_emit_message` with degraded-mode notice, `Command(goto="plan_generation_node", update={"pre_plan_user_intent": {}})`
- `except GraphInterrupt: raise` must be the FIRST except clause

**Patterns to follow:**
- `plan_clarification_hitl_node` in `backend/src/agent/nodes/plan.py` (lines 336–384) — verbatim template for structure
- `plan_confirmation_hitl_node` (lines 250–333) — second reference for emit_state + interrupt + Command pattern

**Test scenarios:**
- Happy path: mock `copilotkit_interrupt` returning `('{"answers": {"rate_types": "Term Life", "table_scope": "yes", "include_modifiers": "no", "notes": ""}}', [])` → `Command.update["pre_plan_user_intent"]` equals the parsed answers dict
- Bare dict response: mock returns `('{"rate_types": "Term Life"}', [])` (no "answers" wrapper) → defensive parse produces `{"rate_types": "Term Life"}` in state
- Error before interrupt: mock raises `ValueError` before interrupt → `Command.goto == "plan_generation_node"` and `pre_plan_user_intent == {}`
- GraphInterrupt not swallowed: mock `copilotkit_interrupt` raising `GraphInterrupt` → `GraphInterrupt` propagates out of the node (not caught as `Exception`)
- Empty answers: mock returns `('{}', [])` → `pre_plan_user_intent == {}`

**Verification:**
- Node returns `Command` on all code paths (no plain `dict` return)
- `GraphInterrupt` is never swallowed by the `except Exception` block
- `render_summary_card` is included in the `emit_state` payload

---

- [ ] **Unit 3: Inject `pre_plan_user_intent` into the plan generation prompt**

**Goal:** Extend `SYSTEM_PROMPT` with a `{user_intent_context}` placeholder and populate it in `_run_plan_generation()` from state, so the LLM receives the actuary's intent on every plan generation cycle.

**Requirements:** R3, R5

**Dependencies:** Unit 1 (field must exist in state)

**Files:**
- Modify: `backend/src/agent/prompts/plan.py`
- Modify: `backend/src/agent/nodes/plan.py` (the `_run_plan_generation` function, lines ~539–550)

**Approach:**
- In `prompts/plan.py`: add `{user_intent_context}` as a new section in `SYSTEM_PROMPT`. Placement: after the `## Available Tools` section, before the instructions to read documents. Use conditional phrasing in the prompt such that when the section is empty, no instruction noise is added — simplest approach is to build `user_intent_context` as an empty string when intent is absent, so the section renders as an empty or omitted block
- In `_run_plan_generation()` (plan.py): read `state.get("pre_plan_user_intent") or {}` before the `.format()` call; build `user_intent_context` string from the dict (rate_types, table_scope, include_modifiers, notes fields); pass as the 6th kwarg `user_intent_context=user_intent_context` to `SYSTEM_PROMPT.format(...)`
- **Atomic constraint:** the placeholder in `prompts/plan.py` and the `.format()` kwarg in `plan.py` must be added together — adding one without the other causes `KeyError` at runtime

**Patterns to follow:**
- Existing `{user_context}` placeholder in `SYSTEM_PROMPT` and its population in `_run_plan_generation` — same shape. Note: `{user_context}` carries the authenticated user's identity; `{user_intent_context}` carries the actuary's extraction preferences — they are distinct slots serving different purposes.
- `pending_clarification_answers` HumanMessage injection (lines 574–586) — shows where in the function pre-loop context is injected; the system prompt slot approach is cleaner for persistent intent

**Test scenarios:**
- Intent present: call `_run_plan_generation` with `state["pre_plan_user_intent"] = {"rate_types": "Term Life", "table_scope": "yes", "include_modifiers": "no", "notes": ""}` → rendered system prompt contains "Rate types to focus on: Term Life"
- Intent absent: call with `state["pre_plan_user_intent"] = None` → `SYSTEM_PROMPT.format()` does not raise `KeyError`; rendered system prompt does not contain "User Extraction Intent" section (or section is empty/omitted)
- Intent empty dict: same as absent — no section rendered
- Correction cycle: intent persists in state across multiple calls to `_run_plan_generation` (verify field is not cleared between calls)
- Intent visible in rendered prompt: call `_run_plan_generation` with non-empty `pre_plan_user_intent` and assert the rendered system prompt string (what's actually passed to the LLM) contains "Rate types to focus on:" — this guards against the inverse-KeyError bug where `user_intent_context=...` is passed as a kwarg but the `{user_intent_context}` placeholder was never added to `SYSTEM_PROMPT` (Python silently ignores unused `.format()` kwargs)

**Verification:**
- `SYSTEM_PROMPT.format(agent_context=..., user_context=..., documents_context=..., skills_context=..., tool_names=..., user_intent_context=...)` executes without `KeyError` for both empty and populated intent
- Rendered prompt contains the `## User Extraction Intent` block when intent is non-empty

---

- [ ] **Unit 4: Rewire graph and reset in `start_over_node`**

**Goal:** Register `pre_plan_hitl_node` in the graph, insert it between `ingest_node` and `plan_generation_node`, and add `pre_plan_user_intent` to the `start_over_node` reset dict.

**Requirements:** R1, R6, R7

**Dependencies:** Units 1, 2 (node and field must exist)

**Files:**
- Modify: `backend/src/agent/graph.py`
- Modify: `backend/src/agent/nodes/plan.py` (the `start_over_node` return dict, lines ~396–408)

**Approach:**
- In `graph.py`, make exactly these three changes:
  1. Extend the import on line ~35: add `pre_plan_hitl_node` to the existing `from src.agent.nodes.plan import ...` line
  2. Add node registration (alongside existing HITL `add_node` calls, lines 48–57): `builder.add_node("pre_plan_hitl_node", pre_plan_hitl_node)` — no `retry_policy`
  3. **Delete** `builder.add_edge("ingest_node", "plan_generation_node")` (line 61) and replace with `builder.add_edge("ingest_node", "pre_plan_hitl_node")` — the `pre_plan_hitl_node → plan_generation_node` hop is covered by `Command(goto="plan_generation_node")` so no second static edge is needed
- Also update `backend/tests/test_agent_graph.py` (or the closest compile-test): the test asserting `"plan_generation_node"` is reachable from `"ingest_node"` must be updated to assert reachability through `"pre_plan_hitl_node"`
- In `start_over_node` return dict: add `"pre_plan_user_intent": None` alongside `"pending_clarification_questions": None` and `"pending_clarification_answers": None`

**Patterns to follow:**
- `plan_clarification_hitl_node` add_node call in `backend/src/agent/graph.py` (line 51) — same no-retry pattern
- `start_over_node` return dict in `backend/src/agent/nodes/plan.py` (lines 396–408) — add the new field alongside the existing None-resets

**Test scenarios:**
- Graph compiles without error after the wiring change (LangGraph compile-time validation)
- End-to-end path: a mock session that sets `s3_keys` routes `chat_node → ingest_node → pre_plan_hitl_node` (graph reaches the new node before plan generation)
- start_over_node resets: after `start_over_node` executes, `pre_plan_user_intent` is `None` in the returned state update
- Existing correction loop unaffected: mock that confirms `plan_clarification_hitl_node` and `plan_confirmation_hitl_node` still route correctly after the graph change

**Verification:**
- `graph = builder.compile()` succeeds (no missing node or missing edge errors)
- `pre_plan_hitl_node` appears in `graph.nodes`
- No static edge from `ingest_node` to `plan_generation_node` remains

## System-Wide Impact

- **Interaction graph:** Only `chat_node → ingest_node → plan_generation_node` path is affected; approval, extraction, and export nodes are untouched. `plan_clarification_hitl_node` and `plan_confirmation_hitl_node` routing is unchanged.
- **Error propagation:** Node errors before the interrupt fall through to `plan_generation_node` with `pre_plan_user_intent = {}`; planning proceeds normally. `GraphInterrupt` propagates as expected for LangGraph checkpoint.
- **State lifecycle risks:** `pre_plan_user_intent` persists across correction cycles intentionally. Only `start_over_node` clears it. No other node reads or writes this field.
- **API surface parity:** Frontend interrupt handler (`useExtractionPreferencesInterrupt`) is out of scope for this backend plan; the `action="askExtractionPreferences"` string is the contract between backend and frontend — must match exactly.
- **Integration coverage:** End-to-end test should confirm that after `pre_plan_hitl_node` resolves, the intent string appears in the system prompt when LLM calls are made by `plan_generation_node`.
- **Unchanged invariants:** `plan_clarification_hitl_node`, `plan_confirmation_hitl_node`, `approval_hitl_node`, and the correction loop cap (`_MAX_CORRECTIONS = 10`) are unchanged. `pending_clarification_questions/answers` lifecycle is unchanged.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `{user_intent_context}` placeholder added without updating `.format()` call causes `KeyError` | Units 3 explicitly marks this as atomic — both files must change together |
| `GraphInterrupt` accidentally caught by `except Exception` — graph never pauses | Unit 2 test scenario explicitly verifies `GraphInterrupt` propagates; `except GraphInterrupt: raise` is first clause |
| `render_summary_card` dropped from `emit_state` — frontend loses ingest summary | Unit 2 verification step checks `render_summary_card` in emit payload |
| Frontend component not yet deployed when backend ships — graph hangs at HITL indefinitely | Coordinate deployment: backend node should not be merged to shared environment until frontend `useExtractionPreferencesInterrupt` is ready; or deploy behind a feature branch |
| `start_over_node` missing the new field reset — stale intent bleeds into next session | Unit 4 test scenario verifies `pre_plan_user_intent: None` in start_over return |

## Documentation / Operational Notes

- **Frontend coordination:** The `action="askExtractionPreferences"` string is a hard contract. Frontend session must register `useInterrupt` with `enabled: (event) => event.value?.action === "askExtractionPreferences"` and `agentId: "rate_extraction_agent"` (see BUG-002 in BUGS.md — `agentId` omission is a silent failure)
- **Outcome measurement:** After rollout, query `skill_experiences` table for `correction_count` trend. Baseline: current average before this change. Target: measurable decrease within first 10 sessions.
- **Phase enum:** No `make generate-phases` run needed — reusing `PARSING` phase.

## Sources & References

- **Origin document:** [docs/brainstorms/pre-plan-hitl-requirements.md](docs/brainstorms/pre-plan-hitl-requirements.md)
- Pattern reference: `backend/src/agent/nodes/plan.py` — `plan_clarification_hitl_node` (lines 336–384)
- Pattern reference: `backend/src/agent/graph.py` — add_node / add_edge wiring (lines 48–61)
- Institutional learning: `memory/feedback_copilotkit_interrupt_api.md` — interrupt API rules
- Prior plan: `docs/plans/2026-05-14-003-fix-langgraph-node-bugs-plan.md` — HITL node canonical pattern and checkpoint boundary bug
- Prior plan: `docs/plans/2026-05-21-001-fix-copilotkit-agui-frontend-integration-plan.md` — emit_state cumulative snapshot rule
