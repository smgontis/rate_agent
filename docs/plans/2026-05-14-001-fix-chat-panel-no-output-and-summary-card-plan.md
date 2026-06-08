---
title: "fix: Chat panel shows no LLM output and no summary card after upload"
type: fix
status: active
date: 2026-05-14
origin: agent-native architecture audit (session 2026-05-14)
---

# fix: Chat panel shows no LLM output and no summary card after upload

## Overview

The application has two actively broken user-facing flows:

1. **No summary card after upload** — After uploading a document, no summary card appears in the chat panel. The document reaches S3 and ingest runs, but the card is invisible.
2. **No LLM output rendered** — After ingest, the chat panel stays blank: the plan-generation progress messages, clarification prompts, HITL cards, and post-processing replies never appear.

Both bugs stem from the same root area: `SummaryCard` is a passive state watcher (`useAgent`) instead of a render-protocol participant (`useRenderTool`), and a separate set of 10 agent-native improvements from the architecture audit can be layered on top once the core pipeline is unblocked.

This plan fixes the two breaking bugs first, then implements the top-impact agent-native recommendations in priority order.

## Problem Frame

**Bug A — SummaryCard is invisible despite correct backend emit**

`ingest_node` correctly calls `copilotkit_emit_state(config, {"render_summary_card": card})` (line 61 of `backend/src/agent/nodes/ingest.py`). However, `SummaryCard.tsx` reads the data via `useAgent({ agentId: "rate_extraction_agent" })` and manually inspects `agent?.state?.render_summary_card`. It is **not** registered with `useRenderTool`, so it does not participate in CopilotKit v2's render protocol. CopilotKit renders tool-registered cards inside the chat message stream; plain `useAgent` state watchers render silently in a separate div and may not re-render when streaming state arrives.

Additionally there is no paired `copilotkit_emit_message` alongside the state emit, so the chat stream has no message event to trigger a visible chat-panel update.

**Bug B — No LLM output (plan generation messages, post-processing replies)**

The `plan_generation_node` calls `copilotkit_emit_message` on each LLM round (e.g. `"Analysing documents — round 1 of 4…"`). The `chat_node` also calls `copilotkit_emit_message` for post-processing replies. These messages should appear in `<CopilotChat>`. The symptoms point to a CopilotKit streaming/rendering misconfiguration rather than a missing backend emit — the backend emits are correct (confirmed by prior sessions and direct curl tests).

The most likely remaining cause: `SummaryCard` and `ExtractionPlanCard` are not using `useRenderTool`, meaning the render events those tools emit are not wired into the chat message stream, causing CopilotKit's render event pipeline to stall or behave unexpectedly.

**Secondary issues (from agent-native audit)**

The audit identified 10 further gaps. In priority order:
- Missing `copilotkit_emit_message` paired with `render_summary_card` emit
- `SummaryCard` and `ExtractionPlanCard` not using `useRenderTool`
- No initial welcome message in chat on session open
- MCP health check missing (silent failures during plan generation)
- Missing `DELETE` endpoints for `skill_drafts` and `user_preferences`
- Missing `approve_skill_draft` / `reject_skill_draft` agent tools
- `suggestionsConfig` missing from `<CopilotChat>`
- `create_skill_draft`/`patch_skill_draft` encode workflow logic (should be primitives)
- `render_*` tools bound to LLM but should be node-only emits
- Extraction dispatch still hardcoded (future work)

## Requirements Trace

- R1. After uploading a document, a summary card appears in the chat panel within the first streaming update
- R2. Plan-generation progress messages (`"Analysing documents — round N…"`) appear in the chat panel
- R3. HITL confirmation card (`ExtractionPlanCard`) renders inside the chat stream
- R4. Post-processing LLM replies appear in the chat panel after extraction completes
- R5. On session open with no history, the agent sends a welcome/capability message
- R6. MCP tool failures during plan generation produce a visible error, not silent empty plans
- R7. `suggestionsConfig` on `<CopilotChat>` gives users starter prompts
- R8. `DELETE /skill-drafts/{id}` and `DELETE /user-preferences/{user_id}` endpoints exist
- R9. `approve_skill_draft` and `reject_skill_draft` agent tools exist (close self-improvement loop)
- R10. `copilotkit_emit_message` is paired with every significant state emit so the chat panel has visible updates

## Scope Boundaries

- Does not change graph topology, LangGraph state model, or HITL interrupt contracts
- Does not change the upload flow, S3 logic, or Lambda MCP server
- Does not refactor extraction dispatch (hardcoded pdf/excel branching) — deferred per audit
- Does not add UI onboarding flow, help modal, or slash commands — deferred
- Does not add `skill_experiences` or `synthesis_log` delete endpoints — deferred

### Deferred to Separate Tasks

- Full extraction logic moved to LLM-driven prompt-native loop: high-effort refactor, separate plan
- Onboarding wizard, slash commands, help documentation: UX sprint, separate plan
- `skill_experiences` / `drift_alerts` / `synthesis_log` delete/update endpoints: ops tooling, separate task

## Context & Research

### Relevant Code and Patterns

- `frontend/src/components/SummaryCard.tsx:74` — uses `useAgent`, not `useRenderTool`; must be converted
- `frontend/src/components/ExtractionPlanCard.tsx` — same pattern as `SummaryCard`; needs `useRenderTool`
- `frontend/src/components/RateTable.tsx:241-267` — reference implementation of `useRenderTool`; `SummaryCard` and `ExtractionPlanCard` must match this pattern
- `frontend/src/app/session/[id]/page.tsx:216-219` — render components mounted outside chat stream as standalone divs
- `frontend/src/app/session/[id]/page.tsx:282-295` — `<CopilotChat>` with correct `agentId` and `threadId` (BUG-008 fix)
- `frontend/src/app/session/[id]/layout.tsx` — session-level `CopilotKitProvider`; `threadId` correctly absent (BUG-008 fix)
- `backend/src/agent/nodes/ingest.py:60-63` — `copilotkit_emit_state({"render_summary_card": card})` exists but no paired `emit_message`
- `backend/src/agent/nodes/plan.py:313-316` — `copilotkit_emit_message` already called per LLM round
- `backend/src/agent/nodes/plan.py:353-358` — `renderSummaryCard` tool dispatch: emits `{"render_summary_card": tool_args}` correctly
- `backend/src/agent/nodes/plan.py:361-367` — `renderExtractionPlan` tool dispatch: emits `{"render_extraction_plan": tool_args}` correctly
- `backend/src/agent/nodes/chat.py:67-81` — first-upload ack message emitted correctly before routing to ingest
- `backend/src/agent/nodes/chat.py:112-144` — post-processing LLM reply correctly calls `copilotkit_emit_message`
- `backend/src/agent/prompts/chat.py` — `PRE_UPLOAD_SYSTEM` prompt: existing pre-upload guidance
- `backend/main.py` — FastAPI routes including AG-UI `/` endpoint
- `frontend/src/app/api/copilotkit/route.ts` — AG-UI proxy, `LangGraphHttpAgent` pointing to backend

### Institutional Learnings

- BUG-002 (BUGS.md): All CopilotKit v2 hooks require `agentId: "rate_extraction_agent"` — confirmed fixed; must maintain when adding new hooks
- BUG-008 (BUGS.md): `threadId` belongs on `<CopilotChat>`, not `CopilotKitProvider` — already correct
- Prior plan 2026-05-13-001: Summary card emit from ingest_node is already implemented correctly; the gap is the frontend render protocol

### External References

- CopilotKit v2 `useRenderTool` API: tool must be registered with `agentId`, `name`, `parameters` (Zod schema), and `render` callback for results to appear in the chat stream

## Key Technical Decisions

- **Convert `SummaryCard` and `ExtractionPlanCard` to `useRenderTool`**: This is the highest-leverage fix. `RateTable` already uses `useRenderTool` correctly — `SummaryCard` and `ExtractionPlanCard` must follow the same pattern. The tool names used in `useRenderTool` must match the names the backend calls: `renderSummaryCard` and `renderExtractionPlan` (camelCase, as used in `plan.py:353,361`).

- **Pair `copilotkit_emit_message` with `render_summary_card` state emit in `ingest_node`**: The ingest-time card emits state but no message. Adding a brief chat message (e.g., `"Parsed {filename} — {N} pages, {M} tables found."`) gives the chat panel a visible event to attach the card to, making it appear in the stream.

- **Remove `SummaryCard` / `ExtractionPlanCard` from the standalone div position**: Once `useRenderTool` is used, these components render inside the `<CopilotChat>` message stream. The `return null` pattern (same as `RateTable`) means the components have no JSX of their own — they're purely hook registrations.

- **Welcome message in `chat_node` for idle sessions**: When `chat_node` receives a message on a fresh session (no `s3_keys`, no `documents`), it already responds via the pre-upload LLM path. The fix is to ensure `PRE_UPLOAD_SYSTEM` prompt includes capability discovery language and that the first response is substantive — no code change needed, only prompt update.

- **MCP health check via `list_tools` before plan generation**: Before calling the LLM in `plan_generation_node`, call `client.get_tools()` and assert non-empty. If the MCP server is unreachable, surface a clear error message rather than letting the LLM produce a fallback plan silently.

- **`approve_skill_draft` / `reject_skill_draft` tools**: Simple async functions wrapping the existing `POST /skill-drafts/{id}/approve` and `POST /skill-drafts/{id}/reject` internal endpoints. Add to `agent_tools.py`; bind in `plan_generation_node`'s tool list.

- **`DELETE` endpoints**: Add `DELETE /skill-drafts/{id}` and `DELETE /user-preferences/{user_id}` to `backend/main.py`. Simple single-row deletes.

- **`suggestionsConfig`**: Add to `<CopilotChat>` in `page.tsx`. Three to four starter suggestions are sufficient.

## Open Questions

### Resolved During Planning

- **Does `useRenderTool` render content inside the `<CopilotChat>` message stream?** Yes — `RateTable` uses this pattern and confirms cards appear inline in the chat.
- **Will removing `SummaryCard` from the standalone div break anything?** No — once using `useRenderTool`, the component renders via the hook callback, not JSX. The `return null` pattern used by `RateTable` is the right model.
- **Is the backend tool name `renderSummaryCard` (camelCase) the same as the `useRenderTool` `name` parameter?** Yes — `plan.py:353` dispatches on `tool_name == "renderSummaryCard"`, and `useRenderTool({ name: "renderSummaryCard" })` must match exactly.
- **Is `copilotkit_emit_message` already called in plan generation rounds?** Yes — `plan.py:313-316` emits `"Analysing documents — round N of 4…"` per round. The fix to `SummaryCard`/`ExtractionPlanCard` should unblock the render stream and make these visible.

### Deferred to Implementation

- Whether `copilotkit_emit_message` from `ingest_node` needs to be a specific message type or can be plain text — test during implementation.
- Exact Zod schema for `renderSummaryCard` and `renderExtractionPlan` in `useRenderTool` — derive from `SummaryCardData` type in `SummaryCard.tsx` and `ExtractionPlanCardData` type in `ExtractionPlanCard.tsx`.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

**Current (broken) render flow:**
```
Backend                              Frontend
ingest_node
  emit_state(render_summary_card) → agent.state.render_summary_card
                                     ↓
                                   SummaryCard reads via useAgent()
                                   [standalone div, outside chat stream]
                                   [user may not see it]
```

**Target (fixed) render flow:**
```
Backend                              Frontend
ingest_node
  emit_state(render_summary_card) → CopilotKit runtime
  emit_message("Parsed file…")    →   ↓ render event
                                   useRenderTool("renderSummaryCard")
                                     ↓ renders inside <CopilotChat> message stream
                                   [visible to user as a chat card]

plan_generation_node (LLM calls renderSummaryCard tool)
  emit_state(render_summary_card) → useRenderTool("renderSummaryCard")
                                   [updates same card in-stream]

plan_generation_node (LLM calls renderExtractionPlan tool)
  emit_state(render_extraction_plan) → useRenderTool("renderExtractionPlan")
                                       [HITL card appears in-stream]
```

## Implementation Units

- [x] **Unit 1: Convert `SummaryCard` to `useRenderTool`**

**Goal:** Wire `SummaryCard` into CopilotKit v2's render protocol so it appears inside the `<CopilotChat>` message stream when the backend emits `render_summary_card` state.

**Requirements:** R1, R3

**Dependencies:** None

**Files:**
- Modify: `frontend/src/components/SummaryCard.tsx`
- Modify: `frontend/src/app/session/[id]/page.tsx`

**Approach:**
- Replace the `useAgent` state-read pattern in `SummaryCard` with `useRenderTool`:
  - `agentId: "rate_extraction_agent"`
  - `name: "renderSummaryCard"` (must match tool name in `plan.py:353`)
  - `parameters`: Zod schema matching the five fields of `SummaryCardData` (`doc_name`, `page_count`, `table_count`, `rate_types`, `confidence_score`)
  - `render`: when `status === "executing" || status === "complete"`, render `<SummaryCardView data={parameters} />` — otherwise render a "Parsing document…" loading state
- Export component returns `null` (hook registration only, no JSX — same as `RateTable`)
- In `page.tsx`: `<SummaryCard />` registration call stays in place (needed to register the hook); no other change needed — the card now renders inside `<CopilotChat>` automatically

**Patterns to follow:**
- `frontend/src/components/RateTable.tsx:241-267` — exact `useRenderTool` pattern to mirror

**Test scenarios:**
- Happy path: backend emits `render_summary_card: { doc_name: "rates.pdf", page_count: 23, table_count: 4, rate_types: [], confidence_score: 0.0 }` → `SummaryCardView` renders inside the `<CopilotChat>` message stream with those values
- Loading state: while `status === "executing"`, a "Parsing document…" placeholder renders in the stream
- Edge case: backend emits render card twice (ingest-time emit + LLM-time emit) → second emit overwrites the first; final card shows LLM's richer data (real `rate_types`, real `confidence_score`)
- No emit: if backend never emits `render_summary_card`, nothing renders (no null-render crash)

**Verification:**
- Upload a document → summary card appears inside the chat message area (not in a separate div above it)
- TypeScript compiles without errors

---

- [x] **Unit 2: Convert `ExtractionPlanCard` to `useRenderTool`**

**Goal:** Wire `ExtractionPlanCard` into the render protocol so the HITL confirmation card appears inside the chat stream.

**Requirements:** R3

**Dependencies:** None (parallel with Unit 1)

**Files:**
- Modify: `frontend/src/components/ExtractionPlanCard.tsx`

**Approach:**
- Identical pattern to Unit 1: replace `useAgent` with `useRenderTool({ agentId: "rate_extraction_agent", name: "renderExtractionPlan", parameters: <zod schema for ExtractionPlanCardData>, render: ... })`
- `name: "renderExtractionPlan"` must match `plan.py:361` dispatch key
- Return `null` from component
- Check for `useInterrupt` call in `ExtractionPlanCard` — it must retain `agentId: "rate_extraction_agent"` per BUG-002 prevention rule

**Patterns to follow:**
- `frontend/src/components/RateTable.tsx:241-267`

**Test scenarios:**
- After plan generation completes, the HITL extraction plan card renders inside `<CopilotChat>` (not in a standalone div)
- Confirm/correct buttons in the card trigger the existing `useInterrupt` callback unchanged
- TypeScript compiles without errors

**Verification:**
- Upload → plan generation → `ExtractionPlanCard` renders in the chat message stream with Confirm/Correct actions visible

---

- [x] **Unit 3: Pair `copilotkit_emit_message` with ingest-time `render_summary_card` emit**

**Goal:** Add a chat message alongside the state emit in `ingest_node` so the CopilotKit stream has a visible event to anchor the rendered card.

**Requirements:** R1, R10

**Dependencies:** Unit 1 (summary card must be registered via `useRenderTool` to receive the event)

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`

**Approach:**
- Inside `ingest_node`, immediately after `copilotkit_emit_state(config, {"render_summary_card": card})` in the per-document loop, add:
  `await copilotkit_emit_message(config, f"Parsed {doc.get('filename', '?')} — {card['page_count']} pages, {card['table_count']} tables found.")`
- Wrap in the same `try/except` block as the existing emit so failure does not block ingest
- Import `copilotkit_emit_message` — it is already imported at the top of `ingest.py`

**Patterns to follow:**
- `backend/src/agent/nodes/chat.py:76` — `copilotkit_emit_message` with a string argument

**Test scenarios:**
- Happy path: after `ingest_node` parses one PDF, `copilotkit_emit_message` is called once with a string containing the filename
- Multi-file: two files uploaded → two messages emitted, one per file
- Error resilience: `copilotkit_emit_message` raises → warning logged, ingest still returns `phase: plan_ready` successfully

**Verification:**
- After upload, a plain text message `"Parsed rates.pdf — 23 pages, 4 tables found."` appears in the chat panel before plan generation begins

---

- [x] **Unit 4: Add `suggestionsConfig` and pre-upload welcome message**

**Goal:** Give users starter suggestions and a visible welcome/capability message when opening a session.

**Requirements:** R5, R7

**Dependencies:** Units 1–3 (stream must be visible first)

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx`
- Modify: `backend/src/agent/prompts/chat.py`

**Approach:**
- In `page.tsx`, add `suggestionsConfig` to `<CopilotChat>`:
  ```
  suggestionsConfig={{
    enabled: true,
    suggestions: [
      "What file formats do you support?",
      "How does the extraction work?",
      "What happens after I upload a file?",
      "Can I correct the extraction plan?",
    ]
  }}
  ```
- In `backend/src/agent/prompts/chat.py`, update `PRE_UPLOAD_SYSTEM` to instruct the LLM to open with a concise capability statement when no message history exists yet:
  - "You are an insurance rate extraction assistant. On the very first message in a session (no prior messages), introduce yourself briefly: what you can extract, what file formats work, and prompt the user to upload."
  - Keep the rest of the prompt unchanged

**Patterns to follow:**
- `frontend/src/app/session/[id]/page.tsx:282-295` — existing `CopilotChat` props for style reference

**Test scenarios:**
- New session → first user message → LLM response begins with capability statement mentioning PDF/Excel and LifePRO export
- `suggestionsConfig` renders 4 suggestion chips in the `<CopilotChat>` input area
- Subsequent messages (non-first) do not repeat the capability statement

**Verification:**
- Open a new session → suggestion chips visible → clicking one sends it as a user message → LLM responds

---

- [x] **Unit 5: Add MCP health check to `plan_generation_node`**

**Goal:** Fail fast with a visible error when the MCP server is unreachable, instead of the LLM silently producing a fallback plan with no rate data.

**Requirements:** R6

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`

**Approach:**
- In `_run_plan_generation`, after `mcp_tools = await client.get_tools()`, check:
  - If `filtered_mcp` is empty: emit an error message and return `_fallback_plan(documents)` with an explicit `error` key indicating MCP unavailability
  - Log which tools are missing at WARNING level
- Do not raise an exception — return a structured error response so the graph can handle it gracefully
- Wrap the `client.get_tools()` call in a `try/except` to catch connection errors and emit `"Document reading tools are unavailable — check the MCP server connection."` via `copilotkit_emit_message`

**Patterns to follow:**
- `backend/src/agent/nodes/plan.py:116-117` — early return with `{"phase": "error", ...}` pattern
- `backend/src/agent/nodes/chat.py:57-61` — `copilotkit_emit_message` then `Command(goto=END)` error path

**Test scenarios:**
- Happy path: `client.get_tools()` returns 9 tools → no health-check message emitted, plan proceeds
- MCP unreachable: `client.get_tools()` raises `ConnectionError` → `copilotkit_emit_message` called with error text → `_fallback_plan` returned with `error` key
- MCP returns 0 matching tools: `filtered_mcp` is empty → warning logged, error message emitted → fallback plan returned
- Regression: existing plan-generation tests with mock MCP tools still pass

**Verification:**
- Stop the MCP server → upload a document → chat panel shows `"Document reading tools are unavailable"` rather than a silent empty plan

---

- [x] **Unit 6: Add `approve_skill_draft` and `reject_skill_draft` agent tools**

**Goal:** Close the self-improvement loop by giving the agent tools to approve or reject its own skill drafts, removing the current human-only bottleneck.

**Requirements:** R9

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/tools/agent_tools.py`
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_tools.py`

**Approach:**
- In `agent_tools.py`, add two async functions decorated with `@tool`:
  - `approve_skill_draft(draft_id: str, reviewer_notes: str = "")`: calls the existing internal approve logic from `main.py`'s `/skill-drafts/{id}/approve` handler — or directly calls the DB operation (avoid HTTP self-call; import the DB helper directly)
  - `reject_skill_draft(draft_id: str, reviewer_notes: str = "")`: same pattern for reject
- Add both tools to the `agent_tools` list in `plan_generation_node`'s `_run_plan_generation`
- Follow the existing tool signature style: return a plain string result (`"approved"` / `"rejected"` / error message)

**Patterns to follow:**
- `backend/src/agent/tools/agent_tools.py` — existing `list_skill_drafts`, `resolve_drift_alert` for tool structure
- `backend/main.py` — existing approve/reject endpoint handlers for the DB call to mirror

**Test scenarios:**
- Happy path approve: `approve_skill_draft(draft_id="123")` → DB record updated to `status=approved` → returns `"approved"`
- Happy path reject: `reject_skill_draft(draft_id="456", reviewer_notes="Needs more examples")` → DB record updated to `status=rejected` → returns `"rejected"`
- Error: `draft_id` does not exist → returns error string, no exception raised
- Tool is present in `plan_generation_node`'s tool list → LLM can call it by name

**Verification:**
- `make test-backend` passes
- In a live session after skill improvement, agent can call `approve_skill_draft` via the plan-generation tool loop

---

- [x] **Unit 7: Add `DELETE /skill-drafts/{id}` and `DELETE /user-preferences/{user_id}` endpoints**

**Goal:** Complete CRUD for `skill_drafts` and `user_preferences` entities so rejected/stale records can be cleaned up.

**Requirements:** R8

**Dependencies:** None

**Files:**
- Modify: `backend/main.py`
- Test: `backend/tests/test_main.py`

**Approach:**
- `DELETE /skill-drafts/{draft_id}`: single `DELETE FROM skill_drafts WHERE id = $1` — return `{"deleted": true}` on success, 404 if not found
- `DELETE /user-preferences/{user_id}`: single `DELETE FROM user_preferences WHERE user_id = $1` — return `{"deleted": true}` on success, 404 if not found
- Both endpoints should require no request body; use path parameters only
- Follow the existing endpoint style in `main.py` (async functions, `Annotated[AsyncConnection, Depends(get_db)]`)

**Patterns to follow:**
- `backend/main.py` — existing `/skill-drafts/{draft_id}/approve` and `/skill-drafts/{draft_id}/reject` endpoints for path param style
- `backend/main.py` — existing `DELETE /session/{thread_id}` endpoint for delete-response shape

**Test scenarios:**
- Happy path: `DELETE /skill-drafts/123` → row deleted → `{"deleted": true}`
- 404: `DELETE /skill-drafts/nonexistent` → HTTP 404
- Happy path: `DELETE /user-preferences/user@example.com` → row deleted → `{"deleted": true}`
- 404: `DELETE /user-preferences/nobody` → HTTP 404

**Verification:**
- `make test-backend` passes
- `curl -X DELETE localhost:8123/skill-drafts/1` returns `{"deleted": true}` (or 404)

## System-Wide Impact

- **Interaction graph:** `SummaryCard` and `ExtractionPlanCard` switching from `useAgent` to `useRenderTool` affects how CopilotKit routes render events. `RateTable` already uses this pattern successfully — no new surfaces introduced.
- **Error propagation:** MCP health check (Unit 5) adds an early error path in `plan_generation_node`. Error surfaces via `copilotkit_emit_message` + `{"phase": "error"}` state — same pattern as other nodes.
- **State lifecycle risks:** Units 1–2 do not change the backend state schema. `render_summary_card` and `render_extraction_plan` state keys are unchanged.
- **API surface parity:** New `DELETE` endpoints (Unit 7) and new agent tools (Unit 6) are additive. No existing endpoints or tool names change.
- **Integration coverage:** The full end-to-end proof is: upload → summary card renders in chat → plan generation messages appear → HITL card renders in chat → approve → extraction → post-processing replies visible. Cannot be fully verified by unit tests; requires a live session.
- **Unchanged invariants:** `threadId` on `<CopilotChat>`, `agentId` on all hooks, `CopilotKitProvider` without `threadId` in layout — these BUG-008 and BUG-002 fixes must not regress. `useRenderTool` calls must all include `agentId: "rate_extraction_agent"`.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `useRenderTool` `name` must match backend tool dispatch key exactly | `renderSummaryCard` and `renderExtractionPlan` (camelCase) are used in `plan.py:353,361` — use identical names in `useRenderTool` |
| Ingest-time state emit arrives before `useRenderTool` is registered | `SummaryCard` is mounted unconditionally in `ChatPanel`; hook registration runs on mount before any stream arrives |
| `copilotkit_emit_message` in `ingest_node` may cause double-message with `chat_node`'s ack | `chat_node` ack fires before routing to `ingest_node`; `ingest_node` messages fire after. Both are expected in sequence. |
| `approve_skill_draft` / `reject_skill_draft` bypassing admin review intent | Document that agent-initiated approvals should only be used by trusted sessions; add a log warning when the tool is called |
| `DELETE /user-preferences/{user_id}` GDPR implication | These are session-preference records, not PII accounts — low risk; but add a log entry on delete for audit trail |

## Documentation / Operational Notes

- After this fix, the render card architecture follows a single pattern (`useRenderTool`) for all three card types: `SummaryCard`, `ExtractionPlanCard`, `RateTable`. Future card types should follow the same.
- `approve_skill_draft` and `reject_skill_draft` are intentionally not restricted by role — admin panel still requires human to manually approve via UI; the agent tool is for automated/in-session improvement flows.

## Sources & References

- **Origin:** Agent-native architecture audit, session 2026-05-14
- `frontend/src/components/RateTable.tsx:241-267` — `useRenderTool` reference implementation
- `frontend/src/components/SummaryCard.tsx:74-79` — current broken pattern
- `backend/src/agent/nodes/ingest.py:60-63` — ingest emit (correct backend, broken frontend)
- `backend/src/agent/nodes/plan.py:353-367` — render tool dispatch (correct)
- `backend/src/agent/nodes/chat.py` — emit_message patterns to follow
- `BUGS.md` — BUG-002, BUG-008: hooks must include `agentId`; `threadId` on `CopilotChat` not provider
- Prior plan `docs/plans/2026-05-13-001-fix-emit-ingest-summary-card-plan.md` — ingest emit already implemented
- Prior plan `docs/plans/2026-05-08-012-fix-llm-cannot-read-uploaded-documents-plan.md` — Lambda MCP architecture
