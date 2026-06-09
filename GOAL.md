You are working on the LAI-1393 Rate Extraction Agent project located at:
C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\Jira\LAI-1393

OBJECTIVE: Get the application working end-to-end (frontend + backend) without failures,
verified by both automated tests and a full manual browser walkthrough.

---

## RULES — READ FIRST, FOLLOW ALWAYS

1. UNDERSTAND BEFORE YOU ACT. Read the relevant code fully before making any change.
2. DO NOT make a code change unless you are confident it is correct and you understand why.
3. ONE BUG AT A TIME. Fix, verify, move to the next. Do not batch unrelated changes.
4. NEVER guess at a fix. If you are unsure, read more code or run the app and observe.
5. ALL CHANGES go on a new git branch created from main:
   git checkout main && git pull && git checkout -b fix/e2e-session-flow
6. After each fix, run the relevant test or manually verify the fix worked before moving on.
7. Log every bug you find, every fix you make, and every verification result as you go.

---

## CONTEXT — WHAT THIS PROJECT IS

A LangGraph + FastAPI backend + Next.js frontend that extracts actuarial rate tables
from PDF/Excel files into LifePRO CSV format. The pipeline is Human-in-the-Loop (HITL):

  Upload → Ingest → Clarification Loop → Plan Confirmation → Extraction → Approval → Export

Key files to read BEFORE touching any code:
- CLAUDE.md              — architecture, commands, constraints, known open bugs
- CONTEXT.md             — domain glossary, HITL flow, all UI behaviour rules
- docs/FLOW-AND-BEHAVIOUR.md — full end-to-end expected behaviour spec
- html-preview/05-session-v2.2.html — visual design target for the session UI
- BUGS.md, BUGS_V2.md, bugs_v3.md — full bug history

Backend:
  backend/main.py                          — FastAPI entrypoint, all HTTP routes
  backend/src/agent/graph.py               — LangGraph graph definition
  backend/src/agent/state.py               — AgentState + Phase enum
  backend/src/agent/nodes/plan.py          — plan generation + clarification loop
  backend/src/agent/nodes/extract.py       — extraction node
  backend/src/agent/nodes/export.py        — approval HITL + export node
  backend/src/agent/nodes/ingest.py        — ingest node
  backend/src/agent/nodes/chat.py          — chat node
  backend/src/cir/schema.py                — CIRDocument / RateAtom data model

Frontend:
  frontend/src/app/session/[id]/page.tsx   — session page (HITL card rendering, chat)
  frontend/src/app/session/[id]/layout.tsx — per-session CopilotKit provider
  frontend/src/app/layout.tsx              — root CopilotKit provider
  frontend/src/app/api/copilotkit/route.ts — AG-UI streaming proxy
  frontend/src/lib/phases.ts               — phase enum (must stay in sync with backend)
  frontend/src/components/                 — all card components (clarification, plan, rate table)

---

## STEP 1 — ENVIRONMENT SETUP & HEALTH CHECK

Before touching any bug, verify the environment is healthy:

1. Create branch:
   git checkout main && git pull && git checkout -b fix/e2e-session-flow

2. Start infrastructure:
   make infra   (PostgreSQL + PDF MCP + Excel MCP via Docker)
   make health  (verify all services respond)

3. Check AWS credentials + S3:
   curl http://localhost:8123/health/s3
   → Must return 200 with bucket accessible. If not, fix AWS env before proceeding.

4. Apply S3 CORS (if not already done):
   make setup-cors
   → Required for browser file uploads. Without it uploads silently fail with "Failed to fetch".

5. Check phase enum sync:
   make check-phases
   → If this errors, run: make generate-phases
   → Commit both backend/src/agent/state.py and frontend/src/lib/phases.ts together.

6. Start backend + frontend:
   make backend   (FastAPI on :8123)
   make frontend  (Next.js on :3000)

7. Confirm both are running:
   curl http://localhost:8123/health  → 200
   curl http://localhost:3000         → 200

---

## STEP 2 — RUN AUTOMATED TESTS (BASELINE)

Run all automated tests BEFORE making any fix. Record which tests pass and which fail.
This gives you a baseline.

### Backend tests:
   cd backend && pytest -v
   (or: make test-backend)

   Pay attention to:
   - Any test touching plan.py, graph.py, extract.py, export.py
   - Any test touching clarification question parsing / answer handling
   - Any test for HITL node routing

### Frontend tests:
   make test-frontend
   (or: cd frontend && npx jest)

   Pay attention to:
   - Clarification card component tests (submit payload shape)
   - Rate table component tests (layout/rendering)
   - Phase timeline tests
   - Any test for interrupt resolution via chat

Record all failures. These are your second list of bugs alongside the known ones below.

---

## STEP 3 — KNOWN BUGS TO FIX (priority order)

### BUG-A (CRITICAL) — empty_plan silently routes to END
Evidence: session log Test_logs/2005103e-7450-429e-a5d1-8c2af43005fd/session.jsonl line 86:
  plan_generation_node node.exit → "goto:END", "empty_plan"
After the 3rd clarification round the plan node produced an empty plan and silently ended
the session. The user received no error message and was stuck for 24 minutes.

Investigation:
- Read plan.py: find the condition that sets empty_plan
- Read graph.py: find the edge that routes empty_plan → END
Fix:
- empty_plan must route to start_over_node (not END) with a clear agent message:
  "I wasn't able to build an extraction plan. Let's start over."
- Never silently terminate a session.
Verify: trigger the empty_plan path in a test or by submitting bad/incomplete answers.

---

### BUG-B (HIGH) — Clarification answers incomplete on submit
Evidence: session log lines 39, 70:
  questions:3 asked → answers:2 submitted
  questions:4 asked → answers:2 submitted

Investigation:
- Read the frontend clarification card component: what payload does Submit send?
- Read plan.py / plan_clarification_hitl_node: how are answers parsed from the interrupt?
- Check: are all filled fields included in the payload, or only changed ones?
Fix:
- All fields that have a value (whether typed or pre-selected) must be included in answers.
- Backend must not silently drop fields.
Verify:
- Fill all fields in the clarification card → Submit → confirm backend receives all answers.
- Check backend logs: answers count must equal questions count (or all filled fields).

---

### BUG-025 (HIGH) — Rate table renders above/outside chat panel
Evidence: CLAUDE.md known bugs, BUG-025.
During Review phase the rate table renders as a full-height flex sibling above the chat
panel (~686px), squashing chat to ~170px. Chat history becomes inaccessible.

Investigation:
- Find the rate table / approval card component in frontend/src/components/
- Check its CSS: is it inside the chat scroll container or outside it?
- Reference: html-preview/05-session-v2.2.html for how it should look
  (rate table is an in-thread card inside the chat scroll)
Fix:
- Rate table must render INSIDE the chat scroll as an in-thread card, not as a sibling.
- It must have a max-height so the approve/reject footer is always visible.
- The chat history above it must remain scrollable and accessible.
Verify:
- In browser: reach Review phase → confirm rate table is inside chat scroll
- Confirm chat messages above the table are visible by scrolling up
- Confirm Approve/Reject buttons are visible without needing to scroll down

---

### BUG-026 (MEDIUM) — Raw LLM JSON/reasoning streams into chat then disappears
Evidence: CLAUDE.md known bugs, BUG-026.
During plan generation, raw JSON and intermediate LLM reasoning text appears in the
chat panel then vanishes when the plan is ready.

Investigation:
- Find where streaming text from plan_generation_node is emitted to the frontend
- Find what CopilotKit/AG-UI event causes intermediate text to appear
- The spec says: during plan generation only the Agent Steps panel (shimmer) should show.
  Raw LLM output should never appear in the chat thread.
Fix:
- Suppress intermediate streaming text from plan_generation_node in the chat thread.
- Only the Agent Steps panel updates should be visible during this phase.
Verify:
- Trigger plan generation → confirm no raw JSON or reasoning text appears in chat
- Confirm Agent Steps panel shows shimmer on active steps

---

## STEP 4 — FRONTEND VISUAL VERIFICATION (browser walkthrough)

After all fixes, open http://localhost:3000 and walk through the full flow manually.
Verify EVERY checkpoint below in the browser. Open DevTools (F12) → Console + Network tabs.

### Pre-upload
- [ ] Page loads without JS console errors
- [ ] Input placeholder reads: "Upload a rate card (PDF/Excel) to get started…"
- [ ] Model selector shows "Claude Haiku 4.5" as default
- [ ] Attach button is visible

### Upload
- [ ] Attach a file from: excel_files/2024 Annuitization Mortality with Improvement.xlsx
- [ ] File chip appears above the textarea (filename + XLS badge)
- [ ] Press Send
- [ ] Network tab: PUT to S3 presigned URL returns 200 (not "Failed to fetch")

### Ingest / Parse phase
- [ ] Phase timeline: Parse dot pulses blue
- [ ] Agent Steps panel appears in chat with shimmer on active step
- [ ] Steps complete → panel collapses to "✓ N steps completed"
- [ ] Summary card appears in chat (sheet count, table count, column headers)
- [ ] Summary card is a permanent milestone (does NOT disappear)
- [ ] Phase timeline: Parse dot turns green
- [ ] Agent reply: "Documents are ready. What would you like to extract?"

### Intent
- [ ] Input placeholder changes to reflect the ready state
- [ ] Type: "Extract all mortality rates" → Send

### Clarification loop
- [ ] Phase timeline: Plan dot pulses blue
- [ ] Agent Steps panel resets and fills with plan steps (shimmer on active)
- [ ] NO raw JSON or LLM reasoning appears in chat (BUG-026 fixed)
- [ ] Clarification card appears in chat with amber header "Clarification needed"
- [ ] rate_id field is present and marked required (*)
- [ ] rate_type field is present and marked required (*)
- [ ] Skip button is DISABLED until rate_id and rate_type are filled
- [ ] Submit button is DISABLED until rate_id and rate_type are filled
- [ ] Fill ALL fields → Submit
- [ ] Card collapses to submitted chip showing the answered values
- [ ] Backend log confirms: answers count matches questions count (BUG-B fixed)
- [ ] If another clarification round fires: repeat above checks

### Plan Confirmation
- [ ] Plan Confirmation card appears in chat (not empty, not silent END — BUG-A fixed)
- [ ] Card shows: clarification answers, tables to extract, column mappings, confidence %
- [ ] "Edit answers" button is present
- [ ] "Confirm & Extract" button is present
- [ ] Click "Confirm & Extract"
- [ ] Card footer updates to "✓ Plan confirmed"

### Extraction
- [ ] Phase timeline: Extract dot pulses blue
- [ ] Agent Steps panel resets, shows extraction steps with shimmer
- [ ] Tool result block appears after extraction: extract_rates · N rows · N tables
- [ ] Tool result block is collapsible and auto-opens
- [ ] Agent message: "Extraction complete — N rows across N tables"

### Review / Approval
- [ ] Phase timeline: Review dot pulses orange
- [ ] Rate table card appears INSIDE chat scroll (BUG-025 fixed)
- [ ] Chat history ABOVE the table is still accessible by scrolling up
- [ ] Table shows correct schema columns (AGE_DURATION: Rate ID, Rate Type, Age, Gender, Band, UW Class, Duration, Rate)
- [ ] Filter bar is visible (dropdowns for categorical, min/max for numeric)
- [ ] Pagination shows "Page 1 of N (X rows)"
- [ ] Approve/Reject buttons are visible without scrolling
- [ ] Badge reads "● Pending Review" (orange)
- [ ] Fullscreen button opens modal with same table
- [ ] Click "Approve & Export"
- [ ] Badge updates to "● Exporting…" (blue pulse), buttons disabled
- [ ] Badge updates to "✓ Approved" (green)
- [ ] "↓ Download LifePRO CSV" button appears

### Export
- [ ] Phase timeline: Export dot turns green (all 5 dots green)
- [ ] Agent message: "Export complete — filename.csv (N rows) is ready"
- [ ] Click Download CSV → file downloads
- [ ] Open downloaded CSV → verify it has correct columns and N rows of data

### Chat as universal resolver (spot check)
- [ ] Start a new session → reach Plan Confirmation
- [ ] Instead of clicking "Confirm & Extract", TYPE "confirm" in chat → same result
- [ ] Start another session → reach Approval
- [ ] Instead of clicking "Approve & Export", TYPE "approve" in chat → same result

---

## STEP 5 — RE-RUN AUTOMATED TESTS AFTER ALL FIXES

   make test-backend   → all backend tests must pass
   make test-frontend  → all frontend tests must pass
   make check-phases   → phase enum must be in sync

---

## STEP 6 — FINAL REPORT

When done, produce a report with:
1. Branch name
2. Every bug fixed: bug ID, root cause found, file(s) changed, how it was verified
3. Every automated test: before/after pass/fail count
4. Manual browser walkthrough: all checkpoints above — pass or fail
5. Any remaining issues not fixed (with reason)
6. The downloaded CSV filename and row count from the final end-to-end test
