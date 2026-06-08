---
title: "feat: Add extraction stall timeout banner"
type: feat
status: done
date: 2026-05-14
origin: docs/brainstorms/2026-05-14-stall-banner-requirements.md
---

# feat: Add Extraction Stall Timeout Banner

## Overview

When the LangGraph agent is processing a long-running phase (`plan_generating`,
`parsing`, `extracting`) the chat panel shows no progress signal beyond the
existing pulsing phase dot and "Agent is working…" status bar. Users have no
indication of how long to wait, which is the documented session-abandonment cause.

This plan adds a `useStallDetector` hook and a non-blocking banner that appears
after 18 seconds of phase silence and disappears automatically when the phase
changes. Pure frontend change — no backend, no new dependencies.

## Problem Frame

`plan_generating` can take up to ~200 seconds on Bedrock. The frontend AG-UI
stream stays open but produces no visible output during this time. Users who
see no change for 20–30 seconds tend to navigate away. The banner sets the
expectation ("up to 2 minutes") so users wait rather than abandon.

(see origin: docs/brainstorms/2026-05-14-stall-banner-requirements.md)

## Requirements Trace

- R1. `useStallDetector` hook consumes `phase` and `running` from `useRateSession()`
- R2. Timer starts when `running` is true and `phase` ∈ `{plan_generating, parsing, extracting}`
- R3. Stall signal fires after 18 seconds without a phase change
- R4. Signal clears when `phase` changes or `running` → false; timer cleaned up on unmount
- R5. Timer resets only on a phase value-change (not re-renders)
- R6. Banner renders after the status bar block, above `CopilotChat`, outside any scroll container
- R7. Banner text: "Still working — this can take up to 2 minutes."
- R8. Banner style: `bg-surface-sunken border-b border-surface-border text-ink-muted` — uses
  `bg-surface-sunken` (a distinct token from the status bar's `bg-white`) so the two strips
  are visually distinguishable when both are visible simultaneously
- R9. No dismiss button — system-controlled only
- R10. Banner absent during `uploading`, `processing`, `exporting`, and terminal phases
- R11. `role="status"` + `aria-live="polite"` for screen-reader announcement

## Scope Boundaries

- No backend changes
- No new npm dependencies
- Does not replace or modify the existing "Agent is working…" status bar
- Does not add progress percentage or time estimate

## Context & Research

### Relevant Code and Patterns

- `frontend/src/app/session/[id]/page.tsx` — `ChatPanel` (lines 109–263); insertion point
  is after the status-bar block (`(running || agentError || downloadUrl) &&` conditional)
  and before the `{showPreview && ...}` source-preview block
- `frontend/src/hooks/useRateSession.tsx` — returns `{ phase: string, running: boolean, ... }`
- `frontend/src/lib/phases.ts` — auto-generated; `PHASES` array confirms `plan_generating`,
  `parsing`, `extracting` are all valid values; `confirm`/`approve` do NOT exist as phases —
  HITL pauses are `plan_ready` and `review_ready`, which are not agent-running phases
- `frontend/src/lib/sessions.ts` — `SessionPhase = Phase | "uploading" | "processing" | "ready"`
- `frontend/src/app/globals.css` — `@theme {}` confirms all required tokens:
  `--color-surface-border`, `--color-ink-muted`, `--color-surface-sunken`,
  `animate-fade-up` (0.25s ease-out, used on source preview panel)
- Existing `useEffect` cleanup template: lines 132–137 of `page.tsx` — early-return guard
  + `clearTimeout` in the return function
- Error banner (line 185–189): uses `isError` = `effectivePhase === "error"` — natural
  mutual exclusion with the stall banner (when phase is `"error"`, stall guard is false)
- Status bar (lines 192–216): class string `px-4 py-2 border-b border-surface-border bg-white
  flex items-center gap-3 text-sm shrink-0` — copy this for the stall banner base

### Institutional Learnings

- `plan_generating` is absent from `ACTIVE_PHASES` (line 49 of `page.tsx`) — that constant
  drives the sidebar session-list phase label display only (not the dot animation, which is
  controlled by the separate `PHASE_DOT` record); `STALLING_PHASES` must be defined independently
- `effectivePhase` falls back to localStorage — do not use it in the stall hook; raw `phase`
  from `useRateSession()` is the correct signal
- `agent?.isRunning` normalises to `false` on initial mount (before CopilotKit connects),
  so `running === true` guard naturally prevents false-positive stall signals on hydration —
  no separate SSR guard needed
- Backend latency confirmed ~200s worst case for `plan_generating`; "up to 2 minutes" copy
  is accurate

## Key Technical Decisions

- **Hook vs inline**: Plan uses a named `useStallDetector` hook for testability and
  consistency with `useRateSession`/`useAgentActions`. If the team prefers to keep it
  inline (~15 lines in `ChatPanel`), that is equally valid — the logic is identical.
- **`useRef` for timer ID**: Hold the timeout ID in a `useRef`, not `useState`, so the
  cleanup function always cancels the latest timer without needing to re-register effects.
- **No coexistence logic needed**: `phase === "error"` makes `STALLING_PHASES.includes(phase)`
  false simultaneously, so both banners are naturally mutually exclusive.
- **`animate-fade-up`**: Use the existing token (already in `globals.css`) for a subtle
  entrance — matches the source preview panel's entrance animation, zero new CSS.
- **18s constant named `STALL_MS`**: Export it from the hook file so post-ship tuning
  requires changing one line.

## Open Questions

### Resolved During Planning

- **Error banner coexistence**: Natural mutual exclusion — when `phase` becomes `"error"`,
  the stall guard becomes false in the same render. No special suppression logic needed.
- **`confirm`/`approve` phases**: These do not exist in the phase enum. HITL pauses are
  `plan_ready` and `review_ready` — neither is an agent-running phase, so they correctly
  fall outside `STALLING_PHASES` without any special handling.
- **SSR/hydration guard**: `agent?.isRunning` resolves to `false` on initial mount before
  CopilotKit connects. The `running === true` guard in `STALLING_PHASES` check is sufficient.

### Deferred to Implementation

- **18s threshold accuracy**: Backend latency is confirmed ~200s worst case; 18s is a
  reasonable starting point. However, no user session drop-off data exists to confirm users
  actually abandon after 18s rather than 10s or 30s. Treat as provisional — calibrate post-ship
  if drop-off metrics become available. "Up to 2 minutes" copy is accurate for `plan_generating`.
- **Animation preference**: `animate-fade-up` entrance is recommended. Exit behavior is
  instant unmount (no exit animation) — this is intentional, not an omission. When the phase
  advances, the banner disappears immediately as a signal that progress resumed.
- **Post-ship metric**: No automated measurement in scope; confirm with team whether
  session drop-off rate is tracked anywhere to observe before/after.

### From 2026-05-14 Review

- **effectivePhase/raw phase divergence** (adversarial, P1): When `effectivePhase` (from
  localStorage fallback) and raw `phase` from `useRateSession()` diverge on a resumed session,
  the desired stall-banner behavior is unspecified. Should the banner suppress when
  `effectivePhase` is not in `STALLING_PHASES`, or should raw `phase` always dominate?
  Specify the decision with rationale before implementation.

- **Problem frame evidence gap** (adversarial, P2): The plan states users abandon due to
  "no indication of how long to wait," but the UI already shows a pulsing dot and
  "Agent is working…" bar. No session data or user research is cited linking absence of a
  time-range copy to abandonment specifically. The banner is a low-cost hypothesis worth
  shipping, but should be validated post-ship rather than treated as a confirmed causal fix.

- **Maximum banner display duration** (adversarial, P2): If `isRunning` stays `true`
  indefinitely (e.g., hung AG-UI stream per BUG-007), the stall banner persists permanently
  with no clearing mechanism. Consider adding a maximum display timeout (e.g., 3 minutes)
  as a safety ceiling so the banner always self-clears even if the phase never changes.

- **Mid-extraction HITL interrupt coexistence** (feasibility, P2): During `extracting`
  phase with an active `useMidExtractionInterrupt`, `agent.isRunning` may remain `true`
  while the agent is paused awaiting user input. If the user is slow to respond, the 18s
  timer fires and the stall banner co-renders with the HITL question card. Verify
  `agent.isRunning` behavior during interrupt-pending states and add a guard if needed.

- **aria-live re-announcement on stall cycle re-entry** (design-lens, P2): When the
  banner unmounts and remounts on a second stall cycle (e.g., plan_generating → parsing →
  extracting all stalling), `aria-live="polite"` will re-announce the same text. The
  generic "Still working" copy may confuse screen reader users who hear it multiple times.
  Decide whether phase-specific copy is needed or document that repeat announcement is
  acceptable.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not
> implementation specification. The implementing agent should treat it as context, not
> code to reproduce.*

```
useStallDetector(phase, running)
  ├── STALL_MS = 18_000
  ├── STALLING_PHASES = ["plan_generating", "parsing", "extracting"]
  ├── state: stalled (boolean)
  ├── ref: timerRef (holds setTimeout ID)
  └── useEffect [phase, running]
        ├── clear existing timer
        ├── if running && phase ∈ STALLING_PHASES
        │     set timer → setStalled(true) after STALL_MS
        │     setStalled(false)          ← reset on phase change
        └── else
              setStalled(false)
        cleanup: clearTimeout(timerRef)
  returns: { stalled }

ChatPanel render order (flex column):
  1. generative-UI hook registrations   (zero height)
  2. error banner                        (isError)
  3. status bar                          (running || agentError || downloadUrl)
  4. ★ STALL BANNER                      (stalled) ← new, shrink-0
  5. source preview panel                (showPreview)
  6. CopilotChat                         (flex-1)
```

## Implementation Units

- [x] **Unit 1: `useStallDetector` hook**

**Goal:** Encapsulate the 18-second stall-detection logic in a reusable hook that
returns `{ stalled: boolean }`.

**Requirements:** R1, R2, R3, R4, R5

**Dependencies:** None — `useRateSession` already exists

**Files:**
- Create: `frontend/src/hooks/useStallDetector.ts`
- Test: `frontend/src/hooks/__tests__/useStallDetector.test.ts`

**Approach:**
- Define `STALL_MS = 18_000` and `STALLING_PHASES` as module-level named exports
  so they can be overridden in tests via jest fake timers
- Accept `phase: string` and `running: boolean` as parameters (caller passes values
  from `useRateSession()` — keeps the hook pure and easily testable)
- Use `useRef<ReturnType<typeof setTimeout> | null>` to hold the timer ID
- `useEffect` dependency array is `[phase, running]` — React's primitive equality
  check handles R5's "value-change only" requirement automatically
- On each effect run: clear any existing timer first, then either schedule a new
  stall signal or set `stalled(false)` immediately depending on the guard

**Patterns to follow:**
- `useEffect` cleanup template: `frontend/src/app/session/[id]/page.tsx` lines 132–137
- Hook file structure: `frontend/src/hooks/useRateSession.tsx`

**Test scenarios:**
- Happy path: `running=true, phase="plan_generating"` → after 18s `stalled` becomes true
- Happy path: stall fires, then `phase` changes to `"plan_ready"` → `stalled` resets to false immediately
- Happy path: stall fires, then `running` becomes false → `stalled` resets to false immediately
- Edge case: `running=false` with stalling phase → timer never starts, `stalled` stays false
- Edge case: `phase="idle"` with `running=true` → timer never starts
- Edge case: phase transitions between two stalling phases (`plan_generating` → `parsing`) before 18s → timer resets, stall does not fire early
- Edge case: phase changes back to the same value (re-render, no value change) → timer does not reset (React dep array handles this; verify via test)
- Edge case: component unmounts while timer is pending → no setState call after unmount (verify no React warning)
- Error path: `phase="error"` → `stalled` immediately false, no timer

**Verification:**
- All test scenarios pass with jest fake timers
- No React "setState on unmounted component" warning in dev console during fast session navigation

---

- [x] **Unit 2: Stall banner in `ChatPanel`**

**Goal:** Render the stall banner in the correct position inside `ChatPanel` and
wire it to `useStallDetector`.

**Requirements:** R6, R7, R8, R9, R10, R11

**Dependencies:** Unit 1

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx`

**Approach:**
- Call `useStallDetector` at the top of `ChatPanel` (alongside existing `useRateSession`
  destructure at line 110), passing `phase` and `running` directly from `useRateSession()`
  — not `effectivePhase`
- Insert the banner JSX after the status-bar closing `</div>` (the `)}` that ends the
  `{(running || agentError || downloadUrl) && ...}` conditional) and before the
  `{showPreview && ...}` source-preview block
- Banner must carry `shrink-0` (same as all sibling banners) to prevent flexbox squeezing
- Class string base: `px-4 py-2 border-b border-surface-border bg-surface-sunken text-sm
  text-ink-muted shrink-0 animate-fade-up` — uses `bg-surface-sunken` to visually distinguish
  from the status bar (`bg-white`) when both strips are visible simultaneously (per R8)
- Container attributes: `role="status"` and `aria-live="polite"` per R11
- No dismiss button or close affordance

**Patterns to follow:**
- Status bar block: `frontend/src/app/session/[id]/page.tsx` lines 192–216
- Error banner: lines 185–189 (for sibling structure reference, not style)
- `animate-fade-up` usage: line 224 (source preview panel)

**Test scenarios:**
- Integration: when `useStallDetector` returns `stalled=true`, the banner text
  "Still working — this can take up to 2 minutes." is present in the DOM
- Integration: when `stalled` becomes false, the banner is removed from the DOM
- Integration: banner is absent on phases outside `STALLING_PHASES` even when `running=true`
- Integration: banner has `role="status"` and `aria-live="polite"` attributes
- Integration: banner does not render when `running=false` (regardless of phase)
- Regression: existing error banner, status bar, and phase dot are unaffected

**Verification:**
- Dev server renders the banner during a real `plan_generating` run after ~18s
- Banner disappears when phase advances to `plan_ready`
- No layout shift — the banner inserts cleanly as a `shrink-0` flex child
- Browser accessibility tree shows the banner as a live region

## System-Wide Impact

- **Interaction graph:** `ChatPanel` only — no callbacks, middleware, or observers touched
- **Error propagation:** Banner carries no error state; it never throws or propagates failures
- **State lifecycle risks:** Timer cleanup in `useEffect` return prevents stale setState on
  unmount. Fast session navigation (unmount during timer) is covered by cleanup in Unit 1.
- **API surface parity:** No agent tools, API routes, or exported types change
- **Integration coverage:** The banner's visibility is entirely driven by `phase` and
  `running` — already covered by the existing CopilotKit provider; no new integration seam
- **Unchanged invariants:** Existing error banner, status bar, phase dot, `ACTIVE_PHASES`
  constant, `effectivePhase` resolution, and localStorage writeback are all untouched

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| Timer fires on resumed session mount if agent reconnects mid-stall | `running === true` guard prevents this — `isRunning` is false until CopilotKit connects |
| `plan_generating` latency decreases post-optimisation, banner fires on most runs | `STALL_MS` is a named export — easy to raise. Monitor after backend perf work. |
| Tailwind v4 purges the `animate-fade-up` class if it only appears in JSX | Token is already used in `page.tsx` line 224 — purge will not remove it |
| `useRef` + `useEffect` pattern unfamiliar to future maintainers | Pattern is identical to the existing keyboard-listener cleanup at lines 132–137 |

## Sources & References

- **Origin document:** [docs/brainstorms/2026-05-14-stall-banner-requirements.md](docs/brainstorms/2026-05-14-stall-banner-requirements.md)
- Related code: `frontend/src/hooks/useRateSession.tsx`, `frontend/src/app/session/[id]/page.tsx` lines 109–263
- Related memory: `project_e2e_flow_status.md` — plan_generation latency ~200s confirmed
