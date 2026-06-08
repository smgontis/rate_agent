---
title: "feat: Pipeline UX, Agent-Native Gaps, and MCP/Skill Wiring Hardening"
type: feat
status: active
date: 2026-05-05
---

# feat: Pipeline UX, Agent-Native Gaps, and MCP/Skill Wiring Hardening

## Overview

This plan consolidates every gap identified across three threads of analysis:

1. **Pipeline Status Report** — MCP server wiring, Bedrock binding, skill-file access, and upload-to-download flow correctness found in the architecture audit.
2. **Chat Panel UX** — After upload, the user sees a blank screen because the agent never auto-starts, and the HITL confirmation card shows only table IDs rather than the rich summary the user expects (document name, detected tables/columns, extraction type question).
3. **Agent-Native Architecture Gaps** — render tools (`renderSummaryCard`, `renderExtractionPlan`) exist on the frontend but are never wired into the backend tool list; the extract node bypasses the LLM for MCP calls; `CONTEXT.md` is empty; skill files are duplicated between `rate-extraction-skill/` and `backend/src/skills/` with no single source of truth; and `skill_reviewer.py` uses raw `os.environ` instead of the centralized config.

The result of this plan is a pipeline that auto-starts on upload, shows the user a meaningful document + table summary before the HITL gate, has all render tools reachable by the LLM, and eliminates the silent wiring gaps that make the system hard to reason about.

## Problem Frame

The agent is architecturally complete (ingest → plan → confirm → extract → approve → export is wired end-to-end) but has four classes of problems that prevent it from behaving the way the design intends:

- **Blank screen on upload**: `_bootstrap_agent` seeds the checkpoint but nothing triggers the pipeline; the user must type a message to start it.
- **Thin HITL confirmation UX**: The `confirmExtractionPlan` interrupt shows table IDs and rate-type badges but not the information the user needs to make a meaningful confirmation decision — document name, column mappings, detected format, confidence score.
- **Render tools disconnected from LLM**: `renderSummaryCard` and `renderExtractionPlan` are registered with `useRenderTool` on the frontend but the backend never defines or offers these tools to the LLM, so it never calls them.
- **Silent wiring gaps**: extract node bypasses LLM for MCP calls; `CONTEXT.md` is empty; skill files live in two directories; `skill_reviewer.py` bypasses config.

## Requirements Trace

- R1. After a successful upload, the pipeline starts automatically without requiring a user message.
- R2. The first thing the user sees in the chat panel is a summary card: uploaded document name, page/table count, detected rate types, confidence score.
- R3. The ExtractionPlanCard renders in the chat showing column mappings per table before the HITL gate fires.
- R4. The HITL confirmation card presents a natural-language question ("I detected Age/Duration rates across N tables — proceed with extraction?") alongside a Confirm button and a corrections input.
- R5. `renderSummaryCard` and `renderExtractionPlan` are backend tools the LLM can call during plan generation.
- R6. The extract node either passes MCP tools to the LLM or is documented as intentionally node-driven with a clear rationale.
- R7. `CONTEXT.md` is populated with the session-learning format so the memory reviewer can write to it.
- R8. Skill files have a single authoritative source; `rate-extraction-skill/` is clearly a workspace/docs area, not runtime.
- R9. All Bedrock initialization uses `config.bedrock_model_id`, not raw `os.environ`.

## Scope Boundaries

- This plan does not rewrite the LangGraph graph topology.
- This plan does not change the extraction logic or CIR data model.
- This plan does not add new rate format skills.
- Eval case expansion for missing formats (CFO C100, B100, GLWB, etc.) is deferred to a separate task.
- Skill guard regex hardening is deferred to a separate task.

### Deferred to Separate Tasks

- Expand `evals/evals.json` beyond CFO A100 and HVWL CV: future skill-quality iteration.
- Skill guard semantic validation (beyond regex patterns): separate hardening task.
- Skill versioning / git-based rollback for approved patches: future Phase 3 work.

## Context & Research

### Relevant Code and Patterns

- Auto-start trigger point: `frontend/src/components/FileUpload.tsx:78-82` (post-upload-complete fetch)
- Bootstrap function: `backend/main.py:149-160`
- Plan generation tool list: `backend/src/agent/nodes/plan.py:297-308`
- Plan system prompt: `backend/src/agent/nodes/plan.py:92-142`
- HITL confirmation interrupt render: `frontend/src/hooks/useAgentActions.tsx:48-98`
- Frontend render tool registrations: `frontend/src/components/SummaryCard.tsx`, `frontend/src/components/ExtractionPlanCard.tsx`
- Extract node MCP calls: `backend/src/agent/nodes/extract.py:82-115`
- CONTEXT.md: `backend/src/skills/CONTEXT.md`
- Runtime skill directory: `backend/src/skills/references/`
- Workspace skill directory: `rate-extraction-skill/` (project root)
- Bedrock config centralization: `backend/src/config.py:27-28`
- Divergent Bedrock init: `backend/src/agent/reviewers/skill_reviewer.py:106`

### Existing Patterns to Follow

- Render tools are registered with `useRenderTool` in frontend components (see `SummaryCard.tsx`, `ExtractionPlanCard.tsx`) — backend counterpart tools must match the same schema.
- Agent tools are appended to `agent_tools` list in `plan.py:297-308` and injected via `llm.bind_tools(all_tools)`.
- `ChatBedrockConverse` is always initialized from `app_config.bedrock_model_id` and `app_config.aws_default_region` in all nodes except `skill_reviewer.py`.
- `copilotkit_emit_state` pattern for streaming phase updates is used consistently in plan, ingest, and extract nodes.

## Key Technical Decisions

- **Auto-start message content**: Send `"__autostart__"` (or a locale-neutral sentinel string) so `chat_node` can detect it and route to ingest without treating it as a real user message in the conversation history. Alternative is sending a natural-language string like `"Start extraction"` — simpler but leaks into chat history. Decision: use a natural-language string that the agent will interpret gracefully, since CopilotKit chat history is shown to the user anyway and a blank sentinel looks broken.
- **Render tools as backend LangChain tools**: `renderSummaryCard` and `renderExtractionPlan` need to be defined as `@tool`-decorated functions in a new `backend/src/agent/tools/render_tools.py` file so the LLM can call them via `bind_tools`. Their implementations emit state via `copilotkit_emit_state` so the frontend receives the data through the AG-UI stream. The frontend `useRenderTool` hooks then pick up the state and render the cards.
- **Extract node LLM vs. node-driven MCP**: The extract node intentionally drives MCP calls from Python code (not the LLM) because column assignments from the plan are deterministic — there is nothing for the LLM to decide. The node reads `plan.tables[].column_assignments` and maps rows mechanically. This is correct behavior and should be documented with a comment in the node, not changed.
- **CONTEXT.md format**: Seed with a minimal template that the memory reviewer can append to. Format matches what `load_context()` in `skill_tools.py` already reads.
- **Single source of truth for skills**: `backend/src/skills/` is runtime. `rate-extraction-skill/` is the development workspace (evals, iteration logs). Add a `README.md` to `rate-extraction-skill/` making this explicit, and a note at the top of the runtime `SKILL.md` pointing to the workspace directory.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

### Auto-Start + Rich Summary Flow

```
FileUpload.tsx
  POST /api/upload-complete
    ← { status: "ok" }
  appendMessage({ role: "user", content: "Start extraction" })   ← NEW

  AG-UI stream opens → chat_node → ingest_node (parses doc)
    → plan_generation_node
        LLM calls: renderSummaryCard(doc_name, page_count, table_count, rate_types, confidence)
          ← copilotkit_emit_state → SummaryCard renders in chat   ← NEW
        LLM calls: renderExtractionPlan(tables with column_mappings)
          ← copilotkit_emit_state → ExtractionPlanCard renders in chat   ← NEW (wired)
        LLM calls: copilotkit_interrupt(confirmExtractionPlan)
          ← HITL card: enriched with column summary + question   ← IMPROVED
```

### Render Tool Data Flow

```
backend/src/agent/tools/render_tools.py   ← NEW
  @tool renderSummaryCard(...)
    → copilotkit_emit_state(config, {"render_summary_card": {...}})

  @tool renderExtractionPlan(...)
    → copilotkit_emit_state(config, {"render_extraction_plan": {...}})

plan.py agent_tools list
  + renderSummaryCard
  + renderExtractionPlan

frontend SummaryCard.tsx / ExtractionPlanCard.tsx
  useRenderTool("renderSummaryCard") → reads state key "render_summary_card"
  useRenderTool("renderExtractionPlan") → reads state key "render_extraction_plan"
```

## Implementation Units

- [ ] **Unit 1: Auto-start the pipeline after upload**

**Goal:** After `upload-complete` succeeds, the frontend sends a synthetic "Start extraction" message via CopilotKit so the pipeline begins without user input.

**Requirements:** R1

**Dependencies:** None

**Files:**
- Modify: `frontend/src/components/FileUpload.tsx`
- Modify: `frontend/src/app/api/upload-complete/route.ts` (if needed for response shape)

**Approach:**
- In `FileUpload.tsx`, after the `/api/upload-complete` fetch returns `{ status: "ok" }`, call the CopilotKit `appendMessage` hook (or equivalent v2 API) to send `{ role: "user", content: "Start extraction" }` to the agent.
- The message goes through the normal CopilotKit channel and provides the AG-UI streaming context required by `copilotkit_interrupt`.
- `chat_node` already routes `s3_keys present + documents empty` to `ingest_node` regardless of message content, so no backend change is needed.
- If CopilotKit v2 does not expose `appendMessage` in `FileUpload.tsx` scope (component is outside the session provider), the trigger must be lifted to the session page — emit a custom DOM event from `FileUpload`, catch it in `ChatPanel`, and call `appendMessage` there.

**Patterns to follow:**
- `frontend/src/hooks/useAgentActions.tsx` for CopilotKit v2 hook usage patterns.
- `frontend/src/app/session/[id]/page.tsx:109-216` for `ChatPanel` structure.

**Test scenarios:**
- Happy path: Upload a file, receive upload-complete success → `chat_node` receives a message and `ingest_node` runs, phase changes to `parsing` in the timeline.
- Edge case: Upload-complete returns an error → no auto-start message is sent, error banner shows.
- Edge case: User is on the session page with an already-processed session (phase = `exported`) → auto-start must not re-trigger.

**Verification:**
- After uploading a file, the phase timeline advances to "Parse" without the user typing anything.
- The chat panel shows the agent working (spinner / "Agent is working…") immediately after upload.

---

- [ ] **Unit 2: Define `renderSummaryCard` and `renderExtractionPlan` as backend tools**

**Goal:** Create backend LangChain tool definitions that the LLM can call during plan generation to push rich summary and plan data to the frontend via the AG-UI state stream.

**Requirements:** R2, R3, R5

**Dependencies:** None

**Files:**
- Create: `backend/src/agent/tools/render_tools.py`

**Approach:**
- Define two `@tool`-decorated async functions: `render_summary_card` and `render_extraction_plan`.
- Each function accepts the parameters matching the Zod schemas already defined on the frontend (`SummaryCardSchema` and `ExtractionPlanSchema`).
- Each function calls `copilotkit_emit_state` with a state key that the frontend `useRenderTool` hook reads. The key must match what the frontend expects — check `SummaryCard.tsx` and `ExtractionPlanCard.tsx` for the tool name strings (`renderSummaryCard`, `renderExtractionPlan`).
- The functions return a confirmation string so the LLM knows the call succeeded.
- These tools require the `RunnableConfig` to be passed so `copilotkit_emit_state` can stream. Use the LangChain `InjectedToolCallId` / config injection pattern consistent with the rest of the codebase, or pass config as a parameter in the tool dispatch loop in `plan.py`.

**Patterns to follow:**
- `backend/src/agent/tools/agent_tools.py` for `@tool` decoration pattern.
- `backend/src/agent/nodes/plan.py:353` for `copilotkit_emit_state` usage inside the tool dispatch loop.

**Test scenarios:**
- Happy path: LLM calls `renderSummaryCard` with valid params → state is emitted, tool returns success string, LLM continues.
- Happy path: LLM calls `renderExtractionPlan` with a `tables` array → state is emitted per table.
- Edge case: Tool called with missing optional fields → function handles gracefully, does not raise.

**Verification:**
- `render_tools.py` imports without error.
- Both tools appear in the agent's tool list when logged during plan generation.

---

- [ ] **Unit 3: Wire render tools into the plan generation tool list and system prompt**

**Goal:** Add `render_summary_card` and `render_extraction_plan` to the tools the LLM has access to during plan generation, and instruct the LLM when and how to call them.

**Requirements:** R2, R3, R5

**Dependencies:** Unit 2

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`

**Approach:**
- Import the two new tools from `render_tools.py`.
- Append them to `agent_tools` in `_run_plan_generation` (lines 297-308).
- Add handling in the tool dispatch loop (lines 360-390) for these two tools — they require `runnable_config` to be forwarded, so they cannot be called via `.ainvoke(tool_args)` alone. Forward the config similarly to how `copilotkit_interrupt` is already called inline.
- Extend `SYSTEM_PROMPT` with a section instructing the LLM to call `render_summary_card` after reading the document (before plan output), and `render_extraction_plan` after assembling the column assignments (before firing the HITL interrupt).

**Patterns to follow:**
- `backend/src/agent/nodes/plan.py:362-390` for the tool dispatch loop.
- `backend/src/agent/nodes/plan.py:92-142` for system prompt extension pattern.

**Test scenarios:**
- Integration: After ingest, the LLM calls `render_summary_card` at least once before emitting the plan.
- Integration: The LLM calls `render_extraction_plan` before `copilotkit_interrupt` fires.
- Edge case: MCP document read fails → LLM still calls `render_summary_card` with partial data rather than skipping it entirely.

**Verification:**
- Backend logs show `render_summary_card` tool call during plan generation.
- Frontend `SummaryCard` renders in the chat panel without user interaction.
- Frontend `ExtractionPlanCard` renders showing column mappings before the confirmation card appears.

---

- [ ] **Unit 4: Enrich the HITL confirmation card**

**Goal:** The `confirmExtractionPlan` interrupt card shows the document name, per-table column mappings, detected format name, confidence score, and a natural-language question — not just table ID badges.

**Requirements:** R4

**Dependencies:** Unit 3 (plan data is richer after render tools are wired)

**Files:**
- Modify: `frontend/src/hooks/useAgentActions.tsx`

**Approach:**
- In `usePlanConfirmation` (lines 48-98), expand the render function to use the full `plan` payload:
  - Show document/file name from `plan.summary_card.source_files`.
  - For each table in `plan.tables`, show: format name, rate type label, and the column → field mapping pairs.
  - Show overall confidence score with the same tier logic as `SummaryCard.tsx` (High/Medium/Low).
  - Add a natural-language question at the top: e.g., "I detected [rate_types] across [N] tables. Would you like me to proceed with extraction?"
- The corrections input and Confirm button remain unchanged.
- If `plan` is null or malformed, fall back to the existing minimal badge display.

**Patterns to follow:**
- `frontend/src/components/ExtractionPlanCard.tsx` for column mapping table rendering.
- `frontend/src/components/SummaryCard.tsx` for confidence tier display logic.
- `frontend/src/hooks/useAgentActions.tsx:48-98` for existing interrupt render structure.

**Test scenarios:**
- Happy path: Plan has 3 tables with column mappings → card shows all 3 with their mappings and a question line.
- Happy path: Confidence < 60 → warning text appears alongside the question.
- Edge case: `plan.tables` is empty → card shows "No tables detected" message, corrections input still available.
- Edge case: `plan` is null → falls back to minimal badge display, no crash.

**Verification:**
- HITL card renders the document name, table column mappings, confidence tier badge, and a question sentence.
- Confirm button resolves with `{ action: "confirmed" }` unchanged.

---

- [ ] **Unit 5: Document extract node's intentional LLM bypass for MCP calls**

**Goal:** Eliminate the architectural ambiguity in `extract.py` by adding a clear comment explaining why MCP tools are called directly by the node code rather than passed to the LLM.

**Requirements:** R6

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`

**Approach:**
- At the top of `_run_extraction` (around line 82), add a concise comment explaining the design decision: extraction is deterministic given `column_assignments` from the plan — the LLM has already made all judgments; the node mechanically applies them to rows via MCP, so there is no inference needed and binding tools to the LLM would be misleading.
- No code change required — documentation only.

**Patterns to follow:**
- Existing sparse comment style in other node files.

**Test scenarios:**
- Test expectation: none — documentation-only change, no behavioral change.

**Verification:**
- Comment is present and accurately describes the design decision.

---

- [ ] **Unit 6: Seed `CONTEXT.md` with the memory reviewer format**

**Goal:** `CONTEXT.md` currently contains only placeholder headers. Seed it with the template format the memory reviewer is expected to append to, so future sessions accumulate learnings correctly.

**Requirements:** R7

**Dependencies:** None

**Files:**
- Modify: `backend/src/skills/CONTEXT.md`

**Approach:**
- Replace the current empty placeholder with a minimal template that:
  - Has a `## Session Learnings` section with an example entry showing the expected format (date, format_name, what was learned, what correction was made).
  - Has a `## Known Format Quirks` section for persistent format-specific notes.
  - Has a `## Pending Drift Alerts` section (populated by the drift reviewer, seeded empty).
- The format must match what `load_context()` in `backend/src/agent/tools/skill_tools.py:59-115` reads and how the memory reviewer in `backend/src/agent/reviewers/` writes to it.

**Patterns to follow:**
- `backend/src/agent/tools/skill_tools.py:59-115` for what `load_context` reads.
- `backend/src/agent/reviewers/` for what the memory reviewer writes.

**Test scenarios:**
- Happy path: `load_context()` called after seeding → returns content with all three sections.
- Edge case: File is empty → `load_context()` returns empty string without error (existing behavior already handles this).

**Verification:**
- `load_context()` returns the seeded template content in a test call.
- Memory reviewer can append to the `## Session Learnings` section without overwriting the template structure.

---

- [ ] **Unit 7: Establish single source of truth for skill files**

**Goal:** Make it unambiguous that `backend/src/skills/` is the runtime directory and `rate-extraction-skill/` is the development workspace, so contributors don't accidentally update the wrong copy.

**Requirements:** R8

**Dependencies:** None

**Files:**
- Create: `rate-extraction-skill/README.md`
- Modify: `backend/src/skills/SKILL.md` (add a one-line header note)

**Approach:**
- Create `rate-extraction-skill/README.md` explaining:
  - This directory is the **development workspace**: evals, iteration benchmarks, and reference drafts live here.
  - The **runtime directory** used by the agent is `backend/src/skills/`. Changes to extraction logic must be made there (or via the skill draft/approve flow through the admin API).
  - The files in `references/` here are source material; the approved versions are in `backend/src/skills/references/`.
- Add a one-line comment at the top of `backend/src/skills/SKILL.md`: `<!-- Runtime skill — edit via skill draft flow or directly here. Development workspace: rate-extraction-skill/ -->`.
- Do not move or delete any files. This is documentation only.

**Patterns to follow:**
- Existing `CLAUDE.md` documentation style for terse, actionable notes.

**Test scenarios:**
- Test expectation: none — documentation-only change.

**Verification:**
- `rate-extraction-skill/README.md` exists and clearly directs contributors to the runtime directory.
- `backend/src/skills/SKILL.md` has the header note.

---

- [ ] **Unit 8: Centralize Bedrock initialization in `skill_reviewer.py`**

**Goal:** Replace raw `os.environ.get()` calls in `skill_reviewer.py` with `config.bedrock_model_id` and `config.aws_default_region` for consistency and validation parity.

**Requirements:** R9

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/reviewers/skill_reviewer.py`

**Approach:**
- Import `from src.config import config` at the top of the file.
- Replace `os.environ.get("BEDROCK_MODEL_ID", ...)` with `config.bedrock_model_id`.
- Replace `os.environ.get("AWS_DEFAULT_REGION", ...)` with `config.aws_default_region`.
- Remove the `os` import if it is no longer used after this change.

**Patterns to follow:**
- `backend/src/agent/nodes/plan.py:328-332` for the centralized Bedrock initialization pattern.

**Test scenarios:**
- Happy path: `skill_reviewer.py` initializes `ChatBedrockConverse` using config values → model ID matches `config.bedrock_model_id`.
- Edge case: `BEDROCK_MODEL_ID` env var not set → Pydantic config raises a validation error at startup rather than silently using a wrong default.

**Verification:**
- `skill_reviewer.py` no longer imports or references `os.environ` for Bedrock config.
- `ChatBedrockConverse` in skill reviewer uses the same model ID as in `plan.py`.

## System-Wide Impact

- **Interaction graph**: Auto-start sends a message through CopilotKit's normal channel, so all existing HITL, streaming, and error-handling code paths remain active. No graph topology changes.
- **Render tool state keys**: The state keys emitted by `render_summary_card` and `render_extraction_plan` must match the tool names expected by `useRenderTool` in the frontend. A mismatch silently drops the render — verify the key names match exactly between frontend and backend.
- **Unchanged invariants**: The LangGraph graph topology (ingest → plan → confirm → extract → approve → export) is not changed. The `ExtractionPlanData` schema is not changed. The CIR document structure is not changed.
- **Error propagation**: If `render_summary_card` fails during plan generation, the LLM should receive an error `ToolMessage` and continue — the render is informational, not gating. Ensure the tool dispatch loop does not re-raise render tool errors.
- **CONTEXT.md write access**: The memory reviewer must have write access to `backend/src/skills/CONTEXT.md`. Confirm the reviewer's file path reference matches the seeded location.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| CopilotKit v2 `appendMessage` API not available in `FileUpload.tsx` scope | Lift auto-start trigger to `ChatPanel` via DOM event; document the pattern |
| Render tool `copilotkit_emit_state` requires `RunnableConfig` not available via `.ainvoke` | Pass config through tool dispatch loop using LangChain config injection pattern; verify before implementing |
| Frontend `useRenderTool` key name mismatch with backend state key | Cross-check tool name strings in both `SummaryCard.tsx` and `render_tools.py` before writing — one character difference causes silent failure |
| HITL card enrichment breaks corrections flow | Keep corrections input and `resolve` call signatures unchanged; only add display elements |
| Auto-start fires on session re-load (user navigates back to an existing session) | Gate the `appendMessage` call on `phase === "ready"` — only fire when the session is freshly bootstrapped, not when resuming an in-progress session |

## Documentation / Operational Notes

- After Unit 7, contributors editing extraction skills should follow the skill draft/approve flow via the admin API (`POST /skill-drafts/{id}/approve`) rather than directly editing `backend/src/skills/references/*.md`.
- `CONTEXT.md` will grow over time as sessions accumulate. The memory reviewer is responsible for keeping it bounded — this plan seeds the format but does not implement trimming.

## Sources & References

- Pipeline audit (this conversation): MCP wiring, Bedrock config, skill access, upload-to-download flow
- Chat panel UX gap analysis (this conversation): blank screen, thin HITL card
- Related code: `backend/src/agent/nodes/plan.py`, `backend/src/agent/nodes/extract.py`, `frontend/src/hooks/useAgentActions.tsx`, `frontend/src/components/SummaryCard.tsx`, `frontend/src/components/ExtractionPlanCard.tsx`
- `backend/main.py:149-160` — `_bootstrap_agent` docstring confirms intentional no-start design
- `backend/src/agent/tools/skill_tools.py:59-115` — `load_context` reads `CONTEXT.md`
- `backend/src/agent/reviewers/skill_reviewer.py:106` — raw `os.environ` Bedrock init
