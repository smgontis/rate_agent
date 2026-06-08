# Domain Context
_Maintained during design sessions. Last updated: 2026-06-04_

## Glossary

### Chat-as-Assistant
The role of the chat panel in this application. The pipeline (upload → plan → extract → export) is the primary flow, driven by HITL cards. The chat is a **companion input surface** — it answers questions, accepts corrections, and resolves HITL interrupts at any stage. It does NOT control the pipeline; it communicates with it.

Contrast with: "Chat as Command Center" (rejected — would require rewriting the graph topology).

### HITL Interrupt
A point in the LangGraph pipeline where execution pauses and waits for user input via `copilotkit_interrupt()`. There are four interrupt stages:

| Stage | Action name | What the card asks |
|-------|-------------|-------------------|
| After ingest | `askExtractionPreferences` | Rate type, gender, scope |
| After preferences | `clarifyQuestions` | Ambiguous format questions |
| After plan generation | `confirmExtractionPlan` | Approve or correct the plan |
| After extraction | `approveAndExport` | Approve or reject the rate table |

### Interrupt Resolution via Chat
When the graph is paused at a HITL interrupt, a chat message from the user **resolves that interrupt** rather than being answered conversationally. The chat is the universal input surface — the user never has to use the card if they type in chat.

Resolution mapping:
- `confirmExtractionPlan` + free text → `{action: "corrections", text: <message>}`
- `approveAndExport` + "approve"/"yes"/"confirm"/"looks good" → `{action: "approved"}`
- `approveAndExport` + "reject"/"cancel"/"wrong" → `{action: "rejected"}`
- `clarifyQuestions` + free text → `{answers: {"0": <message>}}`
- `askExtractionPreferences` + free text → parsed preferences

### Schema-Driven Clarification Loop

The plan generation node asks clarifying questions dynamically — there are no hardcoded questions. The LLM reads the document, determines the output schema (e.g. `AGE_DURATION`), identifies which required fields it cannot resolve from the file, and generates questions only for those fields. Questions continue across multiple rounds (one card per round) until all required fields are resolved.

**Schema detection is the first question.** Before the LLM can know which fields to ask about, it must determine which output schema applies. If the LLM cannot confidently detect the schema from the document, it asks the user first. Schema detection is subject to the same confirmation/resolution rule as every other field.

**Required fields per schema:**

| Schema | Required fields |
|--------|----------------|
| `AGE_DURATION` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Duration, Rate |
| `ATTAINED_AGE` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Rate |
| `DECLARED_INTEREST` | Rate ID, Rate Type, Rule, Effective Date, Start Date, Declared Rate, Investment Code, Rate Duration Period Code, Duration, Multiplier |

**Per-field resolution rule (applies to every field including schema type):**

- LLM confident it found the value in the document → ask a **Confirmation Question**: "I plan to use X — does that look right or do you have a suggestion?"
- LLM cannot determine the value from the document → ask a **Resolution Question**: "I couldn't determine [field] — what value should I use?"

The user always sees the LLM's proposed value pre-filled (for confirmation questions). They can accept it or type any value they want instead. The loop stops when **both** conditions are true for every table:
1. `needs_clarification = False` — LLM judges all required fields resolved
2. `confidence >= 0.90` — LLM's confidence score meets the threshold

If the LLM sets `needs_clarification=False` but confidence is below 0.90, another clarification round fires. The backend enforces this gate — the LLM cannot skip it by omitting the flag.

**No fast-path patch:** After answers come back, the backend always runs a full LLM pass. The hardcoded `_CLARIFICATION_FIELD_MAP` shortcut has been removed — it assumed fixed question ordering which is incompatible with dynamic question generation.

**Mandatory Round 1 fields (backend-enforced, not prompt-suggested):** `rate_id` and `rate_type` must always appear as resolution questions in the first clarification card, every session, no exceptions. The backend injects them into the question list before firing `plan_clarification_hitl_node` if the LLM omitted them. Rationale: `rate_id` must never be inferred (SKILL.md); `rate_type` is a business segment code owned by the actuary — the document never contains it.

**Skip button behaviour:** The "Skip — use defaults" button is disabled until all mandatory fields (`rate_id`, `rate_type`) have a value entered. Optional fields (notes, band, uw_class when readable from file) can be skipped. The Submit button is similarly disabled until mandatory fields are filled. Mandatory fields are marked visually in the card (e.g. asterisk or required label).

### Clarification Question Object

Each question the LLM sends to the frontend carries:

```
question_id    — string index ("0", "1", …)
field          — which CIR field this resolves (e.g. "rate_id", "gender")
question_type  — "confirmation" | "resolution"
question       — the human-readable question text
proposed_value — the LLM's inferred value (only present for confirmation questions)
options        — optional list of pill button labels for known-value fields
context        — optional hint shown below the question
```

The frontend renders **confirmation** questions with the proposed value pre-selected. The user clicks "Looks good" or types a different value. **Resolution** questions render as blank input or option pills.

### Extraction Table Processing

Tables in the extraction plan are processed **sequentially** — one table at a time. Parallel extraction is deferred.

### Rejection Cycles

The user can reject the rate table multiple times. Each rejection captures feedback text, routes back to `extraction_node` with the feedback as context, and produces a new approval card. The prior approval card becomes a permanent superseded milestone in the chat thread.

**Two separate counters in `AgentState`:**

| Counter | Cap | When incremented | At cap |
|---------|-----|-----------------|--------|
| `plan_correction_count` | 5 | Each plan correction cycle (chat correction or edit answers) | Routes to `start_over_node` |
| `rejection_count` | 5 | Each rate table rejection + re-extraction (including post-export re-work) | Routes to `start_over_node` |

The counters are independent — a user who uses all 5 plan corrections still gets 5 rejection cycles, and vice versa.

### Rate Type vs Schema Type

These are two different fields on every `TablePlanEntry`. They must never be merged or confused.

| Field | What it means | Who supplies it | Examples |
|-------|--------------|-----------------|---------|
| `rate_type` | Segment code — what kind of rate this is in the LifePRO business domain | Always the user (actuary). Never inferred. | `PR` (Premium Rates), `DB` (Death Benefits), `CV` (Cash Values), `DI` (Declared Interest), `CM` (Commission) |
| `schema_type` | Output table shape — which CIR schema and CSV column layout to use | LLM detects from document structure; asks user if ambiguous | `age_duration`, `attained_age`, `declared_interest` |

Getting `schema_type` wrong changes which fields are required and which columns appear in the export. Getting `rate_type` wrong mislabels the exported rates in LifePRO. Both are required. Both go through the clarification loop.

**Prior bug:** The extract node (`extract.py` line 169) derived `schema_type` by parsing the `rate_type` string — if `rate_type` was `"PR"` it silently fell back to `AGE_DURATION`. This is removed when `schema_type` becomes its own explicit field on `TablePlanEntry`.

### Conversation Milestones

Certain cards are permanent milestones — once rendered in the chat thread they never disappear regardless of what phase the agent moves to next. The user can scroll back up to read them at any time.

Permanent milestones (in order of appearance):
1. Summary card(s) — appear after ingest, one per file
2. AgentStepsPanel — parse steps, then plan steps (each phase resets, but the completed panel stays in thread)
3. Clarification card(s) — each round stays as a collapsed submitted chip
4. Extraction Plan card — stays after confirmation
5. Tool result block — stays after extraction
6. Rate Table / Approval card — stays after approval

**Auto-scroll:** The chat scrolls smoothly to the bottom whenever a new message, card, or milestone is added.

### Agent Steps (Task component)

Live tool-call steps shown while the agent is working. Follows the ai-sdk.dev Task component pattern: collapsible header with title + "N of M steps" counter, each step is a row with a status icon (pending / in-progress / completed / error). Defaults open while running, can be collapsed when done.

**Step label rendering by status:**
- `running` → label text renders with a shimmer animation (sweeping gradient, ai-sdk.dev Shimmer component pattern, Framer Motion infinite loop)
- `done` → static label text + green checkmark icon
- `error` → static label text + red X icon

One step list per phase — reset to `[]` at the start of `ingest_node`, `plan_generation_node`, and `extraction_node`. Steps from a prior phase are never shown alongside a later phase's steps.

Renders **inside the chat thread** attached to the current agent turn — not below the prompt input, not as a global overlay.

### Tool Result Block (Tool component)

Shown after extraction completes, before the approval card. Follows the ai-sdk.dev Tool component pattern: collapsible header showing tool name (`extract_rates`) + status badge (Pending → Running → Completed). Auto-opens when completed. Expands to show key-value output: `status`, `tables`, rows per table, `total_rows`, `duration_ms`.

Both the Task and Tool components are **permanent milestones** in the chat thread — they never disappear once rendered.

### Card header by question type:
- Card contains only confirmation questions → header reads **"Confirm my plan"**
- Card contains any resolution questions → header reads **"Clarification needed"**

### Model Selector

The session page shows a model dropdown with two options. The selected model is passed to the backend and used for all LLM calls in that session.

| Option | Model ID | Default |
|--------|----------|---------|
| Claude Haiku 4.5 | `anthropic.claude-haiku-4-5-20251001` | ✅ Yes |
| Claude Sonnet 4.6 | `anthropic.claude-sonnet-4-6` | No |

**Wiring:** `AgentState` gains a `model_id: str` field. The frontend sets it from the dropdown selection when the session starts. Every LLM call (`plan_generation_node`, `chat_node`, reviewers) reads `state.model_id` and falls back to `app_config.bedrock_model_id` if absent. The backend config default changes from Sonnet to Haiku to match.

**Scope:** User can switch model at any point mid-session. The new model takes effect on the next LLM call — in-flight calls complete on the old model. The dropdown stays enabled throughout the session. `model_id` is written to state on every message send, not just at session start.

### Summary Cards

One card per uploaded file. Appear inside the chat conversation flow — between the user's upload message and the agent's "Documents are ready" reply. They scroll with the conversation like any other message.

**Card content per file:**
- File name + type badge (PDF red / XLS green)
- For PDF: page count, table count, per-table location (page), dimensions (rows × cols), column headers
- For Excel: sheet count, sheet name chips, per-table sheet name, dimensions, column headers

**Rendering mechanism:** `ingest_node` emits each card once via `copilotkit_emit_tool_call` — this places it permanently in the chat message thread. The `render_summary_card` state key is removed. No `copilotkit_emit_state` call can wipe a card once it is in the message thread.

**State shape:** `render_summary_card` removed from `AgentState` entirely. Cards live only in the chat message thread. The `summaryRef` sticky ref in `useRateSession` is removed for summary cards.

### Active Interrupt
The interrupt currently blocking the pipeline. Stored in frontend state (derived from `useInterrupt` hook). Drives the dynamic placeholder text and chat submit interception logic.

### Dynamic Placeholder
The chat input placeholder changes based on the active interrupt to tell the user what they can type:
- No interrupt, no documents: "Upload a rate card (PDF/Excel) to get started, or ask what I can do…"
- `askExtractionPreferences`: "Type your preferences (e.g. 'female rates only, term life') or use the card above…"
- `clarifyQuestions`: "Type your answer or use the card above…"
- `confirmExtractionPlan`: "Type a correction (e.g. 'change rate type to age-duration') or confirm using the card…"
- `approveAndExport`: "Type 'approve' to export, or ask me about the extracted rates…"
- Pipeline running (no interrupt): "Processing… ask me anything about the extraction"
- After export: "Extraction complete. Ask me about the results or start a new session."

### Chat Submit Interception
Frontend logic that intercepts the chat submit event. If an `activeInterrupt` exists, the message is routed to `resolve()` instead of being sent as a normal chat message. Implemented in the session page component alongside `useInterrupt`.

### In-Thread Card
A UI card that renders **inside the chat scroll** as part of the conversation history — not above or below it. All pipeline cards (SummaryCard, ExtractionPlanCard, RateTable) are in-thread cards.

### Active Card
A card whose action buttons (Confirm, Approve, Reject) are **enabled** because the corresponding interrupt is currently live. There is at most one active card of each type at any time.

### Superseded Card
A previous version of a card that is still visible in chat history but has **disabled buttons**. Created when a correction cycle produces a new card version. Users can read superseded cards but cannot interact with them.

### Correction Cycle
When a user sends a correction (via chat or Reject) that causes the agent to regenerate a plan or re-extract a table. Each cycle appends a new Active Card to the chat. The previous card becomes Superseded.

### Card–Interrupt Binding
`ExtractionPlanCard` is active only while the `confirmExtractionPlan` interrupt is live. `RateTable` is active only while the `approveAndExport` interrupt is live. The interrupt being resolved (by any means) is what makes a card Superseded — not internal component state.

### Single Input Surface
One input box in the session page. `InterruptAwareInput` is slotted into `CopilotChat` as its `input` slot — replacing the built-in input entirely. CopilotKit passes attachment props to it automatically. No second input exists.

### Extraction Plan Description
A plain-language markdown string generated by the backend LLM explaining what it is about to extract — which columns map to which fields, what default values it will use, what the user's clarification answers resolved. Stored in `render_extraction_plan.plan_description`. The frontend renders it as markdown. The LLM generates it because it has full context (user answers, column mappings, confidence reasoning) that the frontend does not.

Contrast with: column mapping grid (rejected — too technical, not readable).

### Plan Card Fullscreen
A modal that shows the same `plan_description` markdown in a larger window. No filter bar, no tabs, no scrollable table — just more space to read the plan. Same content as the compact card, bigger viewport.

### Structured Clarification Question
A question sent by the backend `ask_clarifying_questions` tool as a structured object — not a plain string. Shape: `{ question_id, question, options?, context?, table_id? }`. `options` is an optional list of pill button labels. When present, the card renders pill buttons. When absent, it renders a plain text input.

### Plan Correction Entry Points

A user can correct the extraction plan in two ways after the Plan Confirmation Card appears:

**Entry point 1 — Chat input (existing)**
User types a free-text correction in the chat: *"Change band to 2 and UW class to N"*. The chat submit interception resolves the `confirmExtractionPlan` interrupt as `{action: "corrections", text: <message>}`. `plan_generation_node` re-runs with the correction text. A new Plan Confirmation Card appears. The old card becomes Superseded.

**Entry point 2 — Edit answers button on Plan Card (new)**
The Plan Confirmation Card shows the resolved clarification answers. An "Edit answers" button opens a new Clarification Card pre-populated with **all previously submitted values** — every field, regardless of whether it came from a confirmation or resolution question. The user changes only what they want and leaves the rest untouched. Submits → same outcome as Entry point 1. This resolves the interrupt the same way as Entry point 1 — `plan_generation_node` re-runs with the updated answers. A new Plan Confirmation Card appears.

Both entry points produce the same backend outcome — `plan_generation_node` re-runs. The difference is input surface only.

### Rate Table (Approval Card)

The rate table renders **inside the chat thread** as part of the conversation — it is a permanent milestone. It appears after extraction completes, before the approve/reject footer.

**Column display — schema columns only:**
Internal fields (`provenance_id`, `schema_type`, `validation_flags`) are never shown. Only the columns defined by the detected schema are displayed:

| Schema | Columns shown |
|--------|--------------|
| `AGE_DURATION` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Duration, Rate |
| `ATTAINED_AGE` | Rate ID, Rate Type, Age, Gender, Band, UW Class, Rate |
| `DECLARED_INTEREST` | Rate ID, Rate Type, Rule, Effective Date, Start Date, Declared Rate, Investment Code, Rate Duration Period Code, Duration, Multiplier |

**Per-column filters** — shown above the table, one filter control per column:
- Categorical columns (Gender, UW Class, Band, Rate Type) → dropdown with distinct values + "(All)"
- Numeric columns (Age, Duration, Rate, Declared Rate) → min/max range inputs

**Pagination** — 100 rows per page. "Page N of M (X rows)" shown in table footer. Prev/Next controls.

**Scrollable** — both horizontal and vertical within the table's bounded region. Table has a `max-height` so it never pushes the approve/reject footer off screen.

**Fullscreen mode** — expand button opens a modal with the full table, same filter bar, same pagination, same schema-only columns. Modal closes on Escape or × button.

**Multi-table** — when the plan has multiple tables (T001, T002…), tabs appear above the filter bar. Each tab shows its row count badge. Switching tabs resets filters and pagination.

**Approval state transitions — the card updates in place:**

| State | Header badge | Footer |
|-------|-------------|--------|
| Waiting for user | `● Pending Review` (orange) | [Reject] [Approve & Export →] |
| Approved, export running | `● Exporting…` (blue pulse) | buttons disabled |
| Export complete | `✓ Approved` (green) | [↓ Download LifePRO CSV] |
| Rejected | `✕ Rejected` (red) | "Re-extraction requested" — buttons replaced |

The card is a permanent milestone. After approval the Reject button disappears and is replaced by the Download CSV button. The table and filters remain visible so the user can verify what they exported.

### Plan Reuse

After a plan is confirmed and extraction succeeds, the user can apply the same plan to another sheet in the same file by typing in chat — e.g. "apply same plan to Sheet 2" or "use this plan for product 2".

**Applies when:** Same file, identical column structure, different sheet, different data values.

**Flow:**
1. User types the reuse request in chat
2. Backend recognises the intent (sheet name in message, existing confirmed plan present)
3. One quick confirmation card appears — not a full clarification loop:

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

4. User confirms (keeping or changing Rate ID / Rate Type)
5. Backend clones the existing plan, swaps `sheet_name`, updates `rate_id` and `rate_type` if changed
6. Runs straight to `extraction_node` — no LLM plan generation pass, no clarification loop
7. New approval card appears with the new sheet's data
8. Prior approval card (from Sheet 1) remains as a permanent milestone in the chat

**What is cloned:** `column_assignments`, `schema_type`, `extraction_mode`, `matrix_config`, `band`, `uw_class`, `gender` — everything except `sheet_name`, `rate_id`, `rate_type` which the user can override.

**When columns differ (partial remapping):**
If the target sheet has different column names from the original plan, the backend detects the mismatch and shows only the changed mappings to the user — not a full clarification loop.

Flow:
1. Backend compares target sheet columns against `column_assignments` in the existing plan
2. Columns that match carry over silently — no questions asked
3. Only the mismatched columns are shown in a small remapping card:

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

4. User confirms or corrects only the changed mappings
5. Backend merges confirmed remappings with carried-over mappings → new plan
6. Runs straight to `extraction_node` — no LLM plan generation pass
7. New approval card appears with the new sheet's data

### Post-Export Re-work

After a session reaches the `exported` state and the user downloads the CSV, the session remains live. If the user finds a problem they can type a correction in chat — the agent re-runs extraction with the feedback, a new approval card appears, and a new CSV is generated.

Re-work uses the same rejection cycle counter (`correction_count`). The combined total of plan corrections + rejection cycles + post-export re-work cycles is capped at 5. When the cap is hit the session routes to `start_over_node`.

The session only becomes read-only when the user explicitly starts a new session or the correction cap is reached. There is no forced end-state after export.

### Rejection Entry Points
A user can reject the rate table in two ways: (1) click Reject on the card, type in the card's textarea, click "Send feedback"; (2) type directly in the chat input. Both call `resolve({ action: "rejected", feedback: text })`. Same outcome, two entry points.
