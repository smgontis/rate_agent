---
date: 2026-05-21
topic: copilotkit-agui-frontend-fixes
---

# CopilotKit AG-UI Frontend Integration Fixes

## Problem Frame

The backend pipeline runs end-to-end correctly (confirmed by `backend/test_output/pipeline_analysis_20260519_101646.md` — all 9 nodes execute, HITL interrupts fire, export succeeds). The failures are entirely on the frontend side: the upload flow is blocked by S3 CORS, the CopilotKit provider has a conflicting `useSingleEndpoint` prop, the interrupt value shape has an unverified wrapping assumption, and two type-level mismatches cause HITL cards to display stale or incomplete data.

Users (insurance actuaries) cannot upload files, trigger the agent, see HITL confirmation cards correctly, or receive the exported CSV — making the full product unusable end-to-end from the browser.

## Pipeline Flow (for reference)

```
Browser Upload → S3 (presigned PUT)
  → /api/upload-complete (Next.js proxy → backend /upload-complete)
    → LangGraph state seeded with s3_keys
      → User sends chat message
        → chat_node → ingest_node → plan_generation_node
          → plan_confirmation_hitl_node  ← HITL card shown to user
            → extraction_node → approval_hitl_node  ← HITL card shown
              → export_node → CSV download URL returned
```

## Requirements

**Provider Configuration**

- R1. Remove `useSingleEndpoint={true}` from `<CopilotKitProvider>` in `frontend/src/app/session/[id]/layout.tsx`. The server-side `mode: "single-route"` in `frontend/src/app/api/copilotkit/route.ts` is the authoritative setting; the client-side prop is redundant and in CopilotKit 1.56.x causes the `/info` agent-discovery handshake to behave incorrectly.

**S3 Upload (BUG-005)**

- R2. Apply the CORS policy to the `gen-ai-dev-team` S3 bucket so browser presigned PUT uploads succeed. The policy must allow `AllowedOrigins: ["http://localhost:3000"]`, `AllowedMethods: ["PUT", "GET"]`, `AllowedHeaders: ["*"]`. This is an AWS console / CLI operation, not a code change.
- R3. Document the S3 CORS requirement in `LOCAL_DEV.md` under an "AWS Setup" section so future developers apply it on bucket creation.

**Backend Process Staleness (BUG-006)**

- R4. Add a startup smoke-test to `backend/main.py` (or a separate `tests/` file) that asserts the expected routes are registered at startup. This prevents stale-process 422 errors from going unnoticed on Windows where uvicorn `--reload` is unreliable.

**HITL Interrupt Value Shape**

- R5. Add a `console.log(event.value)` diagnostic in `parseInterruptValue` (in `frontend/src/hooks/useAgentActions.tsx`) to confirm whether `ag-ui-langgraph 0.0.22` delivers the interrupt value wrapped under `__copilotkit_interrupt_value__` or as a direct `{action, args}` object. Once confirmed, remove the dead code path and the diagnostic log. The current dual-path fallback is functional but should be resolved to a single known shape to avoid future silent breakage.

**Plan Confirmation HITL Card — Missing Field Types**

- R6. The `SummaryCardData` interface in `frontend/src/hooks/useAgentActions.tsx` (used inside `usePlanConfirmation`'s `render` callback) is missing `doc_name` and `page_count` fields that the backend emits in `render_summary_card`. Add these fields so the plan confirmation card can display the document name when available.

**Extraction Plan Field Name Inconsistency**

- R7. Resolve the `column_assignments` vs `column_mappings` naming discrepancy between `backend/src/agent/tools/render_tools.py` (docstring says `column_mappings`) and `backend/src/agent/nodes/plan.py` (`TablePlanEntry` uses `column_assignments`). The frontend `ExtractionPlanCard` (`frontend/src/components/ExtractionPlanCard.tsx`) already has a dual-read fallback, but the authoritative field name should be declared in one place and both the render tool docstring and any frontend fallback should be updated to match.

## Success Criteria

- A user can select a PDF or Excel file in the New Session modal, click "Upload & start", and have the file land in S3 without a "Failed to fetch" error.
- After upload, sending a chat message triggers the full agent pipeline and the phase timeline advances through Parse → Plan → Extract → Review → Export.
- The plan confirmation HITL card appears in the chat panel with correct table data, document name, and confidence score.
- The clarifying questions HITL card appears when the backend requests clarification and the user's answers resume plan generation.
- The approval HITL card appears with correct row counts after extraction.
- After approval, the export node runs and a CSV download link appears.
- `parseInterruptValue` operates on a single known interrupt shape with no dead code.
- The S3 CORS requirement is documented in `LOCAL_DEV.md` under an "AWS Setup" section with the exact policy and bucket name.
- Backend startup smoke-test asserts that expected routes are registered and runs without error on each `make backend` invocation.

## Scope Boundaries

- This fix set does not change the backend graph logic, node implementations, or agent prompts — the pipeline is working.
- Auth, dashboard, and admin routes are out of scope — they pass in the current test summary.
- Production CORS (non-localhost origins) is a separate concern — R2 targets `localhost:3000` only.
- No new UI features are added; only correctness fixes to existing wiring.

## Key Decisions

- **Keep `useSingleEndpoint` removal scoped to the layout**: The route.ts already uses `mode: "single-route"`. No change needed there.
- **S3 CORS is an infra fix, not code**: The CLI command is the fix. The code change is only the `LOCAL_DEV.md` documentation.
- **Interrupt shape verification before cleanup**: Do not remove the `__copilotkit_interrupt_value__` path until the live shape is confirmed via the diagnostic log in a running session.
- **`column_assignments` is authoritative**: The `TablePlanEntry` Pydantic model in `plan.py` defines the schema. The render tool docstring should be updated to match; the frontend fallback for `column_mappings` can then be removed.

## Dependencies / Assumptions

- AWS CLI is configured with credentials that have `s3:PutBucketCors` permission on `gen-ai-dev-team`.
- Backend is running fresh via `make backend` before any frontend testing (BUG-006 is a process-staleness issue, not a code bug).
- `ag-ui-langgraph==0.0.22` + `copilotkit==0.1.74` are pinned and not being upgraded as part of this fix.

## Outstanding Questions

### Resolve Before Planning

- None.

### Deferred to Planning

- [Affects R5][Needs research] What exact shape does `event.value` have in a live session using `ag-ui-langgraph 0.0.22`? Is it `{action, args}` directly, or `{__copilotkit_interrupt_value__: {action, args}}`? Confirm by running a session with the diagnostic log added.

## Next Steps

-> `/ce-plan` for structured implementation planning
