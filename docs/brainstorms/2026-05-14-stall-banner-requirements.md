---
date: 2026-05-14
topic: extraction-stall-banner
---

# Extraction Stall Timeout Banner

## Problem Frame

During long-running phases (`plan_generating`, `parsing`, `extracting`) the agent
produces no visible progress signal — the status bar already shows "Agent is working…"
and the phase dot pulses, but users have no indication of how long to wait.
The plan-generation latency is the documented session-abandonment cause (E2E flow
status notes). A simple time-based banner sets expectations without requiring any
backend change.

## Requirements

**Stall Detection**
- R1. A `useStallDetector` hook watches `phase` and `running` from `useRateSession()`.
  The hook must define its own `STALLING_PHASES` constant — do not reuse `ACTIVE_PHASES`
  from `page.tsx`, which does not include `plan_generating`.
- R2. When `running` is true and `phase` is one of `plan_generating`, `parsing`, or
  `extracting`, a countdown timer starts.
- R3. If the phase has not changed within **18 seconds**, the hook signals "stalled".
- R4. The stall signal clears immediately when `phase` changes or `running` becomes false.
  The hook must clear any pending timer in its `useEffect` cleanup function to prevent
  state updates after unmount, consistent with the cleanup pattern in `ChatPanel`.
- R5. The timer resets (not accumulates) each time the phase transitions into another
  stalling phase. The reset must fire only on a value change in `phase`
  (previous !== current), not on re-renders where the phase string is unchanged.

**Banner Display**
- R6. When the stall signal is active, a non-blocking banner appears as the first child
  of `ChatPanel` in `frontend/src/app/session/[id]/page.tsx`, immediately above the
  `CopilotChat` component, outside any scroll container.
- R7. Banner text: **"Still working — this can take up to 2 minutes."**
- R8. Banner style: neutral muted surface matching the status bar — use
  `bg-white border-b border-surface-border text-ink-muted` (same pattern as the status
  bar at line 224 of `page.tsx`). Must not look like an error.
- R9. The banner disappears without user action as soon as the stall signal clears.
  The banner has no dismiss button — it is purely system-controlled.
- R10. The banner does not appear during `uploading`, `processing`, `exporting`, or
  any terminal phase (`exported`, `error`, `idle`).
- R11. The banner container uses `role="status"` and `aria-live="polite"` so screen
  readers announce it without interrupting the user.

## Success Criteria

- A user watching the chat during a slow plan-generation run sees the banner appear
  within ~18 seconds and it disappears when the next phase begins.
- When `running` becomes false with no phase change, the banner disappears within one
  render cycle.
- The banner is visually distinct from the existing error banner (which uses
  `bg-danger/10 border-danger/30`) but does not alarm the user.
- No regression to the existing status bar, error banner, or phase dot.

## Scope Boundaries

- No backend changes.
- No new npm dependencies.
- Does not replace or modify the existing "Agent is working…" status bar.
- Does not add a progress percentage or estimated time — that requires backend
  instrumentation not in scope here.

## Key Decisions

- **18-second threshold**: Long enough to avoid false positives on fast runs; short
  enough to comfort users before they abandon the session. Can be adjusted post-ship
  by changing the named `STALL_MS` constant in the hook. Treat as provisional pending
  observed latency data (see Open Questions).
- **Phase-change as the reset signal**: The only reactive signal available from
  `useRateSession()` without backend changes. Verified against codebase —
  `useRateSession` exposes `phase` and `running` directly.
- **Hook vs inline**: A named `useStallDetector` hook in `frontend/src/hooks/` is
  specified for consistency with `useRateSession`/`useAgentActions`. If this remains
  a single-callsite pattern with no reuse, inline logic (~15 lines in `ChatPanel`) is
  equally valid — planner may choose based on testability preference.

## Dependencies / Assumptions

- `useRateSession()` already returns `{ phase, running }` — verified in
  `frontend/src/hooks/useRateSession.tsx`.
- The hook must consume `phase` and `running` directly from `useRateSession()` (raw
  agent state), not `effectivePhase` from `ChatPanel` which falls back to localStorage.
  The banner is only meaningful when the agent is actively running.
- `ChatPanel` already has access to `useRateSession()` via the session CopilotKit
  provider in `frontend/src/app/session/[id]/layout.tsx`.

## Open Questions

### Resolve Before Planning

- **[R3, R7] 18s threshold calibration**: What is the observed p50/p95 latency for
  `plan_generating` in dev or staging runs? If most runs complete in <18s the banner
  never fires; if >18s is common the threshold may still be too late. Confirm the
  threshold is appropriate or adjust. Also verify "up to 2 minutes" in R7 is accurate —
  if Bedrock can spike beyond that, the copy becomes false reassurance. *(feasibility, adversarial, product)*

- **[R6, R9] Error banner coexistence**: When both a stall condition and an error are
  active simultaneously, should the stall banner be suppressed (error takes priority),
  or may both show with stall banner below the error banner? Make the mutual-exclusion
  or coexistence rule explicit. Note: R10 excludes the `error` phase, but the error
  banner in `ChatPanel` is driven by `agentError` state, not `phase` — the two
  conditions can overlap. *(design, adversarial)*

### Deferred to Planning

- **[R1] effectivePhase vs phase**: Confirm the hook consumes `phase` from
  `useRateSession()` directly (not `effectivePhase` from `ChatPanel`). The dependency
  assumption above states this; verify implementation matches. *(feasibility)*

- **[R2/R10] Phase list completeness**: `confirm` and `approve` HITL phases are not
  listed in R2 (stalling) or R10 (excluded). These are user-gated pauses, not
  agent-processing time — if that's intentional, add a one-line note to R10.
  Verify no other phases in the `SessionPhase` enum are unaccounted for. *(coherence)*

- **[R1] SSR / hydration guard**: On initial mount the hook may observe `running: true,
  phase: 'plan_generating'` from a resumed session. Specify that the timer starts only
  on an observed value-change transition, not on mount with a pre-existing stalling
  phase. *(adversarial)*

- **[R6/R9] Animation**: State whether the banner uses a CSS fade transition (e.g.,
  200ms opacity) or instant mount/unmount. Given the "must not alarm" constraint,
  a subtle fade is recommended but not required. *(design)*

- **[Success Criteria] Post-ship metric**: The Problem Frame cites session abandonment
  as the motivation. Consider adding a leading indicator criterion, even if qualitative
  (e.g., "no increase in session drop-off rate during plan_generating phase"). Without
  it there is no way to know whether the feature moved the needle. *(product)*

## Next Steps

-> `/ce-plan` for structured implementation planning
