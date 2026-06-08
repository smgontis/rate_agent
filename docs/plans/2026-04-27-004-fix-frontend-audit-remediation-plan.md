---
title: "fix: Frontend Audit Remediation — LAI-1393 Rate Extraction Agent"
type: fix
status: active
date: 2026-04-27
origin: docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md
---

# fix: Frontend Audit Remediation — LAI-1393 Rate Extraction Agent

## Overview

Two audits of the LAI-1393 frontend identified 20 issues ranging from P0 functional breakages
(clickable cell source preview never fires, Approve/Export button absent) to P1 design system
violations (off-token components, invisible brand color, invalid Tailwind classes) to P2 state
sync bugs and accessibility failures. This plan remediates all findings in dependency order
across five groups.

## Problem Frame

The frontend implements the generative UI chat interface (plan 001). Core mechanics are
structurally correct — CopilotKit hooks registered, components rendered, design system defined —
but two P0 wiring defects make the source-preview and approval flows non-functional, and
widespread design system violations mean critical interaction screens (plan confirmation, approval
gate, clarifying questions) look like a different application. Secondary issues include invisible
text from a missing Tailwind color stop, a stale phase indicator in the session header, and
accessibility violations from sub-minimum font sizes.

## Requirements Trace

- R11. Validation summary with flag reason per flagged row — partially implemented (highlight
  present, reason text absent).
- R13. Every rate cell is clickable — implemented but wired to a DOM event with no listener.
- R14. Click → Source Preview rendered inline — broken due to R13 wiring gap.
- R15. Source Preview as CopilotKit component — component exists; unreachable.
- R16. Rate Table includes Approve and Export button — button absent from `RateTableView`.
- R18. Download button rendered in chat — currently in status bar above chat, not inline.
- R22. Progress indicator in chat during async ops — above chat, not inline.

## Scope Boundaries

- No visual redesign. All changes conform to the existing design system tokens and component
  classes (brand, surface, ink, success, warning, danger; `.btn-*`, `.input`, `.card`, `.badge`).
- No new dependencies. All fixes use existing Tailwind, CopilotKit v2, React 19 primitives.
- No changes to backend agent, LangGraph graph, FastAPI routes, or S3 integration.
- No admin panel work. The Admin button is removed from the UI but admin routes remain
  untouched for a future task.

### Deferred to Separate Tasks

- `.btn-sm` variant formalization: ad-hoc `py-1 px-3 text-xs` overrides exist throughout; a
  proper size variant is a separate refactor.
- R22 / R18 inline-in-chat rendering: moving the status bar and download link into the
  CopilotKit chat message stream requires backend agent changes (emit a chat message) and is
  deferred to the next agent iteration.
- Real authentication system: auth remains localStorage-based by plan-001 decision; not in scope
  here.

## Context & Research

### Relevant Code and Patterns

- `frontend/src/tailwind.config.ts` — brand palette 50/100/200/400/500/600/700/900; missing 300.
- `frontend/src/app/globals.css` — component classes `.btn-primary`, `.btn-ghost`, `.btn-danger`,
  `.btn-ghost-danger`, `.input`, `.card`, `.badge`.
- `frontend/src/components/RateTable.tsx` — `useRenderTool` pattern; `handleCellClick`
  dispatches `requestSourcePreview` DOM event with no listener.
- `frontend/src/hooks/useAgentActions.tsx` — `useInterrupt` for plan confirmation and approval;
  `useSourcePreviewTool` with `useFrontendTool`; all interrupt UI uses raw Tailwind colors.
- `frontend/src/hooks/useRateSession.tsx` — `useCoAgent` wrapper returning `phase`, `running`,
  `error`, `downloadUrl`, `sidecar`, `threadId`.
- `frontend/src/lib/sessions.ts` — `updateSession(id, partial)` and `saveSession` for
  localStorage persistence.
- `frontend/src/app/session/[id]/page.tsx` — `ChatPanel` calls `useRateSession()`;
  `SessionPage` reads `session.phase` from localStorage for the header indicator.
- `frontend/src/components/SourcePreview.tsx` — `SourcePreviewView` internal component; not
  exported; `useRenderTool("renderSourcePreview")` backend-driven only.
- `frontend/src/components/AuthBrandPanel.tsx` — uses `text-brand-300` (undefined) and
  `w-4.5 h-4.5` (invalid Tailwind class).
- `frontend/src/components/FileUpload.tsx` — 14 raw Tailwind color classes bypassing tokens.

### Institutional Learnings

- No entries in `docs/solutions/` yet for this project.

### External References

- No external research required. Local patterns are fully established.

## Key Technical Decisions

- **DOM-event listener for source preview (R13/R14)**: The `requestSourcePreview` CustomEvent
  dispatched by `RateTable` is kept as-is. A `useEffect` listener is added to `ChatPanel` in
  `session/[id]/page.tsx`. When the event fires, `ChatPanel` reads `sidecar[provenanceId]`
  directly (already available via `useRateSession`) and stores it in local state, rendering
  `SourcePreviewView` in a floating panel adjacent to the chat. This avoids any agent round-trip
  for provenance lookup — the sidecar is already on the frontend. `SourcePreviewView` is exported
  from `SourcePreview.tsx` to enable standalone use.

- **Approve & Export button uses `useSendMessage` (R16)**: The button is added to `RateTableView`
  and is only rendered when `phase === "review_ready"`. On click it uses CopilotKit v2's message
  dispatch mechanism (exact hook name confirmed at implementation time from the CopilotKit v2
  API) to send a predefined approval trigger to the agent, which advances the LangGraph graph
  into the approval interrupt. The existing `useApprovalInterrupt` in `useAgentActions.tsx`
  then renders the confirmation dialog. The button and the interrupt dialog are complementary —
  the button is a prominent affordance in the table; the interrupt is the confirmation gate.

- **brand-300 added to Tailwind config, not removed from AuthBrandPanel**: `text-brand-300` is
  used for feature labels on the auth page's dark brand panel — it is semantically appropriate
  (a mid-light indigo on a dark indigo background). The fix is to add the missing stop
  (`#a5b4fc`, Indigo-300, matching the project's Indigo-based brand scale) rather than change
  the component.

- **`w-4.5` removed rather than added to spacing scale**: The `w-4.5 h-4.5` in `AuthBrandPanel`
  is changed to `w-4 h-4`. Adding `4.5` to the spacing scale for one icon is unnecessary
  complexity. At this icon scale (inside a `w-9 h-9` container), `w-4` is visually equivalent.

- **Dead token sub-keys removed**: `success.bg`, `success.border`, `warning.bg`,
  `warning.border`, `danger.bg`, `danger.border` in `tailwind.config.ts` are never referenced
  anywhere in the codebase. All semantic color usage follows the opacity-modifier pattern
  (`bg-success/10`, `border-danger/20`). Removing dead keys reduces config surface without
  any visual impact.

- **Phase writeback via `useEffect` in `useRateSession`**: When `phase` or `threadId` changes,
  call `updateSession(threadId, { phase })` so the dashboard badges stay current. This is a
  lightweight side-effect in the existing hook with no architectural change.

- **Brand icon differentiated to chart/analytics glyph**: The document icon path is used as
  both the app brand mark and as the file-row icon in the session list and modal. The brand
  mark is changed to a chart/bar-graph icon (communicates "rate data analysis") in
  `AuthBrandPanel`, `login/page`, `dashboard/page`, and `session/[id]/page`. File-row items
  keep the document icon.

- **Admin button removed rather than hidden behind a flag**: The admin pages are not
  production-ready. Hiding behind a feature flag adds complexity for work that has no
  immediate release timeline. Remove the link from both the dashboard and session pages.
  The admin routes and pages are left untouched.

## Open Questions

### Resolved During Planning

- **How should source preview be triggered from the cell click?** DOM event + `useEffect`
  listener in `ChatPanel` reading sidecar directly. No agent round-trip needed.
- **Should the Approve button replace the interrupt or complement it?** Complement — button is
  the affordance, interrupt is the confirmation gate. Both coexist.
- **Should `SourcePreviewView` be a floating panel, a sidebar, or inline in chat?** Floating
  panel anchored below the status bar in `ChatPanel`. Avoids disrupting the chat layout.
  Dismissed by clicking outside or via a close button.
- **Should `text-[10px]` become `text-[11px]` or `text-xs` (12px)?** `text-[11px]` — matches
  the visual density of the sidebar without crossing below the accessible minimum on modern
  retina displays. A full jump to `text-xs` widens the sidebar labels noticeably.

### Deferred to Implementation

- Exact CopilotKit v2 hook for programmatic message dispatch from `RateTableView` (candidate:
  `useSendMessage`, `useCoAgentAction`, or a custom event that `useAgentActions` bridges).
  Confirm from the CopilotKit v2 API before implementing Unit 3.
- Whether `SourcePreviewView` panel should be absolutely positioned within `ChatPanel` or use
  a React portal. Confirm based on z-index and scroll behavior at implementation time.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not
> implementation specification. The implementing agent should treat it as context, not code
> to reproduce.*

### Source Preview Wiring (R13/R14)

```
Cell click in RateTableView
  → window.dispatchEvent("requestSourcePreview", { provenanceId })
    → useEffect listener in ChatPanel
      → sidecar[provenanceId] lookup (from useRateSession)
        → setPreviewData(record)
          → <SourcePreviewPanel> renders SourcePreviewView with data
          (or "Source reference unavailable" if no record)
```

### Approve & Export Flow (R16)

```
RateTableView (phase === "review_ready")
  → "Approve & Export" button click
    → useSendMessage / dispatch approval trigger to CopilotKit agent
      → LangGraph agent receives, moves to approval node
        → useApprovalInterrupt renders confirmation dialog in chat
          → resolve({ action: "approved" })
            → agent proceeds to CSV export
```

## Implementation Units

- [ ] **Unit 1: Tailwind Config Foundation**

**Goal:** Add missing `brand-300` color stop, remove `w-4.5` pattern, clean dead sub-tokens
from semantic colors.

**Requirements:** Prerequisite for AuthBrandPanel fix; no regression to any existing color usage.

**Dependencies:** None — must run first.

**Files:**
- Modify: `frontend/tailwind.config.ts`

**Approach:**
- Add `300: "#a5b4fc"` to the `brand` palette (Indigo-300, consistent with the project's
  Indigo-based color scale).
- Remove `bg`, `border` sub-keys from `success`, `warning`, `danger` token objects. Keep only
  `DEFAULT`. All opacity-modifier usages (`bg-success/10`, `border-danger/20`) are unaffected.
- Do not add `4.5` to spacing — the only usage (`AuthBrandPanel`) will be fixed in Unit 6.

**Patterns to follow:**
- Existing brand scale structure in `frontend/tailwind.config.ts` lines 12–21.

**Test scenarios:**
- Test expectation: none — pure config change with no behavioral logic. Verified visually in
  Unit 6 (AuthBrandPanel renders feature labels correctly after brand-300 is defined).

**Verification:**
- `npx tailwindcss --content "./src/**/*.tsx" --dry-run` reports no warnings for `brand-300`.
- `text-brand-300` class generates a valid CSS rule.
- `success.bg` class no longer generated (verify by grepping compiled CSS).

---

- [ ] **Unit 2: Fix R13/R14 — Source Preview Wiring**

**Goal:** Clicking a rate cell in `RateTableView` correctly triggers and displays the
`SourcePreviewView` component. The DOM event dispatched by `RateTable` is picked up by a
listener in `ChatPanel` that reads the sidecar and renders the preview in a dismissible panel.

**Requirements:** R13, R14, R15.

**Dependencies:** None (self-contained to session page and SourcePreview component).

**Files:**
- Modify: `frontend/src/components/SourcePreview.tsx` — export `SourcePreviewView`
- Modify: `frontend/src/app/session/[id]/page.tsx` — add event listener + preview panel state
  in `ChatPanel`

**Approach:**
- In `SourcePreview.tsx`: export `SourcePreviewView` as a named export so it can be used
  standalone in addition to its existing `useRenderTool` registration.
- In `ChatPanel` in `session/[id]/page.tsx`:
  - Add local state: `previewData` (the resolved sidecar record or null) and `showPreview`
    boolean.
  - In a `useEffect` that depends on `sidecar`, add a `window.addEventListener` for the
    `requestSourcePreview` CustomEvent. The handler reads `sidecar[detail.provenanceId]`.
    If found, calls `setPreviewData(record)` and `setShowPreview(true)`. If not found, sets
    a "Source reference unavailable" state.
  - Clean up the event listener on unmount.
  - Render `<SourcePreviewPanel>` (a small dismissible container) beneath the status bar and
    above `CopilotChat` when `showPreview` is true. The panel wraps `SourcePreviewView` with
    a close button (× icon) and uses `animate-fade-up` on mount. Clicking outside the panel
    or pressing Escape dismisses it.
  - The `sidecar` from `useRateSession()` is already available in `ChatPanel`; no new hook
    calls needed.

**Patterns to follow:**
- Existing `animate-fade-up`, `.card`, `border-surface-border` patterns from surrounding
  components.
- Close button pattern: `btn-ghost p-1.5` + `×` icon (see `NewSessionModal.tsx` line 129).

**Test scenarios:**
- Happy path: cell with a valid `provenance_id` in the sidecar → `SourcePreviewView` renders
  with correct `source_type`, `source_file`, and metadata.
- Edge case: cell `provenance_id` not in sidecar → panel renders with "Source reference
  unavailable for this cell" message (matches existing `SourcePreviewView` missing-data branch).
- Edge case: cell has no `provenance_id` (null/undefined) → `handleCellClick` is never called
  (existing guard in `RateTable.tsx` line 84); panel does not open.
- Interaction: clicking × dismisses the panel; subsequent cell click re-opens with new data.
- Integration: `requestSourcePreview` DOM event fired by `RateTable` → panel opens (confirms
  the listener is wired correctly end to end).

**Verification:**
- Clicking a rate cell with provenance data opens the source preview panel.
- Clicking a cell with no provenance shows the unavailable message, not an error.
- Dismissing the panel and clicking another cell opens a fresh preview.

---

- [ ] **Unit 3: Add R16 Approve & Export Button**

**Goal:** `RateTableView` renders an "Approve & Export" button when the agent phase is
`review_ready`. Clicking the button triggers the agent's approval flow, which presents the
existing `useApprovalInterrupt` confirmation dialog.

**Requirements:** R16, R19.

**Dependencies:** None. `useApprovalInterrupt` in `useAgentActions.tsx` remains unchanged.

**Files:**
- Modify: `frontend/src/components/RateTable.tsx`

**Approach:**
- Add `useRateSession` import to `RateTable.tsx`. Call it inside `RateTableView` (or pass
  `phase` as a prop from the outer `RateTable` render function which already has access to
  the CopilotKit context).
- Render a `btn-primary` "Approve & Export" button in the `RateTableView` header row,
  right-aligned alongside the existing flagged-filter button, when `phase === "review_ready"`.
  Include a checkmark icon (strokeWidth 2, w-4 h-4).
- On click, use the CopilotKit v2 message dispatch mechanism (confirm exact hook at
  implementation time — candidates: `useSendMessage` from `@copilotkit/react-core/v2`,
  or `useCoAgent` state setter) to send the approval trigger. The trigger advances the
  LangGraph graph to the approval node, which then fires `useApprovalInterrupt`.
- If the available CopilotKit v2 hook adds a visible user message to the chat, prefix it
  with a short canned string ("Approve and export the extracted rates.") rather than a
  bare internal command.

**Patterns to follow:**
- Existing button pattern in `RateTableView` header (`flaggedOnly` filter button, line 131).
- `useRateSession` call pattern in `ChatPanel` (`session/[id]/page.tsx` line 98).

**Test scenarios:**
- Happy path (no flags): phase is `review_ready`, `flagged_count === 0` → button visible,
  click triggers approval interrupt showing "N rows ready for export. No flags detected."
- Happy path (with flags): phase is `review_ready`, `flagged_count > 0` → click triggers
  approval interrupt showing flagged-row acknowledgment dialog.
- Visibility guard: phase is `extracting` or `exported` → button is not rendered.
- Integration: button click → `useApprovalInterrupt` renders → resolve("approved") →
  agent proceeds to export phase.

**Verification:**
- Button appears in the table header when and only when `phase === "review_ready"`.
- Click triggers the approval interrupt confirmation dialog in the chat.
- Approving from the dialog advances the agent to the export phase.

---

- [ ] **Unit 4: Fix R11 — Validation Flag Reasons**

**Goal:** Flagged rows in `RateTableView` display the reason for each validation flag, not
just a red left border.

**Requirements:** R11, R12.

**Dependencies:** None.

**Files:**
- Modify: `frontend/src/components/RateTable.tsx`

**Approach:**
- In the `RateTableView` row renderer, when `isFlagged` is true, add a tooltip mechanism to
  expose flag reasons. Two approaches in priority order:
  1. **Preferred (richer)**: Render a small `⚠ {flagged_count}` badge with
     `badge bg-danger/10 border-danger/20 text-danger` in the last visible cell of a flagged
     row. The badge has a `title` attribute containing all flag reasons joined by ` · `.
     On hover the native tooltip shows the reasons.
  2. **Fallback (minimal)**: Set the `<tr>` element's `title` attribute to the concatenated
     flag reasons string. Less discoverable but zero layout change.
- The validation flags array is at `row.original.validation_flags`. Map each to
  `${flag.reason} (${flag.severity})` and join.
- Add a dedicated "Flags" column only if the `data.columns` array does not already include
  a column named `flags` or `validation_flags`. If the table has many columns, injecting a
  column risks horizontal overflow — use the title/tooltip approach instead of a full column.

**Patterns to follow:**
- Existing `.badge` class usage in `RateTable.tsx` header (line 121–127).
- `row.original.validation_flags` typed as `ValidationFlagSchema[]` in `RateRowSchema`.

**Test scenarios:**
- Happy path: flagged row with `validation_flags: [{reason: "Rate out of range", severity: "error"}]`
  → flag badge visible in the row; hover reveals "Rate out of range (error)".
- Multiple flags: two flags on a row → both reasons appear in the tooltip joined by ` · `.
- Unflagged row: `validation_flags` is empty or undefined → no badge, no tooltip, no change.
- Edge case: `validation_flags` present but all have empty `reason` strings → badge still
  renders but tooltip shows empty; acceptable fallback.

**Verification:**
- Every flagged row has a visible flag indicator that, on hover, displays the reason string.
- Unflagged rows show no indicator.

---

- [ ] **Unit 5: Restyle Interrupt Dialogs in useAgentActions.tsx**

**Goal:** All interrupt UI in `useAgentActions.tsx` (plan confirmation, approval, clarifying
questions, mid-extraction pause) uses project design tokens and component classes, and the
Confirm Plan interrupt renders a structured plan summary instead of raw JSON.

**Requirements:** Consistency with design system; plan confirmation readable by actuaries.

**Dependencies:** Unit 1 (brand-300 is now defined for safe use; not strictly blocking but
good to sequence after).

**Files:**
- Modify: `frontend/src/hooks/useAgentActions.tsx`

**Approach:**
- **Token replacement** (applies throughout the file):
  - `bg-blue-*`, `border-blue-*`, `text-blue-*` → `bg-brand-*`, `border-brand-*`, `text-brand-*`
  - `bg-green-*`, `border-green-*`, `text-green-*` → `bg-success/10`, `border-success/30`,
    `text-success`
  - `bg-amber-*`, `border-amber-*`, `text-amber-*` → `bg-warning/10`, `border-warning/30`,
    `text-warning`
  - `bg-orange-*`, `border-orange-*`, `text-orange-*` → `bg-warning/10`, `border-warning/30`,
    `text-warning` (orange maps to warning in this system)
  - `bg-gray-*`, `border-gray-*`, `text-gray-*` → appropriate `surface-*` and `ink-*` tokens
- **Button replacement**: Replace all inline-styled `<button className="px-4 py-1.5 bg-*...">` 
  with `.btn-primary`, `.btn-ghost`, `.btn-danger` as appropriate:
  - Confirm action buttons → `.btn-primary`
  - Cancel / secondary buttons → `.btn-ghost`
  - "Approve Anyway" (flagged export) → `.btn-danger`
  - Reject buttons → `.btn-ghost`
- **Input replacement**: Replace `className="text-sm border border-gray-300 rounded px-2 py-1"`
  with `className="input"` throughout (corrections field, clarifying question inputs,
  mid-extraction answer input).
- **Structured plan summary** (replaces `JSON.stringify` in `usePlanConfirmation`):
  - Cast `plan` as `{ tables?: Array<{ table_id: string; rate_type: string }> }`.
  - Render a compact `<dl>` showing table count and rate type per table (matching the visual
    style of `ExtractionPlanCard` — same `.badge` and `bg-brand-50 border-brand-200 text-brand-700`
    tokens).
  - If the plan shape doesn't match the expected structure, fall back to a plain
    "N tables detected" count rather than showing raw JSON.
  - The `ExtractionPlanView` component from `ExtractionPlanCard.tsx` is NOT imported here to
    avoid a circular dependency concern; replicate the compact summary pattern inline with
    ~10 lines of JSX.
- **Container styling**: Replace `rounded-lg border border-blue-200 bg-blue-50` container
  wrappers with `card p-4` (uses the `.card` class: `bg-white rounded-xl border
  border-surface-border shadow-sm`).

**Patterns to follow:**
- `.btn-primary`, `.btn-ghost`, `.btn-danger` in `globals.css`.
- `.input` class in `globals.css`.
- `.card` and `.badge` in `globals.css`.
- `ExtractionPlanCard.tsx` badge pattern for the plan summary display.

**Test scenarios:**
- Visual: Plan confirmation dialog renders in brand colors, not raw blue Tailwind classes.
- Visual: Approval dialog (no flags) renders in success/green tones using project tokens.
- Visual: Approval dialog (with flags) renders warning styling with `.btn-danger` button.
- Visual: Clarifying questions form uses `.input` class for all text inputs.
- Functional: Plan summary renders table count and rate type badges when plan has the expected
  shape; falls back to count-only display when plan shape is unknown.
- Functional: All interrupt resolve/reject actions still fire correctly after restyling (no
  handler logic changed).

**Verification:**
- No raw `blue-*`, `green-*`, `amber-*`, `orange-*`, `gray-*` Tailwind classes remain in
  `useAgentActions.tsx` (verify with grep).
- No inline `border border-gray-300` on input elements in the file.
- Confirm Plan interrupt shows structured table summary, not a `<pre>` tag with JSON.

---

- [ ] **Unit 6: Token Corrections — FileUpload.tsx and AuthBrandPanel.tsx**

**Goal:** `FileUpload.tsx` uses project design tokens throughout; `AuthBrandPanel.tsx` uses
the now-valid `brand-300` and removes the invalid `w-4.5` class.

**Requirements:** Design system consistency; correct icon sizing in auth brand panel.

**Dependencies:** Unit 1 (brand-300 must be in Tailwind config).

**Files:**
- Modify: `frontend/src/components/FileUpload.tsx`
- Modify: `frontend/src/components/AuthBrandPanel.tsx`

**Approach — FileUpload.tsx:**
Replace all 14 off-token classes:

| Current | Replacement |
|---------|-------------|
| `text-amber-700 bg-amber-50 border-amber-200` | `text-warning bg-warning/10 border-warning/30` |
| `border-gray-200 bg-gray-50` (disabled state) | `border-surface-border bg-surface-raised` |
| `border-gray-300 hover:border-blue-400 hover:bg-blue-50` | `border-surface-border hover:border-brand-400 hover:bg-brand-50` |
| `text-gray-600` | `text-ink-muted` |
| `text-gray-400` | `text-ink-faint` |
| `text-blue-700` | `text-brand-700` |
| `bg-blue-100` | `bg-brand-100` |
| `bg-blue-500` | `bg-brand-500` |
| `text-green-700` | `text-success` |
| `text-red-600` | `text-danger` |
| `text-blue-600 underline` (Try again btn) | `text-brand-600 hover:underline text-xs` |

**Approach — AuthBrandPanel.tsx:**
- Line 34: `w-4.5 h-4.5` → `w-4 h-4`. Icon fits correctly within `w-9 h-9` container.
- `text-brand-300` (lines 54, 67) — no change needed; now resolves correctly via Unit 1.

**Patterns to follow:**
- Project token naming as defined in `frontend/tailwind.config.ts`.

**Test scenarios:**
- Test expectation: none for behavioral logic — these are pure visual/class changes. Verified
  visually: drop zone renders in brand colors on hover; upload progress bar uses `bg-brand-500`;
  error text renders in `text-danger`; AuthBrandPanel feature label text is visible (was
  invisible due to undefined `brand-300`).

**Verification:**
- No raw `gray-*`, `blue-*`, `green-*`, `red-*`, `amber-*` Tailwind classes remain in
  `FileUpload.tsx` (verify with grep).
- No `w-4\.5` class in `AuthBrandPanel.tsx`.
- Feature label text in AuthBrandPanel is visible (not transparent).

---

- [ ] **Unit 7: State Sync — Live Phase in Session Header and Dashboard Writeback**

**Goal:** (a) The session header phase indicator reflects live agent state, not stale
localStorage. (b) When agent phase changes, localStorage is updated so the dashboard shows
current badges.

**Requirements:** Correct phase display (R3 progress feedback).

**Dependencies:** None.

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx`
- Modify: `frontend/src/hooks/useRateSession.tsx`
- Modify: `frontend/src/lib/sessions.ts` (verify `updateSession` signature accepts partial)

**Approach — (a) Live phase in header:**
- In `SessionPage` (the outer component), call `useRateSession()` to get `livePhase`
  in addition to the existing `ChatPanel` call. (Both calls are safe — CopilotKit hooks are
  designed for multiple consumers.)
- Replace `const myPhase = session.phase as SessionPhase` in `SessionPage` with
  `const myPhase = (livePhase as SessionPhase) || session.phase || "idle"`.
- Note: `useRateSession` uses `useCoAgent` which requires `CopilotKitProvider` to be in the
  tree above `SessionPage`. Verify this from `session/[id]/layout.tsx`; if the provider wraps
  the page there, no structural change is needed.

**Approach — (b) Phase writeback:**
- In `useRateSession.tsx`, add a `useEffect` that fires when `phase` or `threadId` changes.
  When both are non-null, call `updateSession(threadId, { phase: phase as SessionPhase })`.
- Import `updateSession` from `@/lib/sessions`.
- This ensures that navigating to the dashboard after a session reflects the latest agent phase.

**Patterns to follow:**
- Existing `useRateSession` hook structure.
- `updateSession` in `frontend/src/lib/sessions.ts`.

**Test scenarios:**
- Happy path: agent moves from `parsing` to `plan_ready` → session header phase dot updates
  without page refresh.
- Writeback: agent phase changes to `exported` in session view → navigate to dashboard →
  session row shows "Exported" badge (not stale previous phase).
- Edge case: `threadId` is null on initial render → `updateSession` not called (guard
  prevents writing `undefined` as key).
- Edge case: `livePhase` is empty string or undefined on initial mount → falls back to
  `session.phase` from localStorage (covers pre-connection render).

**Verification:**
- Session header phase dot changes live as the agent progresses through phases.
- Dashboard badge for a session reflects the phase the agent reached, not the phase at
  session creation.

---

- [ ] **Unit 8: Icon and Accessibility Sweep**

**Goal:** Consistent icon stroke-width across all components; brand icon visually
differentiated from file-row icons; `text-[10px]` replaced with accessible size.

**Requirements:** WCAG SC 1.4.4 (resize text); design system consistency.

**Dependencies:** None.

**Files:**
- Modify: `frontend/src/components/NewSessionModal.tsx`
- Modify: `frontend/src/components/AuthBrandPanel.tsx`
- Modify: `frontend/src/app/(auth)/login/page.tsx`
- Modify: `frontend/src/app/dashboard/page.tsx`
- Modify: `frontend/src/app/session/[id]/page.tsx`

**Approach — stroke-width:**
- `NewSessionModal.tsx` line 251: upload-arrow icon `strokeWidth={1.5}` → `strokeWidth={2}`.
- All other icons in the codebase already use `strokeWidth={2}` or `strokeWidth={2.5}` (sort
  icons); no other changes needed.

**Approach — brand icon differentiation:**
- Replace the document icon path (`M9 12h6m-6 4h6m2 5H7 a2 2 0 01-2-2V5...`) in brand mark
  positions with a chart/bar-graph icon path:
  `M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z`
  (Heroicons `chart-bar` outline).
- Apply to: `AuthBrandPanel.tsx` (brand mark, line 35), `login/page.tsx` (mobile brand, line
  44), `dashboard/page.tsx` (nav brand, line 94), `session/[id]/page.tsx` (sidebar brand,
  line 183).
- Do NOT change: file-row icons in `NewSessionModal.tsx` (line 264), session list document
  dots — these correctly use the document icon for file references.

**Approach — accessible font size:**
- `session/[id]/page.tsx` lines 79 and 222: `text-[10px]` → `text-[11px]`. Two occurrences
  in the session sidebar (timeline step labels and phase sub-labels). `11px` is the minimum
  for legible small-print on retina displays; avoids the visual bloat of jumping to `text-xs`
  (12px) in a dense sidebar.

**Test scenarios:**
- Test expectation: none for behavioral logic — pure visual changes. Verified visually:
  brand icon is a chart glyph in all four locations; upload icon in modal is same weight as
  surrounding icons; sidebar labels render at `11px` without truncation.

**Verification:**
- No `strokeWidth={1.5}` remains outside of intentionally decorative contexts (grep check).
- Brand mark icon path differs from file-row icon path in all four brand mark locations.
- No `text-[10px]` in `session/[id]/page.tsx`.

---

- [ ] **Unit 9: P3 Polish — Timeline, Admin Button, Table and Modal Fixes**

**Goal:** PhaseTimeline visible from the start of a session; Admin button removed from
production UI; `ExtractionPlanCard` nested table renders without double-border artifacts;
`NewSessionModal` file list deduplicates by name.

**Requirements:** R22 (progress feedback from session start); R3 (actuary never left with
blank interface).

**Dependencies:** None.

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx`
- Modify: `frontend/src/app/dashboard/page.tsx`
- Modify: `frontend/src/components/ExtractionPlanCard.tsx`
- Modify: `frontend/src/components/NewSessionModal.tsx`

**Approach — PhaseTimeline:**
- Remove the `if (currentIdx === -1 && !["parsing",...].includes(phase)) return null;` early
  return in `PhaseTimeline`. Always render the timeline.
- Map early phases (`idle`, `uploading`, `processing`, `ready`) to show the first step
  (`parsing`) as active (or greyed if `idle`). When `phase === "uploading"` or `"processing"`,
  mark the Parse dot as pulsing blue to indicate work is happening.
- All steps not yet reached render in the `future` state (grey dot, grey line, `text-ink-faint`).

**Approach — Admin button:**
- Remove `<Link href="/admin/skill-drafts" className="btn-ghost text-xs">Admin</Link>` from
  `session/[id]/page.tsx` (line 280) and from `dashboard/page.tsx` (line 100). No replacement.
  Admin routes and page files are untouched.

**Approach — ExtractionPlanCard nested table:**
- `ExtractionPlanCard.tsx` line 52: `<table className="w-full text-xs">` →
  `<table className="w-full text-xs border-collapse">`. Eliminates doubled border between
  header and first data row in Safari and some Chromium versions.

**Approach — NewSessionModal file dedup:**
- `NewSessionModal.tsx` `handleFileDrop`: before appending to `files` state, filter out any
  incoming file whose `name` already exists in the current files array:
  `const dedupedValid = valid.filter(f => !prev.some(p => p.name === f.name));`
  This prevents duplicate React keys and prevents the same file being uploaded twice.

**Patterns to follow:**
- Existing `PhaseTimeline` step rendering logic in `session/[id]/page.tsx` lines 66–91.
- `handleFileDrop` in `NewSessionModal.tsx` lines 49–58.

**Test scenarios:**
- PhaseTimeline: `phase === "idle"` → all five steps render greyed; timeline is visible in
  the header (no null return).
- PhaseTimeline: `phase === "uploading"` → Parse step shows pulsing blue dot; remaining four
  steps are grey.
- PhaseTimeline: `phase === "exported"` → all five steps show green; behavior unchanged from
  before.
- Admin button: neither `dashboard/page.tsx` nor `session/[id]/page.tsx` render a link to
  `/admin/*` (grep check).
- ExtractionPlanCard: `border-collapse` present on inner table element (code check); visually
  no doubled border on the header row in Chrome and Safari.
- File dedup: adding the same filename twice in `NewSessionModal` → file list shows only one
  entry; React console shows no duplicate key warning.

**Verification:**
- Phase timeline is visible in the session header from the moment the session page loads.
- No admin link visible in the dashboard or session page.
- ExtractionPlanCard column header has a single hairline border above the first data row.
- Dropping the same file onto the `NewSessionModal` drop zone twice results in one file entry.

## System-Wide Impact

- **CopilotKit context requirement**: Unit 7 calls `useRateSession` in `SessionPage`. Verify
  that `CopilotKitProvider` wraps `SessionPage` (not just `ChatPanel`) in
  `session/[id]/layout.tsx` before implementing; if it wraps at layout level, no change
  needed.
- **localStorage writeback side-effect**: Unit 7 adds a `useEffect` in `useRateSession` that
  writes to localStorage on every phase change. This affects any other component that reads
  sessions from localStorage (`dashboard/page.tsx`, `session/[id]/page.tsx` sidebar session
  list). Both already re-read on mount; the writeback will be reflected on next navigation.
  No real-time sync of the dashboard session list is added — that is acceptable for v1.
- **DOM event coupling**: Units 2 and 3 both rely on DOM custom events for cross-component
  communication (`requestSourcePreview`, `approveAndExport`). This is an intentional pattern
  in this codebase (the existing `sourcePreviewResolved` event in `useAgentActions` follows
  the same approach). Ensure event names are unique and handlers are cleaned up on unmount.
- **Unchanged invariants**: `useRenderTool("renderSourcePreview")` in `SourcePreview.tsx`
  remains registered. The backend agent can still call `renderSourcePreview` to render
  a source preview in chat (e.g., proactively after a question). The new frontend-driven
  preview panel in Unit 2 is additive — it does not remove the backend-driven path.
- **Integration coverage**: The Approve & Export button (Unit 3) interacts with
  `useApprovalInterrupt` in `useAgentActions.tsx`. The interrupt must still be active and
  the LangGraph agent must be in a state that can receive the approval trigger. If the agent
  has already advanced past `review_ready` (e.g., due to a concurrent action), the button
  click is a no-op or the agent responds with a chat message — both are acceptable.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| CopilotKit v2 lacks a `useSendMessage` hook or equivalent | Confirm hook name from CopilotKit v2 API before implementing Unit 3; fall back to a DOM event that `useAgentActions` bridges to a CopilotKit action if no direct hook is available |
| `useRateSession` called in `SessionPage` requires `CopilotKitProvider` ancestor | Check `session/[id]/layout.tsx` before Unit 7; if provider is only inside `ChatPanel`'s render subtree, lift the provider to the layout level |
| Phase writeback in `useRateSession` causes unexpected re-renders on dashboard | The writeback is to localStorage (not React state); it does not cause re-renders. Dashboard reads on mount only. Risk is low |
| Structured plan summary in Unit 5 fails to parse `plan: unknown` shape | Guard with `Array.isArray(plan?.tables)` before rendering table summary; fall back to plain count display |
| Removing Admin button breaks an existing workflow the user relies on | The admin pages exist at their routes and are accessible by direct URL; only the nav link is removed. If the user actively uses admin pages, the button can be kept but given a lower-visibility style (e.g., `btn-ghost text-xs opacity-50` with a tooltip "Admin (in progress)") |

## Documentation / Operational Notes

- No environment variable or API contract changes.
- No backend changes; all fixes are frontend-only.
- After Unit 7, the `useRateSession` hook has a new localStorage side-effect. Document this
  in the hook's inline comments so future developers understand the writeback behavior.

## Sources & References

- **Origin document:** [docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md](docs/brainstorms/2026-04-21-generative-ui-chat-interface-requirements.md)
- **Origin plan:** [docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md](docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md)
- Related files: `frontend/src/components/RateTable.tsx`, `frontend/src/components/SourcePreview.tsx`, `frontend/src/hooks/useAgentActions.tsx`, `frontend/src/components/FileUpload.tsx`, `frontend/tailwind.config.ts`
