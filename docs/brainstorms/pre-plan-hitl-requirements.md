# Pre-Planning HITL — Requirements
**Date:** 2026-05-22  
**Status:** Ready for planning  
**Scope:** Backend only (frontend handed off separately)

---

## Problem

`plan_generation_node` runs 4 LLM rounds (~1-2 min) using only raw MCP document output — no user intent. When the LLM guesses wrong, the actuary corrects via `plan_confirmation_hitl_node`, triggering another full 1-2 min cycle. This loop can repeat up to 10 times.

Actuaries know upfront what they want to extract. Capturing that intent before planning reduces correction cycles significantly.

---

## Goal

Pause between `ingest_node` and `plan_generation_node` to collect extraction preferences from the actuary. Feed those preferences into the LLM planning prompt so the first plan is more likely to be correct.

---

## User Story

> As an actuary, after uploading a file and seeing the ingest summary, I want to tell the agent what I'm looking for before it starts planning — so the plan it generates matches my intent without needing multiple correction rounds.

---

## Scope

### In scope
- New `pre_plan_hitl_node` in `backend/src/agent/nodes/plan.py`
- New `pre_plan_user_intent` field on `AgentState` in `backend/src/agent/state.py`
- Inject `pre_plan_user_intent` into the plan generation LLM prompt in `backend/src/agent/prompts/plan.py` and the `_run_plan_generation()` call in `backend/src/agent/nodes/plan.py`
- Graph rewire in `backend/src/agent/graph.py`: `ingest_node → pre_plan_hitl_node → plan_generation_node`

### Out of scope
- Frontend component (`useExtractionPreferencesInterrupt`, `ExtractionPreferencesForm`) — separate session

> **Naming note:** The frontend uses "ExtractionPreferences" and the backend uses `pre_plan_user_intent` — these refer to the same concept. The naming difference is intentional: backend field names are scoped to their graph position; frontend component names are user-facing.
- Changes to extraction, approval, or export nodes
- Storing intent history per user (future work)

---

## Form Questions (4 total)

The HITL node sends these questions to the frontend via `copilotkit_interrupt`.

> **Before implementing:** Review 5-10 historical sessions in `skill_experiences` and `skill_drafts` to confirm these are the dimensions where `plan_generation_node` most commonly makes mistakes. Iterate on the question set if the data suggests different failure modes.



| ID | Type | Question | Options |
|----|------|----------|---------|
| `rate_types` | `multiple_choice` | What type of rates are in this document? | Term Life, Whole Life, Term Rider, Other (free text) |
| `table_scope` | `yes_no` | Is this a group table (vs individual)? | Yes / No |
| `include_modifiers` | `yes_no` | Should flat extras / modifiers be extracted? | Yes / No |
| `notes` | `text` | Anything else to guide extraction? (optional) | Free text |

The frontend resolves with: `{ answers: { rate_types: "Term Life, Term Rider", table_scope: "yes/no", include_modifiers: "yes/no", notes: "..." } }`

- `rate_types` is a **comma-joined string** of selected options (e.g. `"Term Life, Term Rider"`). If "Other" is selected, the free-text value is appended (e.g. `"Term Life, Other: Group Credit Life"`). Single-selection produces a plain string with no comma.
- `table_scope` and `include_modifiers` are literal `"yes"` or `"no"` strings.

---

## Behaviour

### HITL is mandatory — no skip
Every upload triggers the form. Actuaries know their documents; the 30-second form saves 1-2 minute correction cycles.

Before calling `copilotkit_interrupt`, the node emits `phase='parsing'` via `copilotkit_emit_state` (reusing the existing `PARSING` enum value — no new Phase enum entry or `make generate-phases` run needed).

### Graceful failure fallback
If the node errors **before** calling `copilotkit_interrupt` (e.g. state serialisation error), catch with `except Exception`, log, emit a visible chat message via `copilotkit_emit_message` (e.g. `"Preference form unavailable — proceeding without intent guidance. Correction cycles may be needed."`), and proceed to `plan_generation_node` with `pre_plan_user_intent = {}`. Never block the pipeline.

> **Critical:** `copilotkit_interrupt` raises `GraphInterrupt` — a LangGraph signal that **must always be re-raised**. Never catch `GraphInterrupt` in the fallback block. Pattern from `plan_clarification_hitl_node`:
> ```python
> except GraphInterrupt:
>     raise
> except Exception as exc:
>     logger.exception("pre_plan_hitl_node failed")
>     return Command(goto="plan_generation_node", update={"pre_plan_user_intent": {}})
> ```

### Intent injection into planning
`pre_plan_user_intent` is injected as a new section in the LLM system prompt:

```
## User Extraction Intent
The actuary specified the following before planning began. Treat this as 
authoritative direction — do not contradict it.

- Rate types to focus on: {rate_types}
- Table scope: {table_scope}  (group vs individual)
- Include flat extras / modifiers: {include_modifiers}
- Additional notes: {notes}
```

If `pre_plan_user_intent` is empty `{}`, this section is omitted from the prompt.

### Frontend response parsing
The node parses the interrupt response defensively (same pattern as `plan_clarification_hitl_node` lines 361-364):
```python
parsed = json.loads(answer) if isinstance(answer, str) else answer
answers = parsed.get("answers", parsed) if isinstance(parsed, dict) else {}
```
This handles both `{ "answers": { ... } }` and a bare `{ rate_types: "...", ... }` dict, making the contract robust to frontend implementation variations.

### State lifecycle
- `pre_plan_user_intent` is written by `pre_plan_hitl_node`
- Read by `plan_generation_node` via `_run_plan_generation()` on **every** plan generation cycle (including correction re-runs)
- **Not cleared** after `plan_generation_node` — intent persists for the full session so all correction cycles benefit from it
- Cleared to `None` only in `start_over_node` (session reset)

---

## Graph Change

```
Before:  ingest_node → plan_generation_node
After:   ingest_node → pre_plan_hitl_node → plan_generation_node
```

Two changes in `graph.py`: (1) `builder.add_node("pre_plan_hitl_node", pre_plan_hitl_node)` alongside the existing `add_node` calls (lines 48-57); (2) replace `builder.add_edge("ingest_node", "plan_generation_node")` with two edges through `pre_plan_hitl_node`. Also extend the import from `src.agent.nodes.plan` to include `pre_plan_hitl_node`.

---

## Success Criteria

- After upload + ingest, the UI pauses and shows the 4-question form before any LLM planning starts
- User answers are stored in `AgentState.pre_plan_user_intent`
- The plan generation prompt includes a `## User Extraction Intent` section when intent is present
- If the node errors, planning still proceeds (no regression)
- After `plan_generation_node` completes, `pre_plan_user_intent` is set to `None` in the returned `Command` update
- The existing `plan_clarification_hitl_node` and correction loop are unaffected
- **Outcome (post-rollout):** Average `correction_count` per session decreases measurably within the first 10 sessions after rollout, observable via the `skill_experiences` table

---

## Files to Change

| File | Change |
|------|--------|
| `backend/src/agent/state.py` | Add `pre_plan_user_intent: Optional[dict[str, Any]] = None` |
| `backend/src/agent/nodes/plan.py` | Add `pre_plan_hitl_node()` function; inside `_run_plan_generation()`, read `pre_plan_user_intent` directly from `state` (no new kwarg — `state` is already a parameter); build `user_intent_context` string from it; pass as 6th kwarg to `SYSTEM_PROMPT.format()` |
| `backend/src/agent/prompts/plan.py` | Add `{user_intent_context}` placeholder to `SYSTEM_PROMPT` — must be added atomically with the `.format()` call change above or runtime `KeyError` results |
| `backend/src/agent/graph.py` | Rewire edge + register new node |
| `backend/src/agent/nodes/plan.py` (`start_over_node`) | Add `"pre_plan_user_intent": None` to the reset dict (alongside `pending_clarification_questions`, `pending_clarification_answers`) |

---

## Non-Goals

- Storing intent for future sessions / personalisation (use `get_user_preferences` pattern later)
- Changing the number or type of questions based on document type
- Skipping the form for returning users
