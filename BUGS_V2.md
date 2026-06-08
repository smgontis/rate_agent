# Bug Tracker V2 — LAI-1393 Rate Extraction Agent

**Latest E2E test run: 2026-06-04**
Session tested: `160be6e8-f198-4489-8f0a-91482531df7c`
File: `2024 Annuitization Mortality with Improvement.xlsx`
Flow: New session → Upload Excel → Chat instruction → Parse → Plan → Extract → Approve → Export
Screenshots: `c:/tmp/e2e_step*.png`

Previous run: 2026-06-03, session `b6fe642d-0da6-4838-8df5-82d1ba604243`

---

## Overall E2E Result: ✅ Pipeline completes end-to-end

The full pipeline runs successfully from upload to CSV export. All five phases complete (Parse → Plan → Extract → Review → Export). The "Download LifePRO CSV" link appears. Confirmed via Aurora `checkpoint_writes` table — all 9 graph nodes executed in correct order (__start__ → chat_node → ingest_node → chat_node → plan_generation_node → plan_confirmation_hitl_node → extraction_node → approval_hitl_node → export_node). DB shows `phase = 'exported'`, `skill_experiences.outcome = 'accepted'`, `corrections = {}`.

---

## BUG-V2-00 — 🟡 HIGH: Plan card content invisible — HITL confirm/approve works via textarea placeholder only

**Status:** Open — severity downgraded from Critical (2026-06-04)
**Severity:** High — plan content is never shown; user confirms/approves blindly
**Affected route:** `/session/[id]` → Plan phase and Review phase HITL steps

### Status update (2026-06-04 run)
The previous Critical symptom (zero second-turn content in DOM) no longer reproduces. In today's run:
- ✅ Second-turn steps accordion renders correctly (7 steps: list_drift_alerts → … → Extracting rate data → Exporting CSV)
- ✅ "Awaiting your approval" banner appears; "Jump to Approve" button works
- ✅ Phase bar advances correctly through all 5 nodes
- ✅ HITL pauses work: textarea placeholder changes to "Type a correction…or 'confirm' to proceed…"
- ❌ **Plan card text content never appears in `document.body.innerText`** — the render-action component renders inside a shadow/slot but produces no accessible text. The user can only tell a HITL is waiting by the textarea placeholder change.

### Remaining symptom
After plan_generation_node completes (5 steps shown), the agent displays "Got it — analysing the documents and building an extraction plan…" as persistent text. The actual plan (sheet name, column mappings, confidence score) is inside a CopilotKit render component that does **not** render visible text the user can read before typing "confirm". Same pattern at the approval step — no rate table shown, just the HITL textarea.

### DOM evidence (2026-06-04)
`document.body.innerText` at plan HITL = 1292 chars total. No plan JSON, no column mapping, no confidence score. The only plan-related text is "Got it — analysing the documents and building an extraction plan…". Confirmed across 24 polls (192s) — body length never grew while HITL was paused.

### Root Cause
`plan_generation_node` writes `extraction_plan` to state; the frontend `useRenderTool("render_extraction_plan")` renders it as a React component but that component either: (a) renders inside a non-accessible DOM structure, or (b) only shows after the user types "confirm" (too late). See BUG-V2-03 for the flicker-and-disappear variant.

### Impact
- User confirms a plan they cannot read
- User approves an extraction they cannot review (no rate table visible — see BUG-V2-04)
- The `textarea` placeholder is the only discovery mechanism; "confirm" and "approve" are magic words

---

## BUG-V2-01 — Steps accordion from turn 2 renders above turn 1 content (wrong chat order)

**Status:** Partially fixed (2026-06-04) — second-turn steps now render below second user message, but parse card from turn 1 still bleeds into turn 2 area (see BUG-V2-02)
**Severity:** High → Medium (downgraded — core ordering fixed, residual card duplication remains)
**Affected route:** `/session/[id]` → after second user message triggers plan generation

### Status update (2026-06-04)
Previous symptom (steps accordion above turn 1 content) no longer reproduces. Current observed order:
```
[You] "Please extract the rates..."  (first message — correct, scrolled off)
[Agent] "I've received 1 file..."    (turn 1 text — correct, scrolled off)
[You] "use Qx Table for rate extract and use male and band as 1"  ← correct
[Agent] 7 steps completed accordion  ← correct position for turn 2
  - list_drift_alerts / search_past_experiences / get_workbook_metadata
  - Reading Excel data · Qx Table / Loading skill
  - Extracting rate data / Exporting CSV
[Parse card — 9 sheets]  ← STILL WRONG: turn 1 card appears inside turn 2 area
[Agent] "Got it — analysing the documents..."
[Export ready — Download LifePRO CSV]
```

The primary ordering regression is fixed. The parse card re-injection (BUG-V2-02) is the remaining issue.

---

## BUG-V2-02 — Parse card (9 sheets) duplicated inside turn 2 steps accordion

**Status:** Open — confirmed 2026-06-04
**Severity:** Medium — redundant/misleading UI
**Affected route:** `/session/[id]` → during/after plan generation step accordion

### Symptom (confirmed 2026-06-04)
The XLS parse card ("2024 Annuitization Mortality with Im... / Sheets: 9 / SHEETS FOUND: Input, Qx Table...") renders below the "7 steps completed" accordion of the second agent turn, even though it belongs to turn 1 (parse phase). In the final export screenshot it appears as: steps accordion → parse card → "Got it — analysing…" text, all in the same visual block for turn 2.

### Root Cause
`ingest_node` writes `render_summary_card` to state; this value persists in LangGraph state across turns. On turn 2, CopilotKit re-renders the latest state snapshot, which still contains `render_summary_card`, inserting the card again in the new turn's message area.

### Impact
User sees the parse card twice in two different contexts. Clutters the chat and makes it look like parsing ran again during plan generation.

---

## BUG-V2-03 — Plan confirmation card never visible (merged with BUG-V2-00)

**Status:** Open — merged into BUG-V2-00 (2026-06-04)
**Severity:** High
**Affected route:** `/session/[id]` → Plan phase → plan generation completing

### Status update (2026-06-04)
This is the same root cause as BUG-V2-00. The plan card does not flicker and disappear — it simply never renders visible text. The `render_extraction_plan` CopilotKit component exists in the DOM but produces no `innerText`. Confirmed via 192s of polling with body length = 1292 chars constant while HITL was paused — no plan content ever materialized.

The only signal that the HITL is waiting for confirmation is the textarea placeholder change: *"Type a correction (e.g. 'change rate type to age-duration') or 'confirm' to proceed…"*

See BUG-V2-00 for full details.

---

## BUG-V2-04 — No rate table shown in Review phase — user approves without seeing extracted data

**Status:** Open — confirmed 2026-06-04
**Severity:** High — user cannot review extracted rows before approving export
**Affected route:** `/session/[id]` → Review phase → approval

### Status update (2026-06-04)
Confirmed: "Awaiting your approval" banner appears and the textarea shows "Type 'approve' to export, or ask me anything about the extracted rates…" but no rate table is visible in the chat area. The chat panel shows only:
- "7 steps completed" accordion (list_drift_alerts … Extracting rate data)
- Duplicated parse card (BUG-V2-02)
- "Got it — analysing the documents…" text

No table of extracted rows is shown before the user types "approve". The `render_rate_table` state key is set (confirmed via frontend console log: `render_rate_table` appears in the state keys list) but its CopilotKit render component produces no visible content in the main chat panel — same root cause as BUG-V2-00/BUG-V2-03.

### Impact
User approves a blind export. No opportunity to catch wrong gender filter, wrong columns, or wrong row count before the CSV is generated. The "approve" HITL is meaningless without the data table.

---

## BUG-V2-05 — "approve" / "confirm" sent as plain text in chat — no HITL card for review step

**Status:** Open
**Severity:** Medium — UX regression; old flow used structured HITL cards with buttons; new flow uses raw text commands that are non-discoverable
**Affected route:** `/session/[id]` → Plan confirmation and Approval steps

### Symptom
The plan confirmation step shows a plain text input: "Type a correction (e.g. 'change rate type to age-duration') or 'confirm' to proceed."
The approval step shows: "Type 'approve', or ask me anything about the extracted rates..."

Users must know to type "confirm" or "approve" as magic words. There are no buttons, no structured card, no visual affordance for the primary action.

### Root Cause
The new chat-driven flow removed the structured HITL interrupt cards in favour of free-text chat replies. The plan card and approval card no longer render as persistent UI cards — the user interacts purely via text.

### Impact
- Non-discoverable: first-time users won't know to type "confirm" or "approve"
- No visual confirmation of what they are approving (see BUG-V2-03, BUG-V2-04)
- Regression from the previous version which had clear Confirm/Reject buttons

---

## BUG-V2-06 — Phase progress dots reset to inactive after second user message

**Status:** Open
**Severity:** Low — cosmetic; momentarily confusing
**Affected route:** `/session/[id]` → phase timeline header

### Symptom
After parse completes (Parse dot turns green, Plan dot turns orange), the user sends a second message to trigger plan generation. At the moment the second message is sent, **all phase dots reset to inactive/grey** before the agent starts working again. They remain inactive briefly, then the correct active state returns.

### Root Cause
The phase state in the frontend is likely tied to the agent's LangGraph state, which briefly resets to a "start" or "idle" state when a new graph run begins on the second user message.

### Impact
Minor confusion — users may think the workflow restarted from scratch.

---

## BUG-V2-07 — Loading spinner (black dot) appears at bottom of page, disconnected from agent steps

**Status:** Open
**Severity:** Low — cosmetic; misplaced spinner creates visual noise
**Affected route:** `/session/[id]` → while agent is working

### Symptom
While the agent is processing (plan generation or extraction), a plain black dot spinner appears near the bottom-left of the page (y ≈ 609px), separate from and below the steps accordion. It has no label and appears disconnected from the work happening.

### Root Cause
The CopilotKit loading indicator is rendering at the end of the message list rather than inline with the active agent turn.

### Impact
Minor — cosmetic issue that looks broken/unpolished.

---

## BUG-V2-08 — Agent intro text ("I've received 1 file...") renders below the parse card, not above

**Status:** Open
**Severity:** Low — message ordering is illogical; text announces what it's about to do after showing the result
**Affected route:** `/session/[id]` → first agent turn

### Symptom
The agent text "I've received 1 file: '...xlsx'. I'll now parse the documents, identify rate formats, and build an extraction plan. I'll share the plan with you once it's ready." renders **below** the parse result card (9 sheets found). Logically this text should appear before the result.

### Root Cause
CopilotKit renders tool call results (parse card) before the agent's final text message in the same turn. The text is appended at the end of the turn stream, after all tool results have already been rendered.

### Impact
The conversation reads backwards: result appears before the agent says what it's doing.

---

## Summary Table

| Bug | Severity | Status (2026-06-04) | Area |
|-----|----------|---------------------|------|
| BUG-V2-00: Plan/approval card content never visible — HITL works via placeholder only | **High** | Open (was Critical) | Chat rendering / HITL |
| BUG-V2-01: Steps accordion wrong position in thread | Medium | Partially fixed (ordering OK; parse card bleed remains) | Chat ordering |
| BUG-V2-02: Parse card duplicated inside turn 2 area | Medium | Open | Chat rendering |
| BUG-V2-03: Plan card flicker (merged into BUG-V2-00) | High | Open (see BUG-V2-00) | Plan HITL |
| BUG-V2-04: No rate table in Review phase | High | Open | Review UX |
| BUG-V2-05: No HITL card for confirm/approve — raw text only | Medium | Open | HITL UX |
| BUG-V2-06: Phase dots reset on second message | Low | Open | Phase UI |
| BUG-V2-07: Loading spinner misplaced at page bottom | Low | Open | Loading UI |
| BUG-V2-08: Agent intro text appears below parse card | Low | Open | Chat ordering |

### What Works (confirmed 2026-06-04)
- ✅ Full pipeline end-to-end: Upload → Parse → Plan → Extract → Approve → Export (Aurora DB confirmed)
- ✅ New session creation navigates directly to `/session/[id]`
- ✅ Session name auto-set from uploaded filename
- ✅ File attachment chip shows filename + size (1.1 MB) before sending
- ✅ Parse completes fast (~5s): 9 sheets found, all names correct
- ✅ Turn 2 steps accordion renders in correct position (BUG-V2-01 ordering fixed)
- ✅ 7 agent steps shown: list_drift_alerts, search_past_experiences, get_workbook_metadata, Reading Excel data · Qx Table, Loading skill, Extracting rate data, Exporting CSV
- ✅ HITL plan pause: textarea placeholder changes; "confirm" resumes graph
- ✅ "Awaiting your approval" banner + "Jump to Approve" button
- ✅ HITL approval: "approve" resumes graph and triggers export_node
- ✅ All 5 phase dots light up green on export
- ✅ "Export ready — Download LifePRO CSV" link appears
- ✅ `skill_experiences` row written post-export (outcome=accepted, corrections={})
- ✅ All 9 LangGraph nodes executed in correct order (confirmed via checkpoint_writes)
