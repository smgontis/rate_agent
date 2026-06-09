# E2E Bug Fix — Application Running End-to-End Without Bugs

## Objective

Walk the full application flow step by step using the browser , taking
screenshots BEFORE and AFTER every user interaction, analysing what appears on screen
against the design target (`html-preview/05-session-v2.2.html`) and the behaviour spec
(`docs/FLOW-AND-BEHAVIOUR.md`). Every deviation is a bug. Fix each bug using the correct
skill set, then re-screenshot to confirm the fix.

## Original Request

> "test application end to end find bugs by going through the flow — take screenshot,
> analyse before and after, input/output user messages, LLM replies, agent steps and
> their position on screen. When fixing bugs use /copilotkit-debug, /copilotkit-develop,
> /langgraph-fundamentals, /langgraph-human-in-the-loop, /langgraph-persistence"

## Intake Summary

- Input shape: `existing_plan`
- Audience: developer (Gonti Shankararao, LAI-1393)
- Authority: `approved`
- Proof type: `demo`
- Completion proof: Screenshot walkthrough of the full pipeline passes every flow
  checkpoint in FLOW-AND-BEHAVIOUR.md with no visible deviations from
  05-session-v2.2.html. Every bug found is fixed and re-verified with a
  before/after screenshot pair.
- Goal oracle: Sequential screenshots of each phase (Upload → Ingest → Clarification →
  Plan Confirm → Extract → Approve → Export) match the spec layout — correct positions
  for agent steps, user messages, LLM replies, HITL cards, rate table inside chat
  scroll, and all buttons/badges.
- Likely misfire: Running tests only, skipping the screenshot-driven visual analysis;
  or fixing bugs from memory rather than from what the screenshots actually show.
- Blind spots: Agent steps panel position relative to messages; LLM reply ordering
  vs card ordering; ClarificationCard submit completeness; raw JSON streaming
  during plan phase; rate table rendering as sibling vs in-thread card.
- Existing plan facts:
  - Reference design: `html-preview/05-session-v2.2.html`
  - Reference spec: `docs/FLOW-AND-BEHAVIOUR.md`
  - Test file: `excel_files/2024 Annuitization Mortality with Improvement.xlsx`
  - Test credentials: sm_gontis@exlservice.com / 918273@aB
  - App runs at localhost:3000 (frontend) + localhost:8123 (backend)
  - Branch: `fix/e2e-session-flow`

## Goal Oracle

Step-by-step screenshot sequence of the live app at every phase matches the layout and
behaviour described in FLOW-AND-BEHAVIOUR.md sections 1–12. Specific oracle checkpoints:

| Phase | Oracle signal |
|-------|--------------|
| Session shell | Top nav + phase timeline + sidebar + chat input all visible |
| Upload | File chip appears above textarea; S3 PUT returns 200 |
| Ingest | Agent Steps panel in chat with shimmer; collapses to "✓ N steps"; Summary card permanent |
| Clarification | Card in chat thread; rate_id + rate_type required fields; Submit sends ALL fields; chip after submit |
| Plan Confirmation | Plan card shows tables + mappings + confidence; Confirm & Extract button works |
| Extraction | Agent Steps shimmer; Tool result block auto-opens; correct row count |
| Review | Rate table INSIDE chat scroll (not sibling); approve/reject footer always visible |
| Export | All 5 phase dots green; Download CSV button in approval card; file downloads |

## Goal Kind

`existing_plan`

## Current Tranche

1. **Scout** — check environment health (services up, auth works, file accessible)
2. **Walk each phase with playwright-cli** — screenshot before + after every interaction;
   compare to spec; list every deviation as a bug
3. **Fix each bug** using the correct skill:
   - CopilotKit / frontend issues → invoke `copilotkit:copilotkit-debug` and `copilotkit:copilotkit-develop`
   - LangGraph node routing / state issues → invoke `langgraph-fundamentals`
   - HITL interrupt issues → invoke `langgraph-human-in-the-loop`
   - Session persistence issues → invoke `langgraph-persistence`
4. **Re-screenshot** after each fix to confirm before→after improvement
5. **Final audit** — full sequential screenshot walkthrough, no regressions

## Screenshot Protocol (mandatory for every phase)

For each interaction step:
1. `playwright-cli screenshot --filename=<phase>-before.png` — capture current state
2. Perform the action (click / type / submit)
3. `playwright-cli screenshot --filename=<phase>-after.png` — capture result
4. Analyse: does the after screenshot match FLOW-AND-BEHAVIOUR.md for this step?
5. Note the position of: agent steps panel, user message bubble, LLM reply, any card
6. If deviation found → log as bug with screenshot evidence → fix → re-screenshot

## Fix Skill Routing

| Bug type | Skill to invoke before fixing |
|----------|-------------------------------|
| CopilotKit interrupt not firing / card not rendering / resolve() broken | `copilotkit:copilotkit-debug` |
| CopilotKit hook usage, useInterrupt, useFrontendTool, useRenderTool, agentId | `copilotkit:copilotkit-develop` |
| LangGraph graph routing, node logic, Command/Send, state keys | `langgraph-fundamentals` |
| HITL pause/resume, interrupt(), GraphInterrupt, plan/approval nodes | `langgraph-human-in-the-loop` |
| Session checkpoint, MemorySaver vs AsyncPostgresSaver, state persistence | `langgraph-persistence` |

## Non-Negotiable Constraints

- Branch: `fix/e2e-session-flow` (already active)
- ALWAYS screenshot before AND after every interaction — no analysis without evidence
- ALWAYS invoke the relevant fix skill before writing any fix code
- Rate table MUST render inside the chat message scroll thread (not as a sibling div)
- CopilotKit `threadId` on `<CopilotChat>`, NOT `<CopilotKitProvider>`
- All CopilotKit v2 hooks include `agentId: "rate_extraction_agent"`
- Tailwind v4 — `@import "tailwindcss"` not v3 directives
- Never commit `.env` files
- Kill stale backend on Windows with PowerShell Stop-Process (not taskkill)

## Stop Rule

Stop only when a full sequential screenshot walkthrough of all 8 oracle phases
produces screenshots that match the spec, and a final Judge receipt records
`full_outcome_complete: true`.

## Canonical Board

`docs/goals/e2e-bug-fix/state.yaml`

## Run Command

```text
/goal Follow docs/goals/e2e-bug-fix/goal.md.
```

## PM Loop

1. Read this charter + `state.yaml`
2. Work only on the active task
3. For Scout tasks: read code / take screenshots / do NOT edit files
4. For Worker tasks: invoke the correct fix skill FIRST, then edit files
5. Screenshot before + after every change
6. Write compact receipt with screenshot filenames as evidence
7. Update board; continue to next task
8. Finish only with final audit receipt mapping screenshots to oracle checkpoints
