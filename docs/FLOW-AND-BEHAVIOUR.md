# Rate Extraction Agent — Full Flow & Behaviour Specification

_Written from design session 2026-06-04. This document describes the intended behaviour of every part of the session UI and backend pipeline._

---

## Table of Contents

1. [Session Shell](#1-session-shell)
2. [Upload](#2-upload)
3. [Ingest — Parse Phase](#3-ingest--parse-phase)
4. [User States Intent](#4-user-states-intent)
5. [Plan Generation — Clarification Loop](#5-plan-generation--clarification-loop)
6. [Plan Confirmation Card](#6-plan-confirmation-card)
7. [Extraction](#7-extraction)
8. [Approval — Rate Table Card](#8-approval--rate-table-card)
9. [Export & Download](#9-export--download)
10. [Post-Export Re-work](#10-post-export-re-work)
11. [Plan Reuse — Same Plan, Different Sheet](#11-plan-reuse--same-plan-different-sheet)
12. [Chat Behaviour Throughout](#12-chat-behaviour-throughout)
13. [Model Selector](#13-model-selector)
14. [Session Persistence](#14-session-persistence)
15. [Conversation Milestones — General Rules](#15-conversation-milestones--general-rules)

---

## 1. Session Shell

The session page has three areas:

```
┌─────────────────────────────────────────────────────────────────┐
│ TOP NAV: ← Dashboard  |  Session name  |  Phase timeline  | EXL │
├──────────┬──────────────────────────────────────────────────────┤
│          │                                                       │
│ SIDEBAR  │  CHAT CONVERSATION                                   │
│          │  (all cards, messages, milestones appear here)       │
│ Sessions │                                                       │
│ list     │                                                       │
│          ├──────────────────────────────────────────────────────┤
│          │  INPUT BAR: [Attach +] [Model ▾] [textarea] [Send]  │
└──────────┴──────────────────────────────────────────────────────┘
```

**Phase timeline** in the top nav shows 5 steps: Parse → Plan → Extract → Review → Export. Each step dot turns green when that phase completes.

**All cards are inside the chat conversation.** Nothing floats outside it. Summary cards, steps panels, clarification cards, plan cards, tool result blocks, rate tables — all scroll with the chat thread as permanent milestones.

**Auto-scroll:** Every time a new message or card is added, the chat scrolls smoothly to the bottom.

---

## 2. Upload

User attaches one or more PDF or Excel files via the `+` Attach button in the input bar. Files appear as chips above the textarea:

```
┌─────────────────────────────────────────────────────┐
│ [PDF] AIG_RateManual.pdf  ×   [XLS] Rates_v3.xlsx × │
│ ________________________________________________     │
│ Type a message…                                      │
│                          [Claude Haiku 4.5 ▾] [↑]  │
└─────────────────────────────────────────────────────┘
```

User optionally types a message (e.g. "Get COI rates from Sheet 1") and presses Send. Files and message are sent together.

```
[You]   Here are the rate files for AIG Life Q4 2024.
        [PDF] AIG_RateManual.pdf   [XLS] AIG_Rates_v3.xlsx
```

---

## 3. Ingest — Parse Phase

Phase timeline: **Parse** dot pulses blue.

The Agent Steps panel appears in the chat immediately, showing parse steps with **shimmer animation** on the active step label:

```
[Agent]  ⟳ 1 of 2 steps
         │ ⟳ Parsing document ~~~shimmer~~~  · AIG_RateManual.pdf
         │ ○ Parsing document               · AIG_Rates_v3.xlsx
```

Each step updates to a green checkmark as it finishes. When all steps complete the panel collapses to "✓ 2 steps completed" and stays permanently in chat.

### Summary Cards

One card per uploaded file is emitted permanently into the chat — between the steps panel and the agent's reply:

```
[Agent]  ✓ 2 steps completed

         ┌─ PDF · AIG_RateManual.pdf ──────────────────┐
         │ Pages: 42        Tables found: 3             │
         │                                              │
         │ TABLES FOUND                                 │
         │ Table 1 · p12 · 180r × 6c                   │
         │   AGE · GENDER · FACE_BAND · SMOKER · RATE   │
         │ Table 2 · p14 · 67r × 5c                    │
         │   AGE · RTG_CLS · FACE_BAND · RATE · TABLE_ID│
         │ Table 3 · p18 · 24r × 4c                    │
         │   BAND_LOW · BAND_HIGH · FLAT_EXTRA · NOTES  │
         └──────────────────────────────────────────────┘
         ┌─ XLS · AIG_Rates_v3.xlsx ───────────────────┐
         │ Sheets: 3        Tables found: 2             │
         │                                              │
         │ SHEETS FOUND                                 │
         │ COI_Rates   Rider_Rates   Lookup_Tables      │
         │                                              │
         │ TABLES FOUND                                 │
         │ Table 1 · COI_Rates · 120r × 7c             │
         │   AGE · SEX · SMOKER · FACE_BAND · COI_RATE  │
         │ Table 2 · Rider_Rates · 48r × 5c            │
         │   AGE · RIDER_TYPE · GENDER · RATE · NOTES   │
         └──────────────────────────────────────────────┘

[Agent]  Documents are ready. What would you like to extract?
         For example: *'Get COI rates from Table 1'* or *'Extract all mortality rates'*.
```

**Summary cards are permanent milestones.** They never disappear. The user can scroll back to them at any time.

Phase timeline: **Parse** dot turns green.

---

## 4. User States Intent

The user types what they want to extract:

```
[You]   Get COI rates from Table 1.
```

Or with more detail:

```
[You]   Extract Female rates only from the Qx Table sheet.
```

The agent reads this message and uses it as authoritative context — sheet names, gender filters, rate type preferences are all honoured. The message is passed into the plan generation LLM prompt directly.

---

## 5. Plan Generation — Clarification Loop

Phase timeline: **Plan** dot pulses blue.

The Agent Steps panel resets to empty and fills with planning steps:

```
[Agent]  Got it — analysing the documents and building an extraction plan…

         ⟳ 3 of 5 steps
         │ ✓ Reading Excel data    · COI_Rates
         │ ✓ Loading skill         · rate-extraction
         │ ⟳ Preparing questions ~~~shimmer~~~
```

### Schema Detection (first priority)

Before asking about any other field, the LLM must determine the output schema. There are three schemas:

| Schema | Output columns |
|--------|---------------|
| `AGE_DURATION` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Duration, Rate |
| `ATTAINED_AGE` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Rate |
| `DECLARED_INTEREST` | Rate ID, Rate Type, Rule, Effective Date, Start Date, Declared Rate, Investment Code, Rate Duration Period Code, Duration, Multiplier |

If the LLM detects the schema confidently from the document → shows it as a **confirmation question** (pre-filled). If ambiguous → shows it as a **resolution question** (user must choose).

### Per-field Resolution Rule

Every required field goes through the same rule — not just gender/band/uw_class:

- **LLM found the value in the document and is confident** → **Confirmation question**: "I plan to use X — does that look right or do you have a suggestion?"
- **LLM cannot determine the value** → **Resolution question**: "I couldn't determine [field] — what value should I use?"

**Mandatory fields always asked in Round 1 (backend-enforced):**
- `rate_id` — always a resolution question. Never inferred from the document.
- `rate_type` — always a resolution question. It is a LifePRO business segment code owned by the actuary.

### Clarification Card

One card per round. All unresolved fields appear together in one card. The user submits once.

**Card header:**
- All questions are confirmations → header reads **"Confirm my plan"**
- Any question is a resolution → header reads **"Clarification needed"**

**Example Round 1 card:**

```
┌─ Clarification needed ──────── COI_Rates ──────────┐
│                                                     │
│ What is the Rate ID for this extraction?            │
│ [ _________________________________ ]               │
│                                                     │
│ What LifePRO rate type (segment code) applies?      │
│ [ _________________________________ ]               │
│ e.g. PR, DB, CV, DI, CM                             │
│                                                     │
│ I detected the output schema as AGE_DURATION —      │
│ does that look right?                               │
│ [AGE_DURATION ✓] [ATTAINED_AGE] [DECLARED_INTEREST] │
│                                                     │
│ I found Male and Female rows — extract both?        │
│ Proposed: Both                                      │
│ [Both ✓] [Male] [Female]   or type: [ _________ ]  │
│                                                     │
│  Skip — use defaults          Submit answers →      │
└─────────────────────────────────────────────────────┘
```

**Confirmation question widget:** proposed value is pre-selected. User clicks "Looks good" or types any value they want instead.

**Resolution question widget:** blank text input or option pills for known-value fields.

**Skip button rules:**
- "Skip — use defaults" is **disabled** until all mandatory fields have a value entered
- Mandatory fields: `rate_id` and `rate_type` — marked with a `*` required indicator in the card
- Optional fields (band, uw_class, notes, gender when readable from file) can be skipped
- The Submit button follows the same rule — disabled until mandatory fields are filled

After submit the card collapses to a submitted chip:
```
● Answered: B0805IB07B · PR · AGE_DURATION · Both
```

The chip is a **permanent milestone** in the chat.

### Loop Stopping Condition

The backend runs a full LLM pass after every clarification round. The loop stops only when **both** are true for every table:
1. `needs_clarification = False`
2. `confidence >= 0.90`

If confidence is 0.88 even with all fields answered, another clarification round fires. The LLM generates new questions targeting whatever is still uncertain.

**Example Round 2 card** (LLM still unsure about Band and UW Class):

```
┌─ Clarification needed ──────────────────────────────┐
│                                                     │
│ I couldn't find a Band column — what band applies?  │
│ [1 ✓] [2] [3] [4]   or type: [ ________ ]          │
│                                                     │
│ I couldn't find a UW Class column — what applies?   │
│ [S] [N] [P] [T]   or type: [ ________ ]             │
│                                                     │
│  Skip — use defaults          Submit answers →      │
└─────────────────────────────────────────────────────┘
```

Once both gates pass the loop ends and the Plan Confirmation Card appears.

---

## 6. Plan Confirmation Card

```
[Agent]  Plan ready — 2 tables identified, all fields resolved. Review and confirm.

         ┌─ Extraction Plan ─────────────────────── [↕] ─┐
         │ AIG_RateManual.pdf · 2 tables · 93% confidence │
         │                                                 │
         │ CLARIFICATION ANSWERS                          │
         │   Rate ID:     B0805IB07B                      │
         │   Rate Type:   PR                              │
         │   Schema:      AGE_DURATION                    │
         │   Gender:      Both                            │
         │   Band:        1                               │
         │   UW Class:    S                               │
         │                                                 │
         │ TABLES TO EXTRACT                              │
         │   T001 — Mortality / COI  (High · 93%)         │
         │   AIG_RateManual.pdf · p12 · Table 1           │
         │   AGE → age   GENDER → gender   RATE → rate    │
         │                                                 │
         │   T002 — Flat Extra  (Medium · 71%)            │
         │   AIG_RateManual.pdf · p14 · Table 2           │
         │   AGE → age   RTG_CLS → rating_class           │
         │                                                 │
         │ Need changes? Type a correction or edit answers│
         │                                                 │
         │ [Edit answers]      [Plan confirmed ✓] [Confirm & Extract →] │
         └─────────────────────────────────────────────────┘
```

### Two ways to correct the plan

**Entry point 1 — Chat input:**
User types a correction: *"Change band to 2 and UW class to N"*
→ Resolves the interrupt as `{action: "corrections", text: "..."}` → `plan_generation_node` re-runs → new plan card appears → old plan card becomes superseded (buttons disabled).

**Entry point 2 — Edit answers button:**
User clicks "Edit answers" on the plan card → a clarification card opens pre-filled with **all previously submitted values** (every field, confirmation and resolution alike) → user changes only what needs changing, leaves the rest untouched → submits → same outcome as Entry point 1.

When the user clicks **Confirm & Extract** the card footer updates to "✓ Plan confirmed" and extraction starts.

---

## 7. Extraction

Phase timeline: **Extract** dot pulses blue.

Agent Steps panel resets and fills with extraction steps:

```
[Agent]  Plan confirmed — starting extraction now…

         ⟳ 1 of 2 steps
         │ ⟳ Extracting rate data ~~~shimmer~~~  · T001 COI_Rates
         │ ○ Extracting rate data               · T002 Flat Extra
```

Tables are processed **sequentially** — one at a time.

### Tool Result Block

After extraction completes, a collapsible tool result block auto-opens in the chat:

```
⌥ TOOL  extract_rates      247 rows · 2 tables · 1.4s   ▴
┌─────────────────────────────────────┐
│ status       "success"              │
│ ─────────────────────────────────── │
│ tables       2                      │
│ rows_T001    180                    │
│ rows_T002    67                     │
│ total_rows   247                    │
│ duration_ms  1402                   │
└─────────────────────────────────────┘
```

Status transitions: Pending → Running → Completed (auto-opens). Permanent milestone in chat.

```
[Agent]  Extraction complete — 247 rows across 2 tables.
         Review the results below and approve to export, or reject with feedback.
```

---

## 8. Approval — Rate Table Card

Phase timeline: **Review** dot pulses orange.

```
┌─ Extracted Rates ────── ● Pending Review   [⤢ Fullscreen] ─┐
│ AIG Life Q4 2024 · 2 tables · 247 rows                     │
├─────────────────────────────────────────────────────────────┤
│ [T001 — Mortality / COI  180]  [T002 — Flat Extra  67]     │  ← tabs
├─────────────────────────────────────────────────────────────┤
│ Filter  Gender [All ▾]  Band [All ▾]  Age min[  ] max[  ]  │  ← filter bar
│         UW Class [All ▾]  Rate min[  ] max[  ]   ✕ Clear   │
├─────────────────────────────────────────────────────────────┤
│ RATE_ID    │ RATE_TYPE │ AGE │ GENDER │ BAND │ UW_CLASS │ DURATION │ RATE │
│ B0805IB07B │ PR        │ 25  │ M      │ 1    │ S        │ 1        │ 0.82 │
│ B0805IB07B │ PR        │ 25  │ F      │ 1    │ S        │ 1        │ 0.61 │
│ B0805IB07B │ PR        │ 30  │ M      │ 1    │ S        │ 1        │ 1.04 │
│ …                                                           │
├─────────────────────────────────────────────────────────────┤
│ Page 1 of 2 (180 rows)           ← Prev      Next →        │  ← pagination
├─────────────────────────────────────────────────────────────┤
│ Review values — approve to export or reject to correct.    │
│ [Reject]                              [Approve & Export →] │
└─────────────────────────────────────────────────────────────┘
```

### Column rules

Only schema columns are shown — no internal fields:

| Schema | Columns |
|--------|---------|
| `AGE_DURATION` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Duration, Rate |
| `ATTAINED_AGE` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Rate |
| `DECLARED_INTEREST` | Rate ID, Rate Type, Rule, Effective Date, Start Date, Declared Rate, Investment Code, Rate Duration Period Code, Duration, Multiplier |

### Filters

- Categorical columns (Gender, UW Class, Band, Rate Type) → dropdown with distinct values + "(All)"
- Numeric columns (Age, Duration, Rate, Declared Rate) → min/max range inputs
- "Clear filters" button resets all

### Pagination

100 rows per page. "Page N of M (X rows)" in footer. Prev/Next buttons.

### Scrollable

Both horizontal and vertical within the table's bounded region. Table has `max-height` so the approve/reject footer is always visible.

### Fullscreen mode

Expand button opens a modal with the full table, same filter bar, same pagination. Modal closes on Escape or × button.

### Multi-table tabs

When plan has multiple tables, tabs appear above the filter bar. Each tab shows its row count badge. Switching tabs resets filters and pagination.

### Rejection

User clicks Reject → rejection panel opens below the table:

```
│ What needs to be corrected?                                │
│ [ SMOKER_STATUS filter wasn't applied correctly…       ]   │
│ [Cancel]                  [Send feedback & re-extract →]   │
```

User submits feedback → card footer updates to "✕ Rejected — re-extraction requested" → card buttons disabled (superseded) → backend re-runs `extraction_node` with feedback as context → new approval card appears → rejection cycle counter increments.

**Two independent counters:**
- `plan_correction_count` — increments on each plan correction (chat correction or edit answers). Cap: 5.
- `rejection_count` — increments on each rate table rejection + re-extraction (including post-export re-work). Cap: 5.

At cap the session routes to start-over. The counters are independent — exhausting one does not affect the other.

The user can also reject by typing in chat: *"the gender filter is wrong"* → same outcome.

---

## 9. Export & Download

### Card status transitions (in place)

```
WAITING FOR USER
┌─ Extracted Rates ──── ● Pending Review  [⤢] ──┐
│ …table…                                        │
│ [Reject]              [Approve & Export →]     │
└────────────────────────────────────────────────┘

WHILE EXPORTING
┌─ Extracted Rates ──── ● Exporting…  [⤢] ──────┐
│ …table…                                        │
│ [  disabled  ]        [  disabled  ]           │
└────────────────────────────────────────────────┘

EXPORT COMPLETE
┌─ Extracted Rates ──── ✓ Approved  [⤢] ────────┐
│ …table…  (still visible, still filterable)     │
│                    [↓ Download LifePRO CSV]    │
└────────────────────────────────────────────────┘
```

Phase timeline: **Export** dot turns green. All 5 dots green.

```
[Agent]  Export complete —
         AIG_LifeQ4_2024_rates_age_duration_20260604.csv (247 rows) is ready.
```

The Download CSV button is inside the approval card. The card remains permanently in the chat — the user can scroll back to it and download again at any time.

**Expired download links:** Presigned S3 URLs expire after 24 hours. If the user clicks Download after 24 hours the frontend silently refreshes the URL via `/refresh-download-url` and starts the download. No extra button needed.

---

## 10. Post-Export Re-work

After export, the session stays live. If the user reviews the CSV and finds a problem they type a correction in chat:

```
[You]   The rates for age 40 look wrong — can you re-extract with smoker status separated?
```

The agent re-runs extraction with that feedback. A new approval card appears. The previous approved card stays in the chat as a permanent record. The correction cycle counter increments.

The session only truly ends when the user starts a new session or the `rejection_count` cap (5) is reached.

---

## 11. Plan Reuse — Same Plan, Different Sheet

After a successful extraction the user can apply the same plan to another sheet in the same file.

### Case A — Identical columns

User types: *"apply same plan to Sheet 2"* or *"use this plan for product 2"*

One quick confirmation card appears — no clarification loop, no LLM plan pass:

```
┌─ Apply plan to Sheet 2? ──────────────────────────┐
│ I'll use the same column mappings and schema.     │
│                                                   │
│ Rate ID:    B0805IB07B    [keep same / change ▾]  │
│ Rate Type:  PR            [keep same / change ▾]  │
│ Sheet:      Sheet 2       (detected from message) │
│                                                   │
│ [Cancel]                  [Apply & Extract →]     │
└───────────────────────────────────────────────────┘
```

User confirms (keeping or changing Rate ID / Rate Type) → backend clones plan, swaps `sheet_name`, updates `rate_id`/`rate_type` if changed → straight to `extraction_node` → new approval card.

**What is cloned:** `column_assignments`, `schema_type`, `extraction_mode`, `matrix_config`, `band`, `uw_class`, `gender`

**What the user can override:** `sheet_name`, `rate_id`, `rate_type`

### Case B — Different columns (partial remapping)

Backend detects column mismatch. Only changed columns are shown:

```
┌─ Column remapping needed · Sheet 7 ───────────────┐
│ These columns don't match the plan.               │
│ Please confirm the new mappings:                  │
│                                                   │
│ ISSUE_AGE   →  age     [confirm / change ▾]       │
│ SEX         →  gender  [confirm / change ▾]       │
│ RATE_VALUE  →  rate    [confirm / change ▾]       │
│                                                   │
│ 4 other columns carried over from original plan.  │
│                                                   │
│ [Cancel]              [Apply & Extract →]         │
└───────────────────────────────────────────────────┘
```

User confirms only the changed mappings → backend merges with carried-over mappings → straight to `extraction_node` → new approval card.

### 10-sheet workflow example

```
[You]    Here are the rate files…
[Agent]  ┌─ XLS · 10 sheets ──┐              ← summary card
[You]    Get COI rates from Sheet 1
         … clarification loop (runs once) …
         … plan confirmed …
         … extraction …
[Agent]  ┌─ Rate Table · Sheet 1 · 180 rows ──┐  ← approve
[You]    Apply same plan to Sheet 2
[Agent]  ┌─ Apply plan to Sheet 2? ──────────┐  ← one card
[Agent]  ┌─ Rate Table · Sheet 2 · 165 rows ──┐  ← approve
[You]    Apply same plan to Sheet 3
         … repeat …
[You]    Apply same plan to Sheet 10
[Agent]  ┌─ Rate Table · Sheet 10 · 172 rows ─┐  ← approve
```

The clarification loop only runs **once** — for Sheet 1. All subsequent sheets use one quick card.

---

## 12. Chat Behaviour Throughout

### Chat input placeholder (changes per phase)

| State | Placeholder |
|-------|-------------|
| No documents yet | "Upload a rate card (PDF/Excel) to get started, or ask what I can do…" |
| `clarifyQuestions` active | "Type your answer or use the card above…" |
| `confirmExtractionPlan` active | "Type a correction or confirm using the card…" |
| `approveAndExport` active | "Type 'approve' to export, or ask me about the extracted rates…" |
| Pipeline running | "Processing… ask me anything about the extraction" |
| After export | "Extraction complete. Ask me about the results or start a new session." |

### Chat as universal interrupt resolver

When a HITL interrupt is active, the user can type in the chat instead of using the card. Both produce the same outcome:

- Type *"the rate type is DB not PR"* while `confirmExtractionPlan` is active → resolves as `{action: "corrections", text: "..."}`
- Type *"approve"* while `approveAndExport` is active → resolves as `{action: "approved"}`
- Type *"reject — wrong smoker filter"* while `approveAndExport` is active → resolves as `{action: "rejected", feedback: "..."}`

### Conversation milestones (permanent, never removed)

All of the following stay in the chat thread forever once rendered, in chronological order:

1. Summary card(s) — one per uploaded file
2. Agent Steps panel — parse steps (collapsed when done)
3. Agent Steps panel — plan steps (collapsed when done)
4. Clarification card(s) — each round collapses to a submitted chip
5. Extraction Plan card — stays after confirmation (superseded if corrections made)
6. Agent Steps panel — extraction steps (collapsed when done)
7. Tool result block — `extract_rates` summary
8. Rate Table / Approval card — stays after approval, status badge updates in place

---

## 13. Model Selector

Dropdown in the input bar. Two options:

| Option | Model ID | Default |
|--------|----------|---------|
| Claude Haiku 4.5 | `anthropic.claude-haiku-4-5-20251001` | ✅ |
| Claude Sonnet 4.6 | `anthropic.claude-sonnet-4-6` | No |

- Default is **Haiku 4.5** — faster and cheaper for most extractions
- User can switch at any point mid-session
- New model takes effect on the next LLM call — in-flight calls complete on the old model
- Selected model is sent to the backend with every message and stored in `AgentState.model_id`
- Backend falls back to config default if `model_id` is absent from state

---

## 14. Session Persistence

Sessions are stored in **PostgreSQL via LangGraph `AsyncPostgresSaver`**. There is no expiry or TTL.

**What persists:**
- Full `AgentState` — phase, extraction plan, CIR document, clarification answers, correction count
- Full message thread — all chat messages including tool call cards
- HITL interrupt state — if the graph was paused at a clarification card when the user left, it resumes there on return

**Reconnect behaviour:**
- User closes browser mid-session and returns later → same session URL → full state restored
- HITL interrupt that was waiting resumes exactly where it left off
- All milestone cards re-appear in the chat thread (they are messages, not state)
- Presigned S3 download URL expires after 24 hours → frontend silently refreshes on click

**Fallback:** If `DATABASE_URL` is not set, `MemorySaver` is used — sessions are lost on server restart.

---

## 15. Conversation Milestones — General Rules

1. **Never removed** — once a card appears in chat it stays forever
2. **Never move** — cards are anchored to the message turn that produced them, not to "last message"
3. **Superseded cards** — when a correction cycle produces a new version of a card (plan card, approval card), the old card's action buttons are disabled but the card itself remains visible
4. **Scroll** — the chat always auto-scrolls smoothly to the bottom when a new message or card is added
5. **Reconnect** — cards survive page refresh because they are real chat messages, not floating state
6. **Shimmer** — any step that is `running` shows a shimmer animation on its label text (Framer Motion, sweeping gradient, infinite loop). `done` shows a green checkmark. `error` shows a red X icon.
