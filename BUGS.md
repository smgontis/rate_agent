# Bug Tracker — LAI-1393 Rate Extraction Agent

---

## BUG-001 — Admin pages all show "Load failed" banner

**Status:** Fixed ✅
**Severity:** Medium — pages degrade gracefully, no crash
**Affected routes:** `/admin/skill-experiences`, `/admin/skill-drafts`, `/admin/drift-alerts`, `/admin/synthesis-log`

### Symptom
Every admin page renders with a red "Load failed" / "Failed to load" banner. Data tables show empty states.

### Root Cause
The running `uvicorn` process was started before the self-evolving agent routes were added to `backend/main.py`. The live server only registered 5 routes at startup:
```
/ (AG-UI), /health, /upload-url, /upload-complete, /refresh-download-url
```
The admin routes (`/skill-experiences`, `/skill-drafts`, `/drift-alerts`, `/synthesis-log`) exist in `main.py` on disk but are not loaded in the running process.

Confirmed via `GET http://localhost:8123/openapi.json` which shows only the original 5 routes.

Uvicorn's `--reload` flag does not reliably hot-reload on Windows.

### Fix
Restart the backend server:
```bash
make backend
# or
cd backend && uvicorn main:app --host 0.0.0.0 --port 8123 --reload
```

### Prevention
- Add a startup smoke-test that asserts expected routes are registered
- Document the restart requirement in `LOCAL_DEV.md` when adding new routes on Windows

---

## BUG-002 — Session page crashes with CopilotKit v1/v2 context mismatch

**Status:** Fixed ✅
**Severity:** Critical — page completely unusable
**Affected route:** `/session/[id]`

### Symptom
Opening any session page showed a full-screen React runtime error:
> `"Remember to wrap your app in a <CopilotKit>…</CopilotKit>!"`

Second crash after partial fix:
> `useAgent: Agent 'default' not found after runtime sync (runtimeUrl=/api/copilotkit). Known agents: [rate_extraction_agent]`

### Root Cause
The session layout (`app/session/[id]/layout.tsx`) wraps children with `<CopilotKitProvider>` from `@copilotkit/react-core/v2`, but several components still imported v1 hooks that require the legacy `<CopilotKit>` context:

| File | v1 Hook Used | v2 Replacement |
|------|-------------|----------------|
| `src/hooks/useRateSession.tsx` | `useCoAgent` from `@copilotkit/react-core` | `useAgent` from `@copilotkit/react-core/v2` |
| `src/components/FileUpload.tsx` | `useCoAgent` from `@copilotkit/react-core` | `useAgent` from `@copilotkit/react-core/v2` |
| `src/components/RateTable.tsx` | `useCopilotChat` from `@copilotkit/react-core` | `useAgent` + `agent.addMessage()` |

Additionally, all `useInterrupt`, `useFrontendTool`, and `useRenderTool` calls were missing `agentId: "rate_extraction_agent"`, causing them to default to `"default"` which doesn't exist in the runtime.

### Files Changed
- `frontend/src/hooks/useRateSession.tsx` — `useCoAgent` → `useAgent({ agentId: "rate_extraction_agent" })`
- `frontend/src/components/FileUpload.tsx` — `useCoAgent` → `useAgent({ agentId: "rate_extraction_agent" })`
- `frontend/src/components/RateTable.tsx` — removed `useCopilotChat`/`TextMessage`/`MessageRole` imports; use `useAgent` + `agent.addMessage()`
- `frontend/src/hooks/useAgentActions.tsx` — added `agentId: "rate_extraction_agent"` to all 4 `useInterrupt` calls and all 3 `useFrontendTool` calls
- `frontend/src/components/SummaryCard.tsx` — added `agentId` to `useRenderTool`
- `frontend/src/components/ExtractionPlanCard.tsx` — added `agentId` to `useRenderTool`
- `frontend/src/components/SourcePreview.tsx` — added `agentId` to `useRenderTool`
- `frontend/src/components/RateTable.tsx` — added `agentId` to `useRenderTool`

### Verification
After fix: session page loads fully — sidebar, workflow timeline (Parse → Plan → Extract → Review → Export), and chat input all render correctly. TypeScript compiles with zero errors.

### Prevention
- All CopilotKit v2 hooks (`useInterrupt`, `useFrontendTool`, `useRenderTool`, `useAgent`) must include `agentId` when the runtime has a named agent
- Lint rule or ESLint plugin to flag `@copilotkit/react-core` (v1) imports in files that use v2 providers

---

## BUG-003 — Brand panel subtitle text wraps word-per-line

**Status:** Fixed ✅
**Severity:** Medium — cosmetic, affects first impression on auth pages
**Affected routes:** `/` (homepage/login), `/signup`

### Symptom
The subtitle paragraph on the left brand panel ("AI-powered extraction from any PDF or Excel rate card — reviewed by you, exported to LifePRO format automatically.") renders each word on its own line instead of flowing as a paragraph.

### Root Cause
The text container on the brand panel is too narrow — likely a missing `min-width`, an overly constrained `max-width`, or a flex/grid column that has collapsed. The words have nowhere to wrap horizontally so they stack vertically.

### Component
`frontend/src/components/AuthBrandPanel.tsx` — the subtitle `<p>` or its parent container.

### Fix
Ensure the brand panel column has a sufficient minimum width (e.g. `min-w-[280px]` or equivalent) and that the text container uses normal word wrapping (`whitespace-normal`, no `whitespace-nowrap` or collapsed flex basis).

---

## BUG-004 — Password / Confirm password labels overlap on Signup

**Status:** Fixed ✅
**Severity:** Low — cosmetic, labels still readable on interaction
**Affected route:** `/signup`

### Symptom
The "Password" and "Confirm password" field labels render overlapping each other, appearing as "PaGonfirm" in the viewport screenshot.

### Root Cause
Likely an absolute positioning or z-index conflict between the two adjacent label elements, or the form fields are stacked too close together without sufficient vertical spacing.

### Component
`frontend/src/app/(auth)/signup/page.tsx` — the Password and Confirm password form field group.

### Fix
Add sufficient `gap` or `mb-*` spacing between the password and confirm fields, and verify no `absolute` positioning is applied to the label elements.

---

## BUG-005 — "Failed to fetch" on file upload — S3 bucket missing CORS configuration

**Status:** Open — Plan: [docs/plans/2026-04-28-006-fix-upload-flow-and-chat-bugs-5-6-7-plan.md](docs/plans/2026-04-28-006-fix-upload-flow-and-chat-bugs-5-6-7-plan.md)
**Severity:** Critical — upload is completely blocked in the browser; no files can be submitted
**Affected route:** New session modal → Step 2 Upload → "Upload & start" button

### Symptom
Clicking "Upload & start" after selecting a PDF or Excel file shows a "Failed to fetch" error. The file never reaches S3.

### Root Cause
The S3 bucket `gen-ai-dev-team` has **no CORS configuration**. The browser issues a CORS preflight (OPTIONS) before the presigned PUT, and S3 returns HTTP 403 with no `Access-Control-Allow-Origin` header. The browser then aborts the PUT with a network error (`Failed to fetch`).

Confirmed via:
```
aws s3api get-bucket-cors --bucket gen-ai-dev-team
# → NoSuchCORSConfiguration
```

The presigned URL generation (`/api/upload-url`) and the S3 PUT itself both work correctly from non-browser clients (curl, Node.js) — the block is browser-only due to CORS.

### Fix
Add CORS policy to the S3 bucket:
```bash
aws s3api put-bucket-cors --bucket gen-ai-dev-team --no-verify-ssl --cors-configuration '{
  "CORSRules": [
    {
      "AllowedOrigins": ["http://localhost:3000", "https://<your-production-domain>"],
      "AllowedMethods": ["PUT", "GET"],
      "AllowedHeaders": ["*"],
      "MaxAgeSeconds": 3000
    }
  ]
}'
```

### Prevention
- Add S3 CORS config to the infrastructure-as-code / setup scripts so it is applied on bucket creation
- Document it in `LOCAL_DEV.md` under "AWS Setup"

---

## BUG-006 — "Upload & start" returns 422 — stale backend process with old `/upload-complete` signature

**Status:** Open — Plan: [docs/plans/2026-04-28-006-fix-upload-flow-and-chat-bugs-5-6-7-plan.md](docs/plans/2026-04-28-006-fix-upload-flow-and-chat-bugs-5-6-7-plan.md)
**Severity:** High — upload flow fails even after S3 PUT succeeds
**Affected route:** New session modal → Step 2 Upload → "Upload & start" button

### Symptom
After the file is uploaded to S3, the frontend calls `POST /api/upload-complete` and receives HTTP 422:
```json
{"detail":[{"type":"missing","loc":["query","s3_key"],...},{"type":"missing","loc":["query","thread_id"],...}]}
```

### Root Cause
The running backend process is stale. The live server has the **old** `/upload-complete` signature (query params `s3_key` singular), but the current `backend/main.py:141` defines a Pydantic body model (`s3_keys` plural, JSON body). The Next.js proxy at `frontend/src/app/api/upload-complete/route.ts` correctly sends a JSON body, but the old running server rejects it.

This is the same root cause as BUG-001 — uvicorn's `--reload` does not reliably hot-reload on Windows, so new endpoint signatures are not picked up without a manual restart.

### Fix
Restart the backend:
```bash
make backend
# or
cd backend && uvicorn main:app --host 0.0.0.0 --port 8123 --reload
```

### Prevention
Same as BUG-001 — startup smoke-test asserting expected routes and their schemas are registered.

---

## BUG-007 — Chat panel sends messages but agent gives no response (pre-upload sessions)

**Status:** Open — superseded by BUG-008 (broader root cause confirmed). Plan: [docs/plans/2026-04-28-006-fix-upload-flow-and-chat-bugs-5-6-7-plan.md](docs/plans/2026-04-28-006-fix-upload-flow-and-chat-bugs-5-6-7-plan.md)
**Severity:** High — core feature unusable without a successfully uploaded session
**Affected route:** `/session/[id]` → chat input

### Symptom
Typing in the chat panel works, the send button activates, and pressing it clears the input — but no agent response appears. The conversation panel stays empty.

### Root Cause
Sessions created after a failed upload are in `phase: "error"`. When CopilotKit sends a message to the backend, `ingest_node` immediately checks for `s3_key` in agent state. Finding none, it sets `phase: "error"` and returns without invoking the LLM:
```
"No s3_key provided to ingest_node."
```
This error is silent in the UI — CopilotKit receives a state snapshot with `phase: "error"` but does not surface it as a visible message.

The underlying AG-UI streaming endpoint works correctly — confirmed by direct POST to `http://localhost:8123/` with a valid payload.

### Fix
1. Fix BUG-005 and BUG-006 so uploads succeed and sessions reach `phase: "ready"` with `s3_key` in state.
2. (Optional UX improvement) Surface the `phase: "error"` state snapshot as a visible error message in the chat panel so users know why the agent is not responding.

### Prevention
- Add a guard in the chat UI that disables the input and shows an explanatory message when `phase === "error"` or no files have been uploaded yet

---

## BUG-008 — Chat messages disappear with no response — `threadId` silently dropped by CopilotKit v2

**Status:** Fixed ✅ — Plan: [docs/plans/2026-05-04-009-fix-threadid-chat-regression-plan.md](docs/plans/2026-05-04-009-fix-threadid-chat-regression-plan.md)
**Severity:** Critical — chat is completely non-functional in all session states (pre-upload and post-upload)
**Affected route:** `/session/[id]` → chat input

### Symptom
Typing a message and pressing Enter clears the input but no message appears in the conversation thread and no agent reply is ever shown. The panel either stays blank or appears to "refresh" back to an empty conversation state. This affects both sessions with and without uploaded files — the entire chat interaction is broken.

### Root Cause
`frontend/src/app/session/[id]/layout.tsx` passes `threadId={params?.id}` to `<CopilotKitProvider>`:

```tsx
// layout.tsx — WRONG
<CopilotKitProvider runtimeUrl="/api/copilotkit" threadId={params?.id}>
  {children}
</CopilotKitProvider>
```

In CopilotKit v2 (1.56.3), `CopilotKitProviderProps` does **not** accept a `threadId` prop — the prop is silently ignored. The `threadId` belongs on `<CopilotChat>` itself, which is where v2 accepts it via `CopilotChatProps`.

Because `CopilotChat` never receives the session UUID as its `threadId`, CopilotKit operates in an anonymous/default thread context. When a user sends a message:
1. The frontend sends the request but cannot correlate the SSE response to any tracked thread.
2. The backend processes the message correctly (confirmed via direct curl — full LLM streaming response returned).
3. The frontend discards the response because the conversation state is unresolvable.

Type inspection confirms: `CopilotKitProviderProps` (in `@copilotkit/react-core/dist/copilotkit-DFaI4j2r.d.mts`) has no `threadId` field. `CopilotChatProps` does have `threadId?: string`.

### Confirmation
Direct curl to `POST http://localhost:3000/api/copilotkit` with a correctly structured `agent/run` request returns a full SSE stream including LLM-generated content — the backend and proxy route work correctly. The failure is entirely on the frontend side.

### Fix
**Two-line change** across two files:

1. **`frontend/src/app/session/[id]/layout.tsx`** — remove the `threadId` prop from `CopilotKitProvider`:
   ```tsx
   // Before
   <CopilotKitProvider runtimeUrl="/api/copilotkit" threadId={params?.id}>
   // After
   <CopilotKitProvider runtimeUrl="/api/copilotkit">
   ```

2. **`frontend/src/app/session/[id]/page.tsx`** — add `threadId` to `<CopilotChat>` (inside `ChatPanel`, around line 202):
   ```tsx
   // Before
   <CopilotChat agentId="rate_extraction_agent" className="h-full" labels={...} />
   // After
   <CopilotChat agentId="rate_extraction_agent" threadId={session.id} className="h-full" labels={...} />
   ```

### Files Involved
- `frontend/src/app/session/[id]/layout.tsx` — remove `threadId` from provider
- `frontend/src/app/session/[id]/page.tsx` — add `threadId` to `CopilotChat`

### Prevention
- When upgrading CopilotKit, verify prop API changes with TypeScript — a `threadId` prop on `CopilotKitProvider` in v2 should cause a compile error (currently it doesn't because the prop is untyped/extra)
- Add an ESLint rule or a TypeScript strict check that errors on unknown props passed to provider components

---

## BUG-009 — Post-processing chat re-triggers full pipeline instead of responding conversationally

**Status:** Fixed ✅
**Severity:** High — chat is non-functional after the workflow completes
**Affected route:** `/session/[id]` → chat input, after upload → extract → export completes

### Symptom
After the full upload → ingest → plan → extract → export workflow completes, typing a message in the chat panel causes no visible reply. The phase timeline may flicker back to earlier states (parsing/plan_ready), and the conversation thread resets or stays empty.

### Root Cause
`backend/src/agent/nodes/chat.py` routed unconditionally to `ingest_node` whenever `s3_keys` was present in state:

```python
if s3_keys:
    return Command(goto="ingest_node")
```

`s3_keys` persists in the LangGraph checkpoint after ingest completes. Every subsequent chat message triggered the full ingest → plan → extract → export pipeline again, causing phase regressions that the frontend interpreted as a new workflow cycle.

### Fix
Made routing phase-aware — only route to `ingest_node` when `s3_keys` are present but `documents` is still empty (i.e., ingest hasn't run yet). When `documents` is already populated (post-processing), respond conversationally using the extracted `cir_document` as context.

```python
# Only ingest when files are present but not yet parsed
if s3_keys and not documents:
    return Command(goto="ingest_node")
```

Added `_POST_PROCESSING_SYSTEM` prompt with extracted data context (first 3000 chars of `cir_document` JSON) and full message history for contextual replies.

### Files Changed
- `backend/src/agent/nodes/chat.py` — phase-aware routing + post-processing LLM branch

---

## BUG-010 — PDF parse returns 404 on first attempt; silent retry adds latency

**Status:** Fixed ✅
**Severity:** Medium — pipeline succeeds after retry but every session pays a hidden ~20–30s penalty
**Affected route:** `/session/[id]` → after file upload → plan generation

### Symptom
The agent step log shows `parse_pdf` appearing **twice**. The agent logs: *"The PDF parse returned a 404 — let me retry with the full doc_id path as the s3_key"*. The second call succeeds. The user sees no error but the plan generation takes noticeably longer.

### Root Cause
The `ingest_node` constructs the initial S3 key without the `doc_id` prefix. The PDF-reader MCP (or Lambda MCP) returns 404 because it cannot find the object at that path. The agent recovers by retrying with the full `doc_id`-prefixed path, which succeeds.

### Impact
Every session pays ~20–30 seconds of unnecessary latency. The retry is silent so users don't know why it's slow.

### Fix
Ensure `ingest_node` constructs the correct `doc_id`-prefixed S3 key on the first attempt, matching what the MCP endpoint expects. Check `backend/src/agent/nodes/ingest.py` s3_key construction against the MCP's expected path format.

---

## BUG-011 — Plan confirmation card shows "0 tables detected, 0.0% confidence" despite parser finding 4 tables

**Status:** Fixed ✅
**Severity:** High — misleading UI contradicts parse results; forces spurious "Low confidence" warning on every session
**Affected route:** `/session/[id]` → plan confirmation HITL card

### Symptom
The parse result card correctly shows **4 tables found** (Tables 1–4 with column names). The plan confirmation card immediately below shows **"Low confidence — 0.0%, No tables detected"** and the agent says *"I detected Term Life across 0 tables"*.

### Root Cause
The plan generation node does not receive or correctly read the parsed table data from the ingest_node state. The CIR/table data is likely stored under a state key that `plan_generation_node` doesn't reference, or the data is serialised differently between nodes.

### Impact
Users see contradictory information. Every session shows a "Low confidence" warning even when parse succeeded perfectly, training users to ignore the warning and undermining trust in the system.

### Fix
Trace how table data flows from `ingest_node` → `plan_generation_node` in `backend/src/agent/graph.py` and `backend/src/agent/nodes/`. Ensure the plan node reads the same state key that ingest writes.

---

## BUG-012 — Approval card shows "0 rows ready for export" even when export produces a downloadable CSV

**Status:** Fixed ✅
**Severity:** Medium — export succeeds but approval is blind; users cannot verify what they are approving
**Affected route:** `/session/[id]` → "Approve and Export" HITL card

### Symptom
The approval card reads **"0 rows ready for export. No flags detected."** The user clicks "Approve and Export" and a valid CSV is produced and downloadable. The row count in the card is wrong.

### Root Cause
`approval_hitl_node` reads the row count from state before extraction results are committed, or the count is derived from the CIR document before the CSV serialisation step that actually produces rows.

### Impact
Users approve a card showing 0 rows — they cannot validate the extraction before committing. Could lead to blind exports of genuinely empty results going unnoticed.

### Fix
Ensure the row count displayed in the approval card is computed from the same CIR snapshot that `export_node` will use. Check `backend/src/agent/nodes/approval_hitl.py` and the state key it reads for row count vs what `export_node` reads.

---

## BUG-013 — HITL cards vanish after submission, leaving no record of user selections in chat

**Status:** Fixed ✅ (2026-06-02)
**Severity:** High — no audit trail; users cannot review what they answered; breaks session review and debugging
**Affected route:** `/session/[id]` → clarification card, plan confirmation card, approval card

### Symptom
After a user submits any HITL card (clarification form, plan confirmation, approval), the card disappears completely from the chat thread. No replacement message, no summary, nothing. Scrolling back through the full conversation shows: parse result → step log → export. All three HITL interactions are invisible.

Observed in E2E test (2026-05-28): clarification answers (Term Life / No / No), plan confirmation, and approval all vanished after submission.

### Root Cause
`useInterrupt` (CopilotKit v2) calls `setPendingEvent(null)` synchronously inside `resolve()`. This causes `useMemo(() => { if (!pendingEvent) return null; ... })` to return `null` immediately, which propagates to `setInterruptElement(null)` — wiping the chat slot before any `SubmittedChip` can render. The local `useState(submitted)` approach in each card cannot survive because the host element is destroyed by the framework in the same React commit.

### Fix
Added `usePersistentInterrupt` wrapper in `frontend/src/hooks/useAgentActions.tsx` that:
- Uses `renderInChat: false` to take manual control of the CopilotKit chat slot
- Injects an `onBeforeResolve(label)` callback into each card's render props
- Each card calls `onBeforeResolve(label)` just before calling `resolve()`, which captures the chip label in `frozenLabel` state
- After `liveElement` goes null (post-resolve), renders `<SubmittedChip label={frozenLabel}>` and publishes it to the slot via `copilotkit.setInterruptElement()`
- Subscribes to `onRunStartedEvent` to clear the frozen chip when the next pipeline run begins

All 5 interrupt hooks (`usePlanConfirmation`, `useApprovalInterrupt`, `useClarifyingQuestionsInterrupt`, `useExtractionPreferencesInterrupt`, `useMidExtractionInterrupt`) and their card components updated to use `onBeforeResolve` instead of `flushSync/setSubmitted`.

### Files Changed
- `frontend/src/hooks/useAgentActions.tsx` — added `usePersistentInterrupt`, updated all 5 interrupt hooks and card components

---

## BUG-019 — Rate table expands to full data height, pushing Approve button and chat panel off-screen

**Status:** Fixed ✅
**Severity:** Critical — user cannot approve, reject, or type in chat; the core review workflow is completely blocked
**Affected route:** `/session/[id]` → Review phase → rate table displayed

### Symptom
When extraction produces rows (e.g. 6480 rows), the rate table expands to the full height of all rows (~239,796px). The page becomes a single enormous scroll with:
- **"Approve and Export" button** at y ≈ 239,819px — 270× below the viewport fold, unreachable without extreme scrolling
- **Chat input** at y ≈ 239,921px — also completely off-screen
- **"Awaiting approval" badge** visible in the top-right but the actual approval action is inaccessible
- **No visible scroll affordance** — no scrollbar on the table itself, no sticky footer for the approve button

Observed on session `53aa7dc8-bee5-4177-af3b-c93bffc861cd` (6480 rows, 2024 Annuitization Mortality with Improvement.xlsx).

### Root Cause (confirmed via DOM inspection)
The table wrapper `<div class="overflow-x-auto">` has:
- `overflow-x: auto` ✅ (horizontal scroll works)
- `overflow-y: visible` (implicit — not constrained)
- `max-height: none` ❌ — no vertical size limit

The grandparent `<div class="rounded-lg border ... overflow-hidden">` also has `max-height: none`. Neither the table container nor any ancestor caps the vertical height, so the table renders at its natural 239k-pixel height and all content below it is pushed proportionally far off-screen.

### Fix
Add a `max-height` to the table scroll container so it fits within the available viewport space, with `overflow-y: auto` to allow vertical scrolling within that bounded region. The container should fill available height between the header row and the approve/chat footer, not expand beyond it.

```css
/* In the rate table wrapper component */
.overflow-x-auto {
  max-height: calc(100vh - 200px);  /* leave room for header + footer */
  overflow-y: auto;
}
```

Or in Tailwind: replace `overflow-x-auto` with `overflow-auto max-h-[calc(100vh-200px)]`.

The "Approve and Export" button and chat input should be in a **sticky footer** that stays visible regardless of table scroll position.

---

## BUG-020 — "Awaiting approval" badge is shown but Approve button is unreachable (no sticky footer)

**Status:** Fixed ✅
**Severity:** Critical — directly related to BUG-019; the badge correctly signals action needed but provides no way to take it
**Affected route:** `/session/[id]` → Review phase → top-right badge

### Symptom
The top-right corner shows an orange **"Awaiting approval"** badge. The user sees this and expects to be able to approve nearby. But the actual "Approve and Export" button is 239,819px below the top of the page — effectively unreachable. There is no sticky "Approve" button near the badge or pinned to the viewport.

### Fix
Add a sticky/fixed "Approve and Export" button in the header or as a floating action button near the "Awaiting approval" badge, so the user can approve without scrolling to the bottom of a 6480-row table.

---

## BUG-021 — Rate table has no row pagination or virtual scrolling — renders all 6480 rows at once

**Status:** Fixed ✅
**Severity:** High — 6480 rows rendered simultaneously causes severe performance degradation and the layout bug in BUG-019
**Affected route:** `/session/[id]` → Review phase → rate table

### Symptom
All 6480 rows are rendered into the DOM at once. The page becomes unresponsive and the table height reaches ~240,000px. Browser memory usage spikes.

### Root Cause
No pagination, virtual scrolling, or row-count limit is applied to the rate table component.

### Fix
Implement one of:
1. **Pagination** — show N rows per page (e.g. 100) with page controls
2. **Virtual scrolling** — render only visible rows using a windowing library (e.g. `react-window`, `@tanstack/virtual`)
3. **Row limit with "load more"** — show first 200 rows with a "Load more" button

---

## BUG-022 — Gender column shows "Male" for all rows despite user specifying "Female rates only"

**Status:** Fixed ✅
**Severity:** High — extraction ignored the gender filter; wrong data is presented for approval
**Affected route:** `/session/[id]` → Review phase → rate table Gender column

### Symptom
The rate table in session `53aa7dc8` shows **Gender: Male** for every row (ages 40–59+ visible). The user's initial message said "Female rates only" and the clarification form notes field said "Use Qx Table sheet, Female rates only". The extraction produced Male rows exclusively.

### Root Cause
Same as BUG-015 — the gender filter from the user's message and clarification notes is not passed to the extraction node. The agent extracts all genders and defaults to whichever appears first in the sheet (Male).

### Impact
User approves what they believe is a Female-only extract but it is actually Male data. This is a data correctness bug with downstream consequences in LifePRO.

### Fix
Pass the gender filter from clarification answers into `extraction_node`. The `RateAtom` schema has a `gender` field — the extraction prompt should be told to filter rows to the specified gender.

---

## BUG-014 — File attachment chip truncates filename mid-word in the chat input bar

**Status:** Fixed ✅ — verified 2026-05-29: chip shows full filename on one line correctly
**Severity:** Low — cosmetic, but looks broken and erodes trust
**Affected route:** `/session/[id]` → chat input → file attached chip

### Symptom
When a file with a long name is attached, the chip label breaks mid-word across two lines: e.g. `"2024 Annuitization Mortality wit` / `h Improvement.xlsx"`. The word "with" is split as `"wit"` on one line and `"h"` on the next.

### Root Cause
The chip container has a fixed max-width that is too narrow for long filenames. No word-break or ellipsis truncation is applied — the text wraps at the character level instead of using `text-overflow: ellipsis` or `white-space: nowrap`.

### Fix
In the file chip component, apply `text-overflow: ellipsis; overflow: hidden; white-space: nowrap; max-width: <appropriate value>` so long names are clipped cleanly with "…" rather than wrapping mid-word.

---

## BUG-015 — Agent ignores sheet name and gender context from user message

**Status:** Fixed ✅
**Severity:** High — user's explicit instructions ("use Qx Table sheet, Female rates only") are silently discarded; extraction runs on wrong/all data
**Affected route:** `/session/[id]` → file upload + message → plan generation

### Symptom
User sends: *"Please extract the rates from the Qx Table sheet, Female rates only"* alongside the Excel file. The agent's plan confirmation card shows **"No tables detected, 0.0% confidence"** with no mention of the Qx Table sheet or Female filter. The clarification HITL form also shows no pre-population based on the user's message (e.g. Gender field not pre-set to Female).

### Root Cause
The user's natural-language message context (sheet name, gender) is not passed to or read by `plan_generation_node` / `ingest_node`. The agent treats every session identically regardless of what the user wrote in their initial message.

### Impact
Users have to re-specify context they already provided. The extraction may run on all sheets and both genders, producing an incorrect or bloated output. The clarification HITL becomes redundant — the user already told the agent what they want.

### Fix
Pass the user's initial message text into `ingest_node` / `plan_generation_node` as context. Pre-populate the clarification form answers where user intent is unambiguous (e.g. "Female rates only" → pre-check Female gender; "Qx Table sheet" → pre-select that sheet). At minimum, the plan generation LLM prompt should include the user's original message.

---

## BUG-016 — Plan confirmation card says "Review the extraction plan below" but shows no plan

**Status:** Fixed ✅
**Severity:** Medium — misleading heading sets false expectations; user is asked to review something that doesn't exist
**Affected route:** `/session/[id]` → plan confirmation HITL card

### Symptom
The plan confirmation card header reads **"Review the extraction plan below and confirm to proceed."** The body immediately below says **"No tables detected. You can submit corrections below."** There is no extraction plan shown at all — just the low-confidence warning and two buttons.

### Root Cause
The heading text is static and written assuming a plan will always be present. When `plan_generation_node` produces 0 tables (see BUG-011), the plan section is empty but the heading still says "review the plan below".

### Fix
Make the heading conditional: show "Review the extraction plan below" only when a plan with ≥1 table is present. When no plan was generated, show "No extraction plan could be generated" with guidance to submit corrections instead.

---

## BUG-017 — Approval card shows "Agent is working…" and "Export ready" simultaneously in status bar

**Status:** Fixed ✅
**Severity:** Low — confusing status bar state during the brief export transition
**Affected route:** `/session/[id]` → status bar during export

### Symptom
At the moment export completes, the bottom status bar simultaneously shows `● Agent is working…` and `● Export ready — Download LifePRO CSV` as two separate status items next to each other. This contradictory state is visible briefly before the "working" indicator clears.

### Root Cause
The "Agent is working" status is not cleared atomically when the export result arrives. The export completion event appends the "Export ready" indicator before the prior working state is removed, resulting in both being visible for a brief window.

### Fix
Clear the "Agent is working" indicator as part of the same state update that sets "Export ready". Ensure only one status item is shown at a time in the status bar.

---

## BUG-018 — Session name is always generic "Session May DD" — no way to rename

**Status:** Fixed ✅
**Severity:** Medium — with many sessions in the sidebar all called "Session May 28", users cannot distinguish them
**Affected route:** `/dashboard` session list, `/session/[id]` header

### Symptom
Every new session is named "Session May 28" (today's date). The sidebar shows 6+ sessions all with identical names. There is no rename option visible in the session header or sidebar.

### Root Cause
Session naming uses a default `"Session " + date` template with no user-editable field.

### Fix
Either: (a) auto-generate a more descriptive name from the uploaded filename (e.g. "Navigator Rate Card — May 28"), or (b) show an inline-editable session name in the header that users can click to rename, or (c) prompt for a session name when creating a new session.

---

## BUG-025 — Review phase: rate table renders as a sibling above the chat panel, squashing it to ~170px

**Status:** Open
**Severity:** Critical — entire conversation history is inaccessible during Review phase; the rate table takes ~75% of screen height leaving only 170px for the chat
**Affected route:** `/session/[id]` → Review phase → rate table rendered

### Symptom
When the extraction completes and the rate table is displayed:
- Rate table occupies ~686px of the ~903px body area
- Chat panel is squashed to 170px at the bottom — not enough to show any messages
- The CopilotKit scrollable container is positioned at `top: -100` (100px above viewport), further reducing visible chat area
- No scroll handles or "view history" button visible
- Effectively: users can see only the rate table, not the conversation

Verified on sessions `12715747-35d2-4d50-a665-9c6e0706fff2` and `e4be5bed-b175-4c4f-a624-d99cafcdf2d9`.

### Root Cause (confirmed via DOM audit 2026-05-29)
The rate table is rendered as a **separate sibling `div`** in the same flex column as the chat panel, **not inside the chat message thread**. Layout:

```
main (flex-col, 945px height)
  ├── header (42px)
  └── body (flex-col, 903px)
        ├── "Awaiting approval" banner (47px)
        ├── Rate table div (686px) ← consumes 75% of available height
        └── Chat panel div (170px) ← squashed to ~17% — barely usable
```

The CopilotKit message container (`copilotKitMessages`) does retain all 7 message children (user message, steps accordion, parse card, AI text, approval card) but the container is only given 170px of height — not enough to show them.

### Impact
- Users cannot refer back to what extraction plan was confirmed
- Users cannot see the parse card to cross-check table structure
- Combined with BUG-013 (HITL cards vanish), the session is effectively a black box — only the table is visible
- Chat input is also hidden in the squashed 170px area

### Fix
The rate table `div` should not be a fixed-size sibling taking up 75% of the page. Options:
1. **Render the table inside the chat message thread** as a full-width card — the chat remains scrollable above it
2. **Split-panel layout** — left: chat history; right: rate table — each scrollable independently
3. **`flex: 1`** on the chat panel and `max-height: 40vh` on the rate table, so the chat always gets at least half the height

---

## BUG-023 — Typing without a file triggers a generic "Welcome!" response instead of prompting to upload

**Status:** Fixed ✅
**Severity:** Medium — confusing UX; agent replies with an onboarding message that contradicts the session being already open
**Affected route:** `/session/[id]` → chat input → send text with no file attached

### Symptom
On a fresh session, if the user types any message (e.g. "hi") without first attaching a file and sends it, the agent replies:
> *"Welcome! I'm your insurance rate card extraction assistant… To get started, click the '+' button to upload a PDF or Excel rate card."*

This is the correct instruction but feels broken — the user is already inside a session and already sees the "+" button. They expect the agent to acknowledge their message, not restart with an onboarding script.

### Root Cause
`chat_node` detects no `s3_keys` in state and returns a hardcoded welcome/onboarding string instead of a contextual response. It treats any no-file message as a first-time visitor regardless of conversational context.

### Impact
After sending the text message, the welcome reply appears in the chat. The user then attaches a file and sends again — but now the welcome message sits in the middle of the conversation thread creating visual clutter and wrong ordering (see BUG-024).

### Fix
When no file is attached, `chat_node` should respond conversationally to what the user said (using the LLM), while still surfacing the upload prompt. E.g.:
> *"Hi! To extract rates, please attach a PDF or Excel rate card using the '+' button."*
This is a short LLM reply, not a hardcoded string.

---

## BUG-024 — Chat message order is wrong after file upload follows a no-file message

**Status:** Fixed ✅
**Severity:** High — conversation thread renders in the wrong order; agent parse card appears above the Welcome reply, making the chat illogical and unreadable
**Affected route:** `/session/[id]` → send text (no file) → then send again with file attached

### Symptom
Exact reproduction steps:
1. Open new session
2. Type "hi" with no file → send → agent replies with Welcome message
3. Attach PDF → type "get me rates" → send

The resulting chat thread renders as:
```
[You]     Navigator 1 2 3 Rate Card 5.3.25.pdf  ← file chip at top (correct)
          hi                                     ← first user message
[Agent]   Parse card (4 tables found)            ← ⚠️ appears ABOVE welcome reply
[Agent]   Welcome! I'm here to help...           ← ⚠️ welcome reply appears AFTER parse card
[You]     get me rates                           ← second user message
[Agent]   Clarification HITL card
```

The parse card (which is a response to the second message "get me rates") renders **above** the Welcome reply (which is a response to the first message "hi"). The thread is out of chronological order.

### Root Cause
The parse summary card is rendered by a `useRenderTool` / frontend tool call that the agent emits during ingest. When this arrives on the frontend, it is inserted into the message list based on the agent's internal ordering, not the wall-clock order of the conversation thread. The earlier Welcome text reply (from the first turn) arrives and is appended **after** the tool-rendered card from the second turn.

### Impact
The conversation becomes unreadable. Users see the parse result before they see the agent acknowledge their first message. The Welcome message appearing after "4 tables found" makes no logical sense.

### Fix
Two parts:
1. **Short term:** Fix BUG-023 — if the agent doesn't reply with a hardcoded welcome string on the first empty-file message, the ordering problem doesn't occur.
2. **Long term:** Ensure `useRenderTool` cards are inserted at the correct chronological position in the message list (i.e., after the user message that triggered them), not appended based on agent stream arrival order.

---

## BUG-026 — Raw plan JSON streams into the chat panel mid-generation then disappears

**Status:** Open
**Severity:** High — confusing and alarming for users; the internal extraction plan JSON is briefly exposed in the chat UI then removed
**Affected route:** `/session/[id]` → Plan phase → plan generation in progress

### Symptom
While the plan generation node is running (between clarification submit and plan confirmation card appearing), raw JSON appears in the chat panel. Observed content includes:

```json
{
  "end": 164,
  "field": "age",
  "age_start": 40,
  "constants": { "gender": "Female" },
  "cell_field": "rate",
  "confidence": 0.88,
  "needs_clarification": false
}
```

This JSON is visible in the chat for several seconds then disappears and is replaced by the plan confirmation card.

Additionally, intermediate AI reasoning text also appears and disappears during the same phase, e.g.:
> *"I have all the data needed. From the Qx Table rows I can confirm: Row 4 (0-based) = header row… Female group: col_start=84, col_end=164, age_start=40"*

This reasoning is also visible briefly then replaced.

Verified via sequential screenshots taken 8 seconds apart on session `e4be5bed-b175-4c4f-a624-d99cafcdf2d9` (2026-05-29).

### Root Cause
The LangGraph plan generation node streams its output as a single AI message that mutates in-place. The CopilotKit message thread has **1 child** (`copilotKitMessages.children.length === 1`) for the entire AI response — meaning all streaming content (reasoning text, tool call JSON, plan card) is appended to the same mutable message node and earlier content is replaced when new content arrives.

The plan JSON is output by the LLM as part of its reasoning stream before the structured `plan_ready` tool call fires. CopilotKit renders this raw text to the user, then overwrites it when the tool call result replaces the message.

### Impact
- Users see internal implementation details (JSON schema, column indices, confidence values)
- Confusing and potentially alarming — looks like an error or broken state
- Intermediate reasoning text also surfaces, which may contain incorrect or mid-thought content
- The "1 step → 6 steps" counter jump is related — the entire agent turn is one mutating message

### Fix
Two options:
1. **Backend:** Have the plan generation node suppress intermediate text output and only emit the structured `plan_ready` event when complete (use `langgraph` streaming with explicit tool-only output)
2. **Frontend:** Filter/hide messages where `role === "assistant"` and `content` contains raw JSON (heuristic: starts with `{` or contains `"confidence":`) until the plan confirmation card renders

---

## Testing Summary (as of 2026-05-28)

| Page | Status | Notes |
|------|--------|-------|
| `/` Login | ✅ Pass | BUG-003 fixed — subtitle flows correctly |
| `/signup` | ✅ Pass | BUG-003 + BUG-004 fixed — subtitle and labels render correctly |
| `/dashboard` | ✅ Pass | Sessions list, stats cards, New session button all render |
| New session → create | ✅ Pass | Clicking "+ New session" navigates to `/session/[id]` correctly |
| New session modal — Step 1 Configure | ✅ Pass | Session name + agent type validation work |
| New session modal — Step 2 Upload | ❌ Fail | BUG-005: "Failed to fetch" — S3 CORS not configured |
| New session modal — upload-complete | ❌ Fail | BUG-006: 422 from stale backend process |
| `/session/[id]` page render | ✅ Pass | Fixed — full UI renders after BUG-002 fix |
| `/session/[id]` chat input (pre-upload) | ✅ Pass | BUG-008 fixed: `threadId` now passed to `<CopilotChat>` correctly |
| `/session/[id]` chat input (post-processing) | ✅ Pass | BUG-009 fixed: `chat_node` now responds conversationally after ingest |
| File attach + send (PDF via chat) | ✅ Pass | File chip appears; send activates with text; message delivered |
| Clarification HITL card | ✅ Pass | Card fires, accepts input, shows SubmittedChip after submit (BUG-013 fixed) |
| Plan confirmation HITL card | ⚠️ Partial | Fires and accepts confirm — BUG-011: shows 0 tables/0% despite parse finding 4 |
| Extraction node | ✅ Pass | Runs and completes; BUG-010: double parse_pdf call adds ~20–30s latency |
| Approval HITL card | ⚠️ Partial | Fires and accepts confirm — BUG-012: shows "0 rows" despite valid CSV produced |
| Export / Download LifePRO CSV | ✅ Pass | "Export ready — Download LifePRO CSV" shown; file downloadable |
| Phase progress bar (Parse→Plan→Extract→Review→Export) | ✅ Pass | All 5 phases light up green in correct order |
| **Excel E2E (2026-05-28, Annuitization Mortality.xlsx)** | | |
| File chip in chat bar (long filename) | ⚠️ Bug | BUG-014: filename wraps mid-word ("wit / h Improvement") instead of ellipsis |
| Agent reads user message context | ❌ Fail | BUG-015: "Qx Table sheet, Female rates only" in message silently ignored by plan generation |
| Plan card heading vs content | ⚠️ Bug | BUG-016: says "review plan below" but shows "No tables detected" — heading is wrong |
| Clarification HITL card (Other + notes) | ✅ Pass | Card accepts Other + specify + notes; shows SubmittedChip after submit (BUG-013 fixed) |
| Plan confirmation HITL card (Excel) | ⚠️ Partial | BUG-011 reproduced: 0.0%, 0 tables despite 9 sheets parsed; card now persists after confirm |
| Approval card (Excel) | ⚠️ Partial | BUG-012 reproduced: "0 rows" shown; card now persists after approve |
| Status bar during export | ⚠️ Bug | BUG-017: "Agent is working…" and "Export ready" shown simultaneously briefly |
| Session naming | ⚠️ Bug | BUG-018: all sessions named "Session May 28" — indistinguishable in sidebar |
| **Review phase — rate table layout (session 53aa7dc8, 6480 rows)** | | |
| Rate table height constraint | ❌ Fail | BUG-019: table renders at 239,796px — no max-height; pushes everything off-screen |
| Approve button reachability | ❌ Fail | BUG-019/020: Approve button at y=239,819px — 270× below viewport; unreachable without extreme scroll |
| Chat input reachability | ❌ Fail | BUG-019: chat input at y=239,921px — completely off-screen when table has rows |
| Sticky Approve action | ❌ Fail | BUG-020: "Awaiting approval" badge visible but no sticky Approve button near it |
| Table row rendering | ❌ Fail | BUG-021: all 6480 rows rendered at once — no pagination/virtual scroll |
| Gender filter applied | ❌ Fail | BUG-022: user said "Female rates only" — table shows Male for every row |
| **Post-fix E2E verification (2026-05-29, Annuitization Mortality.xlsx)** | | |
| Session naming from filename | ✅ Fixed | BUG-018: sidebar shows "2024 Annuitization Mortality with Improv..." |
| File chip (long filename) | ✅ Fixed | BUG-014: full filename on one line, no mid-word break |
| Plan confidence score | ✅ Fixed | BUG-011: "High confidence 82.0%, 1 table detected"; step log shows `Reading Excel data · Qx Table` |
| Plan card heading vs content | ✅ Fixed | BUG-016: heading matches content — actual table mapping shown |
| Agent reads user message context | ✅ Fixed | BUG-015: agent reads Qx Table sheet from notes |
| Gender filter applied | ✅ Fixed | BUG-022: all 6480 rows show Gender = Female |
| Rate table height constraint | ✅ Fixed | BUG-019: table fits in viewport with scrollbar; chat input visible at all times |
| Sticky approve action | ✅ Fixed | BUG-020: "Awaiting your approval" sticky banner + "Jump to Approve" button in top-right |
| Table pagination | ✅ Fixed | BUG-021: "Page 1 of 65 (6480 rows)" with Prev/Next controls |
| Approval card row count | ⚠️ Partial | BUG-012: approval card shows buttons only, no "N rows ready" text (minor) |
| HITL cards leave summary | ✅ Fixed | BUG-013: SubmittedChip now persists after submit via usePersistentInterrupt |
| Export completes | ✅ Pass | "Export ready — Download LifePRO CSV" shown; all 5 phases green |
| **Edge case: text sent before file attached (2026-05-29)** | | |
| Rate table replaces chat history | ❌ Bug | BUG-025: entire chat panel replaced by rate table; no scroll, no history, 1 DOM child only |
| No-file text message response | ❌ Bug | BUG-023: agent replies with hardcoded Welcome onboarding script instead of contextual reply |
| Chat order after file sent on 2nd message | ❌ Bug | BUG-024: parse card renders above the Welcome reply — thread is out of chronological order |
| `/admin/skill-experiences` | ✅ Pass | Empty state renders correctly; search filter present |
| **Full E2E observation run (2026-05-29, session e4be5bed, Annuitization.xlsx)** | | |
| File inject + send | ✅ Pass | File chip shows, send works, message delivered correctly |
| User message ordering in chat | ⚠️ Bug | BUG-024 still present: text and file appear as separate blocks in user bubble |
| Steps accordion (parse complete) | ✅ Pass | "1 step completed · Parsing document" accordion renders correctly |
| Parse card | ✅ Pass | 9 sheets found, all names correct |
| AI text position | ⚠️ Bug | AI "I've received 1 file" text renders BELOW the parse card, not above it |
| Clarification HITL card | ✅ Pass | All fields: sheet radio, gender radio, Yes/No, notes textarea — all functional |
| Clarification card audit trail | ✅ Fixed | BUG-013: SubmittedChip persists after Continue |
| Raw JSON in chat during plan | ❌ Bug | **BUG-026 (new)**: raw extraction plan JSON streams into chat then disappears |
| Intermediate reasoning in chat | ❌ Bug | BUG-026: AI reasoning text (column indices, Female col range) visible briefly then replaced |
| Steps jump 1→6 | ⚠️ Note | Steps accordion updates from "1 step" to "6 steps" in one jump — intermediate steps not shown |
| Plan card (2026-05-29) | ✅ Pass | "High confidence 88.0%, 1 table (mortality-improvement)" |
| Plan confirmation audit trail | ✅ Fixed | BUG-013: SubmittedChip persists after Confirm |
| Rate table layout (2026-05-29) | ❌ Fail | **BUG-025 root cause confirmed**: table is flex sibling, takes 686px; chat squashed to 170px |
| Chat history during Review | ❌ Fail | BUG-025: chat container rendered at top:-100px, 170px height — history inaccessible |
| Approval card (2026-05-29) | ✅ Pass | "Approve and Export / 6480 rows ready for export. No flags detected." |
| Jump to Approve button | ✅ Pass | "Jump to Approve" button in top-right header works |
| `/admin/skill-drafts` | ✅ Pass | Pending/Approved/Rejected tabs switch correctly |
| `/admin/drift-alerts` | ✅ Pass | "Show resolved" toggle works; empty state correct |
| `/admin/synthesis-log` | ✅ Pass | Empty state renders correctly; search filter present |
| Sign out | ✅ Pass | Redirects to login |
