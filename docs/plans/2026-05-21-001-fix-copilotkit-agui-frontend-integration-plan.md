---
title: "fix: Repair CopilotKit + AG-UI frontend integration"
type: fix
status: active
date: 2026-05-21
---

# fix: Repair CopilotKit + AG-UI frontend integration

## Overview

The backend LangGraph pipeline runs correctly through all 9 nodes in its mock test harness (`backend/test_output/pipeline_analysis_20260519_101646.md`). **Important caveat:** that test used `MemorySaver` and mocked `copilotkit_interrupt` — the real `GraphInterrupt` raise-and-resume cycle was never exercised. Unit 3 of this plan must validate the live interrupt path via a real AG-UI stream before the HITL system is considered verified. The frontend and frontend↔backend protocol wiring contain six distinct issues that block the upload → ingest → plan → HITL → extract → export flow: missing S3 CORS, a redundant provider prop, an unverified interrupt event shape, a type interface mismatch, a tool docstring inconsistency, and a missing correction-count reset.

## Problem Frame

Users cannot complete any extraction session because:
1. The S3 bucket rejects browser PUT requests (CORS not configured) — upload is the entry point to everything.
2. The `useSingleEndpoint={true}` prop on `CopilotKitProvider` may silently prevent agent discovery in v2 1.56.x (same failure class as the `threadId` on provider bug, BUG-008).
3. Even after upload works, the HITL interrupt event shape from `ag-ui-langgraph==0.0.22` + `copilotkit==0.1.74` is unverified — if neither `parseInterruptValue` path matches, the plan-confirmation card never renders and the graph hangs.
4. Minor but visible: the plan-confirmation interrupt card is missing `doc_name`/`page_count` fields, the `renderExtractionPlan` tool docstring uses the wrong field name, and `correction_count` is not reset on re-upload.

## Requirements Trace

- R1. Browser file upload to S3 succeeds without CORS errors
- R2. CopilotKit v2 provider connects to the backend and discovers `rate_extraction_agent`
- R3. HITL plan-confirmation card renders in the chat panel with correct plan data
- R4. HITL clarifying-questions card renders and submits answers back to the backend
- R5. HITL approval card renders with flagged-row count and accepts user decision
- R6. `ExtractionPlanCard` renders correct column mappings using the canonical field name
- R7. Re-uploading into a session that previously hit the correction limit starts fresh
- R8. S3 CORS configuration is documented so it survives environment changes

## Scope Boundaries

- No changes to the LangGraph graph topology, node logic, or extraction algorithm
- No changes to the `CopilotChat` component layout or session page chrome
- No new backend endpoints
- Expired-download-URL auto-refresh (Gap I3) deferred — the `/refresh-download-url` endpoint exists; a UI trigger can be added in a follow-up
- Multi-file `SummaryCard` aggregation (Gap I4) deferred — separate data-integrity concern

### Deferred to Separate Tasks

- Multi-file SummaryCard aggregation (Gap I4): ingest node overwrites `render_summary_card` per-document; aggregate view is a separate data-shaping task
- Expired presigned URL UX (Gap I3): `/refresh-download-url` exists; wire a "Refresh link" button in a follow-up PR
- `_msgs` from `copilotkit_interrupt` not written to state (Gap M2): cosmetic message-history gap, not a flow blocker

## Context & Research

### Relevant Code and Patterns

- `frontend/src/app/session/[id]/layout.tsx` — CopilotKitProvider, currently has `useSingleEndpoint={true}`
- `frontend/src/app/api/copilotkit/route.ts` — `createCopilotRuntimeHandler` with `mode: "single-route"`
- `frontend/src/hooks/useAgentActions.tsx` — all four `useInterrupt` handlers, `parseInterruptValue`, `SummaryCardData` interface
- `frontend/src/hooks/useRateSession.tsx` — correct `SummaryCardData` with `doc_name`/`page_count`
- `backend/src/agent/tools/render_tools.py` — `renderExtractionPlan` docstring uses `column_mappings`
- `backend/src/agent/nodes/plan.py` — `TablePlanEntry` uses `column_assignments`
- `frontend/src/components/ExtractionPlanCard.tsx` — dual-read fallback `column_assignments ?? column_mappings`
- `backend/main.py` — `_bootstrap_agent` writes `s3_keys`, `phase: "ready"`, `documents: []`
- `BUGS.md` (BUG-002, BUG-005, BUG-006, BUG-008) — prior fixes for same class of issues
- `memory/feedback_copilotkit_interrupt_api.md` — interrupt tuple shape, `action=` kwarg, re-raise pattern
- `memory/project_s3_cors.md` — CORS applied 2026-04-29, not in IaC, `--no-verify-ssl` required on this machine

### Institutional Learnings

- **BUG-008 precedent**: `threadId` on `CopilotKitProvider` is silently dropped in v2 — same class as `useSingleEndpoint`. TypeScript does not error on unknown props passed to JSX components, so these bugs are invisible until runtime.
- **BUG-002 precedent**: Every v2 hook (`useInterrupt`, `useFrontendTool`, `useAgent`) must pass `agentId: "rate_extraction_agent"` or it defaults to `"default"` which doesn't exist.
- **Interrupt API (memory)**: `copilotkit_interrupt` returns a tuple; `GraphInterrupt` must be re-raised before any `except Exception`; frontend accesses data via `event.value.args`, not `event.value` directly.
- **`copilotkit_emit_state` is a full merge on the frontend** (confirmed via CopilotKit v2 state-manager source): the state manager does `{ ...prevState, ...snapshot }`, so partial emits are safe and sticky refs in `useRateSession` are belt-and-suspenders, not required correctness.

### External References

- CopilotKit v2 1.56.3 type definitions: `frontend/node_modules/@copilotkit/react-core/dist/copilotkit-DFaI4j2r.d.mts` — `CopilotKitProviderProps` (line 2134) shows `useSingleEndpoint?: boolean` **is a real prop**, unlike `threadId` which is absent
- `CopilotChatProps` (line 1031) — `threadId?: string` is present, confirming the BUG-008 fix was correct

## Key Technical Decisions

- **Verify `useSingleEndpoint` runtime behavior before deciding**: The installed type definitions confirm `useSingleEndpoint` IS a typed prop (not a silent no-op like `threadId` was in BUG-008). Before changing it, grep the installed `@copilotkit/react-core` JS source for `useSingleEndpoint` to confirm whether it affects client-side request URL construction independently of the server's `mode: "single-route"`. Two equally valid outcomes: (a) if it aliases server mode — remove it for clarity; (b) if it controls a distinct client-side code path — retain it and document why both must be set. R2 (agent discovery) is satisfied by either outcome.
- **Verify interrupt event shape by adding a diagnostic log before fixing**: The existing `console.log("[usePlanConfirmation] interrupt event raw:", event)` in `useAgentActions.tsx` will surface the exact shape once upload works end-to-end. If ag-ui-langgraph 0.0.22 delivers the direct `{action, args}` form (as memory suggests), the `__copilotkit_interrupt_value__` branch is dead code and should be cleaned up. The plan includes a verification step before removing the fallback.
- **Fix `renderExtractionPlan` docstring as the root cause** rather than expanding the dual-read fallback: the LLM is guided by the docstring; fixing the source prevents the mismatch entirely. The dual-read in `ExtractionPlanCard` becomes a genuine safety net.
- **Reset `correction_count` in `_bootstrap_agent`, with a phase guard**: add `correction_count: 0` to the `aupdate_state` dict AND add a phase guard in `/upload-complete` that refuses to call `_bootstrap_agent` if the current graph phase is an active mid-flow state (`parsing`, `plan_generating`, `plan_ready`, `extracting`, `review_ready`). This prevents a re-upload from silently destroying in-progress work. Phases `idle`, `ready`, `exported`, and `error` are safe for re-upload.
- **S3 CORS is documented but not automated**: a `scripts/setup-s3-cors.sh` wrapper is added so the command is self-documenting and can be called from `make setup` in a follow-up.

## Open Questions

### Resolved During Planning

- **Is `useSingleEndpoint` a real prop in v2?** Yes — confirmed in installed type definitions at line 2156. It is not a silent no-op (unlike `threadId` in BUG-008). Its runtime behavior must be verified in Unit 2 before deciding whether to remove or retain it. R2 (provider discovers the agent) is satisfied regardless of whether the prop is removed — both outcomes (remove or retain with documentation) are consistent with agent discovery working correctly.
- **Is `agent.state` a full snapshot or partial delta?** Full merged snapshot — the v2 state-manager spreads `{ ...prevState, ...snapshot }`. Sticky refs in `useRateSession` are safe but not required by the protocol.
- **Should `useRenderTool` replace `useRateSession` for card components?** No — `useAgent` / `useRateSession` is the correct v2 pattern for state-driven components. `useRenderTool` is for rendering tool-call events inside the chat stream. The current card architecture is correct.

### Deferred to Implementation

- **Exact `event.value` shape from ag-ui-langgraph 0.0.22**: Add a diagnostic log, run one real AG-UI stream (not the mock harness) to observe the actual shape, then decide whether to remove the `__copilotkit_interrupt_value__` branch. Do not remove it speculatively.
- **Whether `aupdate_state` + `AsyncPostgresSaver` guarantees visibility before the next read**: Assumed safe (awaited DB write is visible immediately). Validate by running upload → immediate chat trigger in dev and checking whether `chat_node` sees `s3_keys`. If it fails, add a short poll-for-keys retry in `chat_node`.
- **Whether `useSingleEndpoint` controls client-side request construction**: Resolve by grepping installed package source in Unit 2 before removing the prop. If it affects URL routing, retain and document.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

```
Upload flow (after fixes):
  Browser PUT → S3 [CORS ✓] → /upload-complete → _bootstrap_agent
    (s3_keys, phase:"ready", documents:[], correction_count:0)
  → User sends first message → CopilotKit agent/run
  → chat_node [s3_keys ✓, documents empty] → ingest_node → plan_generation_node
  → plan_confirmation_hitl_node → copilotkit_interrupt(action="confirmExtractionPlan")
  → AG-UI interrupt event → useInterrupt.enabled() → render() → card shown
  → User confirms → resolve({action:"confirmed"}) → extraction_node → ...

Provider wiring (after fixes):
  CopilotKitProvider [runtimeUrl="/api/copilotkit"]   ← no useSingleEndpoint
    └─ CopilotChat [agentId="rate_extraction_agent", threadId={session.id}]
         ├─ useInterrupt [agentId="rate_extraction_agent"]  × 4
         ├─ useFrontendTool [agentId="rate_extraction_agent"]  × 3
         └─ useAgent [agentId="rate_extraction_agent"]  (via useRateSession)

  createCopilotRuntimeHandler [mode:"single-route", basePath:"/api/copilotkit"]
    └─ LangGraphHttpAgent → http://localhost:8123/
```

## Implementation Units

- [ ] **Unit 1: Apply S3 CORS configuration and document it**

  **Goal:** Unblock browser file uploads by configuring CORS on the `gen-ai-dev-team` S3 bucket and adding a self-documenting script so the fix survives environment changes.

  **Requirements:** R1, R8

  **Dependencies:** None — prerequisite for all other units to be testable end-to-end.

  **Files:**
  - Create: `scripts/setup-s3-cors.sh`
  - Modify: `Makefile` — add `setup-cors` target
  - Modify: `LOCAL_DEV.md` — add "AWS S3 CORS" section under setup prerequisites

  **Approach:**
  - Script wraps the `aws s3api put-bucket-cors` command with the exact policy required: `AllowedOrigins: ["http://localhost:3000"]`, `AllowedMethods: ["PUT","GET"]`, `AllowedHeaders: ["*"]`, `MaxAgeSeconds: 3000`. Include `--no-verify-ssl` flag for corporate proxy environments.
  - Script also runs `aws s3api get-bucket-cors` to verify the policy was applied and prints a clear success/failure message.
  - `LOCAL_DEV.md` section explains: "Run `make setup-cors` once per bucket or after bucket recreation. Without this, browser uploads silently fail with 'Failed to fetch'."
  - Do not add this to `make setup` automatically — it requires AWS credentials that may not be present in CI.

  **Test scenarios:**
  - Happy path: script runs, `get-bucket-cors` response includes `AllowedOrigins: ["http://localhost:3000"]`
  - Error path: if `--no-verify-ssl` is omitted in a corporate proxy environment, verify the error message is actionable (points to the flag)

  **Verification:**
  - `aws s3api get-bucket-cors --bucket gen-ai-dev-team --no-verify-ssl` returns the expected policy
  - Browser can complete a presigned PUT without a CORS error in the Network tab
  - `NewSessionModal` upload step progresses past "Failed to fetch"

---

- [ ] **Unit 2: Remove redundant `useSingleEndpoint` from CopilotKitProvider**

  **Goal:** Eliminate the redundant `useSingleEndpoint={true}` prop from the session layout provider. The server-side `mode: "single-route"` in `route.ts` is the authoritative configuration; the provider prop is unnecessary.

  **Requirements:** R2

  **Dependencies:** None — safe to apply independently.

  **Files:**
  - Modify: `frontend/src/app/session/[id]/layout.tsx`

  **Approach:**
  - First, grep the installed `@copilotkit/react-core` JS source (`frontend/node_modules/@copilotkit/react-core/dist/`) for `useSingleEndpoint` to understand what it does at runtime. Look for whether it modifies the URL path used for the `/info` discovery request or the agent-run SSE endpoint.
  - **If it only aliases server-side mode** (no independent URL construction): remove the prop. The component becomes `<CopilotKitProvider runtimeUrl="/api/copilotkit">`.
  - **If it controls client-side URL path**: retain the prop and add a comment explaining that both client (`useSingleEndpoint={true}`) and server (`mode: "single-route"`) must match. Document the finding.
  - No other changes to this file regardless of outcome.

  **Patterns to follow:**
  - `BUGS.md` BUG-008: same file, same class of prop-removal fix.

  **Test scenarios:**
  - Happy path: session page loads, browser Network tab shows successful `/info` request to `/api/copilotkit` returning agent list including `rate_extraction_agent`
  - Edge case: verify TypeScript compilation still passes (`next build` or `tsc --noEmit`) after removal

  **Verification:**
  - No TypeScript errors
  - Browser `/info` response includes `rate_extraction_agent` in the agents list
  - `useAgent({ agentId: "rate_extraction_agent" })` resolves without "agent not found" console errors

---

- [ ] **Unit 3: Verify and harden HITL interrupt event shape**

  **Goal:** Confirm the exact shape of `event.value` delivered by `ag-ui-langgraph==0.0.22` to `useInterrupt`, then simplify `parseInterruptValue` to remove dead-code paths and document the confirmed shape.

  **Requirements:** R3, R4, R5

  **Dependencies:** Unit 1 (upload must work to trigger a real HITL interrupt), Unit 2 (provider must discover `rate_extraction_agent` — Unit 2 must be complete regardless of whether `useSingleEndpoint` was removed or retained).

  **Files:**
  - Modify: `frontend/src/hooks/useAgentActions.tsx`

  **Approach:**
  - The existing `console.log("[usePlanConfirmation] interrupt event raw:", event)` at line 99 surfaces the shape. Run one full end-to-end flow (upload → ingest → plan → HITL) and capture the log output.
  - **If `event.value` is `{action: "confirmExtractionPlan", args: {...}}`** (direct form — consistent with memory note "frontend reads event.value.args"):
    - Remove the `__copilotkit_interrupt_value__` wrapper branch from `parseInterruptValue`
    - Simplify to a direct type-guard check: if `obj` has an `action` key, return it as `{action, args}`
    - Add a JSDoc comment documenting the confirmed shape: `ag-ui-langgraph 0.0.22 + copilotkit 0.1.74 delivers {action, args} directly`
  - **If `event.value` is wrapped in `__copilotkit_interrupt_value__`**: keep both paths, add a comment explaining the wrapping, and document which version introduced it.
  - Either way, add a defensive `else` log that fires when neither branch matches, to make future shape regressions observable rather than silent.
  - Verify that `useClarifyingQuestionsInterrupt`, `useApprovalInterrupt`, and `useMidExtractionInterrupt` all pass through the same `parseInterruptValue` helper — no per-handler divergence.

  **Patterns to follow:**
  - `memory/feedback_copilotkit_interrupt_api.md`: confirmed shape is `event.value.args`, not `event.value`
  - Existing `parseInterruptValue` function in `useAgentActions.tsx`

  **Test scenarios:**
  - Happy path: upload a file, wait for plan generation, confirm the interrupt card renders in the chat panel with plan data (tables, confidence badge, document name)
  - Happy path: submit a correction text, verify the backend loops back to `plan_generation_node` (check backend logs for `correction_count` increment)
  - Happy path: click Confirm, verify `extraction_node` starts (phase transitions to `extracting` in the status bar)
  - Edge case: what happens when `event.value` is `null` or `undefined` — `parseInterruptValue` must return `null` without throwing, so `enabled()` returns `false` gracefully
  - Error path: if the interrupt card never renders after upload+plan (shape mismatch), the defensive `else` log fires — verify it is visible in the browser console

  **Verification:**
  - Plan confirmation card renders inside the chat panel with correct plan data
  - All four interrupt handlers (`confirmExtractionPlan`, `approveAndExport`, `clarifyQuestions`, `askMidExtractionQuestion`) have their `enabled()` returning `true` when triggered
  - No "agent not found" or "interrupt not handled" errors in the browser console

---

- [ ] **Unit 4: Fix `SummaryCardData` interface in interrupt render context**

  **Goal:** Add `doc_name` and `page_count` to the `SummaryCardData` interface used inside `usePlanConfirmation` in `useAgentActions.tsx` so the plan-confirmation interrupt card can display the document name.

  **Requirements:** R3

  **Dependencies:** Unit 3 (interrupt card must render at all before this matters).

  **Files:**
  - Modify: `frontend/src/hooks/useAgentActions.tsx`

  **Approach:**
  - The `SummaryCardData` interface at line 77 of `useAgentActions.tsx` currently has `source_files`, `table_count`, `rate_types`, `confidence_score`. Add `doc_name?: string` and `page_count?: number` (optional to avoid breaking type-checks if the plan's `summary_card` doesn't include them).
  - The `plan.summary_card` in `usePlanConfirmation` comes from `ExtractionPlanData.summary_card` (a `SummaryCard` Pydantic model on the backend, which has `source_files` / `table_count` / `rate_types` / `confidence_score` but NOT `doc_name`/`page_count`). So the plan interrupt card will not show `doc_name` — that's fine and expected. The point is alignment: the interface should not exclude fields that are present in the broader state `SummaryCardData` in `useRateSession.tsx`.
  - Consolidate: extract a single shared `SummaryCardData` interface (or type alias) that both `useAgentActions.tsx` and `useRateSession.tsx` can import from. Candidate location: `frontend/src/lib/agent-types.ts` (create if it doesn't exist) or inline in `useRateSession.tsx` and re-export.
  - If consolidation adds complexity, simply align the fields in-file — do not over-engineer a shared types module for two files.

  **Patterns to follow:**
  - `frontend/src/hooks/useRateSession.tsx` — existing correct `SummaryCardData` definition

  **Test scenarios:**
  - Happy path: `SummaryCardData` interface includes all fields present in both `useRateSession.tsx` and `useAgentActions.tsx`
  - Edge case: TypeScript strict mode — `doc_name` and `page_count` must be optional (`?`) since `ExtractionPlanData.summary_card` doesn't include them
  - Test expectation: none for runtime behavior — this is a type-alignment fix with no behavioral change in the interrupt render path (the plan's `summary_card` doesn't carry `doc_name`)

  **Verification:**
  - `tsc --noEmit` passes with no new errors
  - The `SummaryCardData` interface in `useAgentActions.tsx` is a superset of the fields in the backend's `SummaryCard` Pydantic model
  - Note: runtime rendering of the new fields can only be confirmed after Unit 3 establishes a working interrupt flow

---

- [ ] **Unit 5: Fix `renderExtractionPlan` tool docstring field name**

  **Goal:** Change `column_mappings` to `column_assignments` in the `renderExtractionPlan` tool docstring so the LLM outputs the canonical field name, eliminating the root cause of the dual-read fallback in `ExtractionPlanCard`.

  **Requirements:** R6

  **Dependencies:** None — backend-only, safe to apply at any time.

  **Files:**
  - Modify: `backend/src/agent/tools/render_tools.py`

  **Approach:**
  - In the `renderExtractionPlan` tool docstring (line 48), change the parameter description from `column_mappings (object mapping source column to field name)` to `column_assignments (object mapping source column to field name)`. This is the field name used in `TablePlanEntry` in `plan.py` and read by `ExtractionPlanCard.tsx`.
  - No changes to the function signature or return value — this is purely a docstring correction.
  - The dual-read fallback `column_assignments ?? column_mappings` in `ExtractionPlanCard.tsx` can be retained as a safety net for any cached checkpoint state from before this fix.
  - The `useAgentActions.tsx` interrupt render (plan confirmation card, line ~162) reads `t.column_assignments` directly with no fallback. After this fix, the LLM will output `column_assignments` and both render paths will work.

  **Patterns to follow:**
  - `backend/src/agent/nodes/plan.py` — `TablePlanEntry` model with `column_assignments: dict[int, str]`

  **Test scenarios:**
  - Happy path: after plan generation, the LLM's `renderExtractionPlan` tool call includes `column_assignments` (not `column_mappings`) in the table objects — verify via backend logs
  - Happy path: `ExtractionPlanCard` renders column mappings correctly (no empty mapping tables)
  - Happy path: plan confirmation interrupt card (`usePlanConfirmation`) also renders column mappings (previously relied on `column_assignments` with no fallback)
  - Edge case: existing checkpoints that were saved with `column_mappings` still render via the `ExtractionPlanCard` dual-read fallback

  **Verification:**
  - Backend log shows `renderExtractionPlan` tool call args containing `column_assignments` key
  - `ExtractionPlanCard` and the plan-confirmation interrupt card both display column mappings
  - Note: this can only be confirmed by running a real plan-generation flow — requires Units 1 and 2 to be complete first

---

- [ ] **Unit 6: Reset `correction_count` in `_bootstrap_agent` on re-upload**

  **Goal:** Prevent a user who previously hit the correction limit (10 cycles) from having only 1 correction available on a fresh upload into the same session.

  **Requirements:** R7

  **Dependencies:** None — backend-only, safe to apply at any time.

  **Files:**
  - Modify: `backend/main.py` — `_bootstrap_agent` state dict, `upload_complete` phase guard

  **Approach:**
  - Add a phase guard at the start of `upload_complete`: read the current checkpoint state via `_graph.aget_state({"configurable": {"thread_id": body.thread_id}})`. If the current phase is one of `{"parsing", "plan_generating", "plan_ready", "extracting", "review_ready"}` (active mid-flow), return HTTP 409 with a clear message: "Session is mid-flow — complete or reset the current extraction before re-uploading." Phases `idle`, `ready`, `exported`, and `error` are safe for re-upload.
  - In `_bootstrap_agent`, add `correction_count: 0` to the `aupdate_state` dict alongside `s3_keys`, `phase: "ready"`, `documents: []`.
  - Add a code comment: "Reset correction_count so re-uploading into a session that previously hit the limit starts a full fresh cycle."
  - No changes to the graph, checkpointer, or any node. The existing comment explaining that `_bootstrap_agent` does not run the graph remains accurate.

  **Patterns to follow:**
  - `backend/src/agent/nodes/plan.py` — `start_over_node` returns `correction_count: 0`

  **Test scenarios:**
  - Happy path: upload to a session with `correction_count=0` — `_bootstrap_agent` writes `correction_count: 0`, no change in behavior
  - Edge case: upload to a session where a previous cycle exhausted corrections (`correction_count=10`) — after bootstrap, `correction_count=0` in checkpoint; plan confirmation node starts fresh with full 10-correction budget
  - Edge case: upload to a session mid-correction-cycle (`correction_count=5`) — bootstrap resets to 0; user gets a full budget for the new document

  **Verification:**
  - After calling `/upload-complete`, inspect the LangGraph checkpoint state (via `_graph.aget_state(config)` in a test or debug endpoint) and confirm `correction_count == 0`
  - A session that previously hit 10 corrections can complete a fresh upload and go through multiple plan corrections without hitting `start_over_node` prematurely

## System-Wide Impact

- **Interaction graph:** `_bootstrap_agent` → `aupdate_state` (PostgreSQL write) is upstream of every `agent/run` call. Adding `correction_count: 0` affects the plan confirmation HITL loop. No other nodes are affected.
- **Error propagation:** S3 CORS fix (Unit 1) prevents network-level errors from reaching the application layer. If CORS is not applied, all three upload paths (`NewSessionModal`, `handleAttachmentUpload` in chat panel, `FileUpload.tsx`) silently fail.
- **State lifecycle risks:** `correction_count: 0` in `_bootstrap_agent` is idempotent for new sessions (already 0). For re-uploaded sessions it discards accumulated correction history, which is the intended behavior.
- **API surface parity:** `renderExtractionPlan` docstring fix (Unit 5) affects LLM tool output — the LLM reads the docstring as its schema. Plan generation runs must be tested after this change to confirm the LLM adapts.
- **Integration coverage:** The HITL interrupt chain (Units 3–4) can only be validated end-to-end after Units 1–2 are in place. Unit tests for `parseInterruptValue` can be written against mocked event shapes before E2E is possible.
- **Unchanged invariants:** The LangGraph graph topology, all node implementations, the `CopilotChat` / `useRateSession` / `useAgent` wiring, and the `threadId` placement (already on `<CopilotChat>` per BUG-008 fix) are not touched by this plan.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| S3 CORS not applied in a new dev environment — silently blocks all uploads | `scripts/setup-s3-cors.sh` + `LOCAL_DEV.md` section makes the step discoverable |
| `useSingleEndpoint` controls client-side URL construction independently of server mode — removing it breaks agent discovery | Unit 2 requires grepping installed package source before removing; retain if it affects URL construction |
| E2E test harness used `MemorySaver` + mocked interrupts — real `GraphInterrupt` path was never exercised | Unit 3 mandates a real AG-UI stream (not mock) before HITL is considered verified |
| `parseInterruptValue` simplification removes the `__copilotkit_interrupt_value__` branch prematurely | Unit 3 requires observing the actual event shape before removing any branch — the diagnostic log is the gate |
| `renderExtractionPlan` docstring fix doesn't change LLM behavior on cached checkpoints | Dual-read fallback in `ExtractionPlanCard` handles old checkpoint data; new sessions get the correct field name |
| `correction_count: 0` in `_bootstrap_agent` could reset mid-cycle work silently | Phase guard in `/upload-complete` blocks re-upload during active phases; error message guides the user to complete or reset first |

## Documentation / Operational Notes

- `LOCAL_DEV.md` must gain an "AWS S3 CORS" section under prerequisites — this is the most common setup blocker for new developers.
- `BUGS.md` BUG-005 and BUG-006 should be marked **Fixed ✅** after Unit 1 and Unit 6 are verified.
- After Unit 3 confirms the interrupt event shape, add a one-line comment in `parseInterruptValue` documenting the confirmed shape and the package versions it applies to (`ag-ui-langgraph==0.0.22`, `copilotkit==0.1.74`). This prevents future maintainers from second-guessing the parse logic.

## Sources & References

- Related code: `frontend/src/app/session/[id]/layout.tsx`, `frontend/src/hooks/useAgentActions.tsx`, `backend/main.py`, `backend/src/agent/tools/render_tools.py`
- Prior bugs: `BUGS.md` BUG-002, BUG-005, BUG-006, BUG-008
- Institutional memory: `memory/feedback_copilotkit_interrupt_api.md`, `memory/project_s3_cors.md`, `memory/project_e2e_flow_status.md`
- Backend test output confirming pipeline works: `backend/test_output/pipeline_analysis_20260519_101646.md`
- CopilotKit v2 type definitions: `frontend/node_modules/@copilotkit/react-core/dist/copilotkit-DFaI4j2r.d.mts`
