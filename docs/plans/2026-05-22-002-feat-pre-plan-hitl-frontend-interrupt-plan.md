---
title: "feat: Pre-Planning HITL — Frontend Interrupt Handler for Extraction Preferences"
type: feat
status: active
date: 2026-05-22
origin: docs/plans/2026-05-22-001-feat-pre-plan-hitl-user-intent-plan.md
---

# feat: Pre-Planning HITL — Frontend Interrupt Handler for Extraction Preferences

> **Destination plan file:** `docs/plans/2026-05-22-002-feat-pre-plan-hitl-frontend-interrupt-plan.md`

## Overview

Adds the frontend counterpart to the backend `pre_plan_hitl_node`: a CopilotKit `useInterrupt` handler that renders a dynamic multi-type question form when the backend fires `action="askExtractionPreferences"`, collects the actuary's answers, and resolves the interrupt with `{ answers: {...} }` to resume graph execution.

The interrupt handler, schemas, and form components have already been implemented in `frontend/src/hooks/useAgentActions.tsx` in the current session. This plan documents what was built, the test unit still required, and the end-to-end verification steps.

## Problem Frame

`plan_generation_node` ran with no user direction, causing frequent wrong-first-plan scenarios requiring 1–2 minute correction cycles. The backend's `pre_plan_hitl_node` introduces a 30-second pre-planning form that captures user intent before the LLM starts planning. The frontend must render this form dynamically — the backend sends a typed `questions` array and the frontend switches on each question's `type` field to render the appropriate input widget. (see origin: `docs/plans/2026-05-22-001-feat-pre-plan-hitl-user-intent-plan.md`)

## Requirements Trace

- R1. When backend fires `action="askExtractionPreferences"`, the UI pauses and shows the multi-question form before any LLM planning
- R2. Form renders three question types: `yes_no` (button pair), `multiple_choice` (radio list, with optional "Other" free-text), `text` (plain input)
- R3. Submitting the form calls `resolve({ answers: { [id]: value, ... } })` to resume the graph
- R4. The interrupt handler must specify `agentId: "rate_extraction_agent"` — omitting it is a silent failure (see BUG-002 in BUGS.md)
- R5. No new npm packages — plain React + existing utility classes only

## Scope Boundaries

- Backend `pre_plan_hitl_node`, `AgentState.pre_plan_user_intent`, graph wiring: out of scope — covered by `docs/plans/2026-05-22-001-feat-pre-plan-hitl-user-intent-plan.md`
- No changes to other interrupt handlers (`useClarifyingQuestionsInterrupt`, `usePlanConfirmation`, etc.)
- No changes to session page layout or CopilotKitProvider

## Context & Research

### Relevant Code and Patterns

- **`useInterrupt` API in use:** `{ agentId, enabled, render }` callback pattern — `enabled(event)` checks `parseInterruptValue(event?.value)?.action`, `render({ event, resolve })` returns JSX. See `useClarifyingQuestionsInterrupt` (lines 343–361) as the nearest prior example
- **`parseInterruptValue` helper:** `frontend/src/hooks/useAgentActions.tsx` lines 20–38 — handles both `{ action, args }` direct shape and `__copilotkit_interrupt_value__` wrapper; must be used instead of raw `event.value`
- **CSS tokens confirmed in `globals.css`:** `card`, `btn-primary`, `btn-secondary`, `btn-ghost`, `input`, `badge`; Tailwind text utilities `text-ink`, `text-ink-muted`, `text-ink-faint`
- **Existing test pattern:** `frontend/tests/components/SummaryCard.test.tsx` — extracts pure logic from CopilotKit-coupled components and tests it in isolation with `@testing-library/react`; renders components directly without CopilotKit context
- **`agentId` at hook level:** CopilotKitProvider in `frontend/src/app/session/[id]/layout.tsx` has no agentId; every `useInterrupt` / `useFrontendTool` call specifies `agentId: "rate_extraction_agent"` individually

### Institutional Learnings

- `agentId` omission on `useInterrupt` is a silent failure — no error, interrupt just never fires (`memory/feedback_copilotkit_interrupt_api.md`)
- `except GraphInterrupt: raise` on the backend side ensures the interrupt reaches the frontend; frontend side has no equivalent guard needed
- `useAgentActions()` is called unconditionally (CopilotKit v2 hook rules) — new hooks must be added inside `useAgentActions()`, not conditionally

### External References

- CopilotKit 1.56.3 `useInterrupt` docs: `{ agentId, enabled, render }` is the confirmed v2 API shape in use across this codebase

## Key Technical Decisions

- **`useRef` for answer collection (not `useState`):** Avoids re-render on each keystroke while keeping the submit handler current. Same pattern as answer collection in similar forms.
- **`QuestionField` as a separate component:** Keeps the type-switch logic isolated and independently testable without rendering the full form.
- **Zod schema validates args from `parsed?.args`:** `ExtractionPreferencesSchema.parse(parsed?.args ?? {})` throws on schema mismatch rather than silently rendering nothing — makes contract violations visible in the console.
- **`resolve` passed directly as `onSubmit`:** CopilotKit `resolve` accepts any serializable object; `{ answers: Record<string, string> }` matches the backend's `parsed.get("answers", parsed)` defensive parsing.

## Open Questions

### Resolved During Planning

- **Which `useInterrupt` API shape?** The `{ agentId, enabled, render }` callback pattern — confirmed from existing hooks. The `action/schema` pattern mentioned in the handoff spec is not used in this codebase.
- **Where is interrupt UI mounted?** Via CopilotKit's `render` callback — not inline in page.tsx. `useAgentActions()` is called at line 116 in `ChatPanel`; no additional wiring in the page component needed.
- **Does `useAgentActions()` need updating?** Yes — `useExtractionPreferencesInterrupt()` must be registered unconditionally in the export function.

### Deferred to Implementation

- **Exact question text and options list** sent by the backend — frontend renders verbatim from `args.questions`; no hardcoding needed
- **"Other" answer string format** when both a radio option and the custom text field are filled — frontend sends whatever is in `answers.current[q.id]` at submit time; backend injects verbatim into the prompt

## Implementation Units

- [x] **Unit 1: Interrupt handler, schemas, and form components**

**Goal:** Add the `useExtractionPreferencesInterrupt` hook and all supporting components to `useAgentActions.tsx`; register the hook in `useAgentActions()`.

**Requirements:** R1, R2, R3, R4, R5

**Dependencies:** None

**Files:**
- Modify: `frontend/src/hooks/useAgentActions.tsx`

**What was built:**
- `ExtractionPreferencesQuestionSchema` and `ExtractionPreferencesSchema` Zod schemas (after line 70, alongside existing schemas)
- `QuestionField` component: switches on `q.type` — `yes_no` renders two `btn-secondary` buttons calling `onChange("yes"|"no")`; `multiple_choice` renders radio inputs with optional `allow_other` free-text inline; `text` renders plain `input.input`
- `ExtractionPreferencesForm`: collects answers into `useRef<Record<string,string>>`, renders each question via `QuestionField`, submits via `onSubmit({ answers: answers.current })`
- `useExtractionPreferencesInterrupt()`: `useInterrupt({ agentId: "rate_extraction_agent", enabled: (event) => parsed?.action === "askExtractionPreferences", render: ({ event, resolve }) => <ExtractionPreferencesForm ... onSubmit={resolve} /> })`
- `useExtractionPreferencesInterrupt()` added to `useAgentActions()` before `useClarifyingQuestionsInterrupt()`

**Patterns followed:**
- `useClarifyingQuestionsInterrupt` / `ClarifyingQuestionsForm` — structural template
- `parseInterruptValue(event?.value)` — interrupt value parsing helper

**Test scenarios:**
- Test expectation: none at this unit — hook is CopilotKit-context-coupled and cannot be tested without a provider. Covered by Unit 2 (pure component tests).

**Verification:**
- `useExtractionPreferencesInterrupt` appears in `useAgentActions()` body
- `ExtractionPreferencesSchema.parse({ questions: [] })` succeeds; `.parse({})` throws
- TypeScript compiles without error (`npm run build` in `frontend/`)

---

- [ ] **Unit 2: Component tests for `QuestionField` and `ExtractionPreferencesForm`**

**Goal:** Verify the pure rendering and interaction logic of the new components in isolation, following the project's existing test pattern (extract and test without CopilotKit context).

**Requirements:** R2, R3

**Dependencies:** Unit 1 (components must exist)

**Files:**
- Create: `frontend/tests/components/ExtractionPreferencesForm.test.tsx`

**Approach:**
- Import `QuestionField` and `ExtractionPreferencesForm` directly from `useAgentActions.tsx` — they are functions, not default exports, so either export them for testing or inline-duplicate the pure logic in the test file (following the `SummaryCard.test.tsx` pattern of duplicating the logic under test)
- Use `@testing-library/react` `render` + `fireEvent` / `userEvent` — no CopilotKit context needed since the components are pure React

**Patterns to follow:**
- `frontend/tests/components/SummaryCard.test.tsx` — isolates pure component logic without CopilotKit context
- `frontend/tests/components/RateTable.test.tsx` — example of interaction testing with `fireEvent`

**Test scenarios:**
- Happy path — yes_no: render `QuestionField` with `type="yes_no"`, click "Yes" button → `onChange` called with `"yes"`; click "No" → `onChange` called with `"no"`
- Happy path — text: render with `type="text"`, type into input → `onChange` called with typed value
- Happy path — multiple_choice: render with `type="multiple_choice"` and `options=["Term Life", "Whole Life"]`, select "Term Life" radio → `onChange` called with `"Term Life"`; `allow_other=false` → no "Other" label rendered
- Edge case — allow_other: render with `allow_other=true`, select "Other" radio → free-text input appears; type "Custom" → `onChange` called with `"Custom"`
- Happy path — form submit: render `ExtractionPreferencesForm` with two questions (yes_no + text), fill both, click Continue → `onSubmit` called with `{ answers: { q1: "yes", q2: "typed value" } }`
- Edge case — empty form submit: click Continue without filling any fields → `onSubmit` called with `{ answers: {} }` (no required validation at form level — backend handles absent keys gracefully)

**Verification:**
- `npm test -- --testPathPattern=ExtractionPreferencesForm` passes with all scenarios green

## System-Wide Impact

- **Interaction graph:** Only `useAgentActions.tsx` is modified; no changes to `page.tsx`, `layout.tsx`, or any other hook. CopilotKit v2 unconditional-hook requirement is preserved — `useExtractionPreferencesInterrupt()` is registered at module level inside `useAgentActions()`.
- **Unchanged invariants:** `useClarifyingQuestionsInterrupt` (post-planning clarification), `usePlanConfirmation`, `useApprovalInterrupt`, and `useMidExtractionInterrupt` are unaffected. The existing `clarifyQuestions` interrupt contract is unchanged.
- **API surface parity:** The `action="askExtractionPreferences"` string is a hard contract with the backend. If the backend changes the action name, the `enabled` callback will silently stop firing — the string must match exactly.
- **Deployment coordination:** This frontend change is safe to deploy independently. The interrupt handler is dormant until the backend's `pre_plan_hitl_node` is wired. Deploying frontend first causes no regression.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| Backend `pre_plan_hitl_node` not yet merged — cannot do full end-to-end test | Deploy frontend first; test with mock interrupt (temporarily force `enabled` to return `true` with hardcoded args, then revert) |
| `QuestionField` not exported — test must duplicate logic or refactor exports | Follow `SummaryCard.test.tsx` pattern: inline-duplicate the logic under test rather than restructuring exports |
| `answers.current` is a mutable ref — stale value if component re-renders between question changes and submit | `useRef` is stable across renders by design; `answers.current[q.id] = val` always writes to the live ref object |
| `resolve` type from CopilotKit may not accept arbitrary object shape — TypeScript error | `resolve` in `useInterrupt` render callback is typed as `(value: unknown) => void`; `{ answers: Record<string,string> }` is serializable and accepted |

## Documentation / Operational Notes

- **Frontend-backend deployment order:** Frontend interrupt handler can be merged first with no risk. Backend node should merge second. Both must be live before end-to-end testing.
- **Mock testing approach (pre-backend):** Temporarily override `enabled` callback to `() => true` and hardcode a sample `args` object in `render` to verify the form renders and resolves correctly without the backend being available.

## Sources & References

- **Origin document (backend plan):** [docs/plans/2026-05-22-001-feat-pre-plan-hitl-user-intent-plan.md](docs/plans/2026-05-22-001-feat-pre-plan-hitl-user-intent-plan.md)
- Pattern source: `frontend/src/hooks/useAgentActions.tsx` — `useClarifyingQuestionsInterrupt` (lines 343–361)
- Pattern source: `frontend/tests/components/SummaryCard.test.tsx` — isolated component test without CopilotKit context
- Institutional learning: `memory/feedback_copilotkit_interrupt_api.md` — agentId required, interrupt API rules
- CSS tokens: `frontend/src/app/globals.css`
