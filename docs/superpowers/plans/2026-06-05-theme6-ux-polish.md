# Theme 6 — UX Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four UX polish items: (1) shimmer animation on running agent steps, (2) Tool Result Block via `useRenderTool` for the `extract_rates` summary, (3) dynamic chat input placeholder per phase, (4) phase timeline dots verification.

**Architecture:**
- Shimmer: CSS `@keyframes` sweep animation in `globals.css`, applied via a CSS class to the step label `<span>` when `status === "running"`. No Framer Motion needed — framer-motion is not installed.
- Tool Result Block: CopilotKit `useRenderTool` hook registered in `layout.tsx` for `renderRateTable` tool calls — renders a collapsible summary card (status: Pending→Running→Completed, row count, table count, duration). Per `copilotkit-develop` skill: `useRenderTool` receives `{ status, parameters, result }`.
- Dynamic placeholder: `useInterruptAwareInput` already implements per-interrupt placeholders. The missing case is "Pipeline running" (no interrupt active but `running === true`). Wire `running` into `InterruptAwareInput` so it reads `useRateSession` running state.
- Phase timeline: already implemented in `page.tsx` via `PhaseTimeline` component. Verify it covers all 5 steps and the dots turn green correctly.

**Tech Stack:** Next.js 16 / React 19 / CopilotKit 1.56.3 / TypeScript / CSS (no Framer Motion)

---

## Gaps Covered

| Gap | Description |
|-----|-------------|
| C1 | Tool Result Block via `useRenderTool` for extract_rates |
| F14 | Shimmer on running agent steps |
| F15 | Phase timeline dots verification |
| F16 | Dynamic chat input placeholder |

---

## File Map

| File | Change |
|------|--------|
| `frontend/src/app/globals.css` | Add `@keyframes shimmer` + `.shimmer-text` class |
| `frontend/src/components/AgentStepsPanel.tsx` | Apply shimmer class to running step labels |
| `frontend/src/app/session/[id]/layout.tsx` | Register `useRenderTool` for `renderRateTable` tool call result block |
| `frontend/src/hooks/useInterruptAwareInput.ts` | Add "Pipeline running" placeholder case |
| `frontend/src/components/InterruptAwareInput.tsx` | Pass `running` prop through to placeholder logic |
| `frontend/src/app/session/[id]/page.tsx` | Wire `running` into `InterruptAwareInput`; verify PhaseTimeline |

---

## Task 1: Shimmer animation on running steps (F14)

**Files:**
- Modify: `frontend/src/app/globals.css`
- Modify: `frontend/src/components/AgentStepsPanel.tsx`
- Test: TypeScript check

- [ ] **Step 1: Add shimmer keyframes to globals.css**

In `frontend/src/app/globals.css`, add at the end of the file:

```css
/* Shimmer animation for running agent step labels */
@keyframes shimmer-sweep {
  0%   { background-position: -200% center; }
  100% { background-position:  200% center; }
}

.shimmer-text {
  background: linear-gradient(
    90deg,
    var(--ink-muted) 25%,
    #fff          50%,
    var(--ink-muted) 75%
  );
  background-size: 200% auto;
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
  animation: shimmer-sweep 1.6s linear infinite;
}
```

- [ ] **Step 2: Apply shimmer class to running step labels in AgentStepsPanel.tsx**

In `frontend/src/components/AgentStepsPanel.tsx`, find the step label `<span>`:

```typescript
              <span className={step.status === "done" ? "text-ink-muted" : "text-ink"}>
                {step.label}
              </span>
```

Replace with:

```typescript
              <span className={
                step.status === "running"
                  ? "shimmer-text"
                  : step.status === "done"
                  ? "text-ink-muted"
                  : "text-ink"
              }>
                {step.label}
              </span>
```

- [ ] **Step 3: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -10
```
Expected: 0 errors.

---

## Task 2: Tool Result Block via useRenderTool (C1)

**Context:** Per the `copilotkit-develop` skill, `useRenderTool` registers a renderer for a named tool call. When the agent calls `renderRateTable`, CopilotKit tracks the tool call lifecycle: `status` transitions from `"executing"` → `"complete"`. We render a collapsible summary block showing row count, table count, and status.

This is SEPARATE from the `RateTable` card rendered in the tool-call message branch of `MessageRenderer`. The Tool Result Block is the collapsible metadata summary that appears AS the tool call result in the CopilotKit message thread — it wraps the actual card.

However, looking at the current architecture: `renderRateTable` is already handled in `MessageRenderer` (`position="before" && message.role="tool"`) — CopilotKit renders our custom component there. `useRenderTool` would compete with this. 

**Correct approach:** Use `useRenderTool` for a DIFFERENT tool name — `extractRates` (or `extract_rates`) — which is the extraction summary (rows extracted, tables, duration). This is purely informational and shows the extraction result before the approval card. The backend should emit a `copilotkit_emit_tool_call(name="extractRates", args={...})` after extraction completes.

Since adding a new backend emission is needed, this task has two parts:

**Part A — Backend:** In `extraction_node`, after the `renderRateTable` tool call, emit a summary tool call:
```python
await copilotkit_emit_tool_call(
    config,
    name="extractRates",
    args={
        "status": "success",
        "total_rows": validation_result.get("total_rows", len(atoms)),
        "tables": len(tables_in_plan),
        "flagged_count": validation_result.get("flagged_count", 0),
    },
)
```

**Part B — Frontend:** Register `useRenderTool` in `layout.tsx`:
```typescript
useRenderTool({
  name: "extractRates",
  render: ({ status, args }) => {
    const a = args as { status?: string; total_rows?: number; tables?: number; flagged_count?: number };
    const executing = status === "executing";
    return (
      <div className="mx-4 my-1 flex items-center gap-3 px-3 py-2 rounded-lg border border-surface-border bg-surface-raised text-xs text-ink-muted">
        <svg className={`w-3.5 h-3.5 shrink-0 ${executing ? "text-brand-500 animate-spin" : "text-success"}`}
          fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          {executing
            ? <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            : <polyline points="20 6 9 17 4 12" />
          }
        </svg>
        <span className="font-medium">
          {executing ? "Extracting…" : `Extracted ${a.total_rows ?? 0} rows · ${a.tables ?? 1} table${(a.tables ?? 1) !== 1 ? "s" : ""}`}
        </span>
        {!executing && (a.flagged_count ?? 0) > 0 && (
          <span className="badge bg-warning/10 border-warning/30 text-warning text-[0.65rem]">{a.flagged_count} flagged</span>
        )}
        {!executing && (
          <span className="badge bg-success/10 border-success/30 text-success text-[0.65rem]">Complete</span>
        )}
      </div>
    );
  },
}, []);
```

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Modify: `frontend/src/app/session/[id]/layout.tsx`
- Test: TypeScript check + backend tests

- [ ] **Step 1: Add extractRates emission in extract.py**

After the `copilotkit_emit_tool_call(config, name="renderRateTable", ...)` call, add:

```python
            await copilotkit_emit_tool_call(
                config,
                name="extractRates",
                args={
                    "status": "success",
                    "total_rows": validation_result.get("total_rows", len(atoms)),
                    "tables": len(table_entries),
                    "flagged_count": validation_result.get("flagged_count", 0),
                },
            )
```

- [ ] **Step 2: Register useRenderTool in layout.tsx**

In `frontend/src/app/session/[id]/layout.tsx`:

1. Import `useRenderTool` from `@copilotkit/react-core/v2`
2. Add the `useRenderTool` call inside `MessageRenderer` (it's a hook — must be at component top level, not inside conditionals). Actually `useRenderTool` is a module-level hook that must be called outside `MessageRenderer`. Create a separate component `AgentToolRenderer` inside layout.tsx and render it inside `SessionLayout`.

```typescript
function AgentToolRenderer() {
  useRenderTool({
    name: "extractRates",
    render: ({ status, args }) => {
      const a = (args ?? {}) as { status?: string; total_rows?: number; tables?: number; flagged_count?: number };
      const executing = status === "executing";
      return (
        <div className="mx-4 my-1 flex items-center gap-3 px-3 py-2 rounded-lg border border-surface-border bg-surface-raised text-xs text-ink-muted">
          <svg className={`w-3.5 h-3.5 shrink-0 ${executing ? "text-brand-500 animate-spin" : "text-success"}`}
            fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
            {executing
              ? <path strokeLinecap="round" strokeLinejoin="round" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
              : <polyline points="20 6 9 17 4 12" />
            }
          </svg>
          <span className="font-medium">
            {executing ? "Extracting…" : `Extracted ${a.total_rows ?? 0} rows · ${a.tables ?? 1} table${(a.tables ?? 1) !== 1 ? "s" : ""}`}
          </span>
          {!executing && (a.flagged_count ?? 0) > 0 && (
            <span className="badge bg-warning/10 border-warning/30 text-warning text-[0.65rem]">{a.flagged_count} flagged</span>
          )}
          {!executing && (
            <span className="badge bg-success/10 border-success/30 text-success text-[0.65rem]">Complete</span>
          )}
        </div>
      );
    },
  }, []);
  return null;
}
```

Then add `<AgentToolRenderer />` inside `SessionLayout` > `InterruptBridgeProvider` > `CopilotKitProvider`.

- [ ] **Step 3: Check useRenderTool import**

```bash
grep -o "useRenderTool" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend/node_modules/@copilotkit/react-core/dist/v2/index.d.ts" 2>/dev/null | head -3
```

If `useRenderTool` is not exported from `@copilotkit/react-core/v2`, check available exports and use the closest equivalent.

- [ ] **Step 4: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -20
```

- [ ] **Step 5: Run backend tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -8
```

---

## Task 3: Dynamic chat placeholder + pipeline running state (F16)

**Context:** `useInterruptAwareInput` already handles per-interrupt placeholders. Missing: when no interrupt is active but `running === true`, show "Processing… ask me anything about the extraction". Currently it falls through to the generic "Ask me about the extraction…" placeholder regardless of running state.

Also fix the `"Pipeline running"` → correct placeholder from the spec:

| State | Placeholder |
|-------|-------------|
| No documents | "Upload a rate card (PDF/Excel) to get started…" |
| `clarifyQuestions` active | "Type your answer or use the card above…" |
| `confirmExtractionPlan` active | "Type a correction or confirm using the card…" |
| `approveAndExport` active | "Type 'approve' to export, or ask me about the extracted rates…" |
| Pipeline running (no interrupt) | "Processing… ask me anything about the extraction" |
| After export (phase=exported) | "Extraction complete. Ask me about the results or start a new session." |
| Default | "Ask me about the extraction, request changes, or click + to upload…" |

**Files:**
- Modify: `frontend/src/hooks/useInterruptAwareInput.ts`
- Modify: `frontend/src/components/InterruptAwareInput.tsx`
- Modify: `frontend/src/app/session/[id]/page.tsx`
- Test: TypeScript check

- [ ] **Step 1: Update getPlaceholder to accept running and phase**

In `frontend/src/hooks/useInterruptAwareInput.ts`, update `getPlaceholder`:

```typescript
export function getPlaceholder(
  action: string | null,
  hasDocuments: boolean,
  running?: boolean,
  phase?: string,
): string {
  if (action === "confirmExtractionPlan")
    return "Type a correction or confirm using the card…";
  if (action === "approveAndExport")
    return "Type 'approve' to export, or ask me about the extracted rates…";
  if (action === "clarifyQuestions")
    return "Type your answer or use the card above…";
  if (action === "askExtractionPreferences")
    return "Type your preferences or use the form above…";
  if (running)
    return "Processing… ask me anything about the extraction";
  if (phase === "exported")
    return "Extraction complete. Ask me about the results or start a new session.";
  if (!hasDocuments)
    return "Upload a rate card (PDF/Excel) to get started, or ask what I can do…";
  return "Ask me about the extraction, request changes, or click + to upload…";
}
```

Update `useInterruptAwareInput` to accept `running` and `phase`:

```typescript
export function useInterruptAwareInput(hasDocuments: boolean, running?: boolean, phase?: string) {
  const { getActive } = useInterruptBridge();
  const placeholder = getPlaceholder(getActive()?.action ?? null, hasDocuments, running, phase);
  // ... rest unchanged
}
```

- [ ] **Step 2: Update InterruptAwareInput props**

In `frontend/src/components/InterruptAwareInput.tsx`, update `Props`:

```typescript
interface Props extends CopilotChatInputProps {
  hasDocuments: boolean;
  running?: boolean;
  phase?: string;
}
```

Update usage:
```typescript
export function InterruptAwareInput({ hasDocuments, running, phase, onSubmitMessage, ...rest }: Props) {
  const { placeholder } = useInterruptAwareInput(hasDocuments, running, phase);
  // ...
}
```

And `makeInterruptAwareInput`:
```typescript
export function makeInterruptAwareInput(hasDocuments: boolean, running: boolean, phase: string): InputSlotComponent {
  function WrappedInput(props: CopilotChatInputProps) {
    return <InterruptAwareInput {...props} hasDocuments={hasDocuments} running={running} phase={phase} />;
  }
  // ... Object.assign unchanged
}
```

- [ ] **Step 3: Update ChatPanel to pass running and phase**

In `frontend/src/app/session/[id]/page.tsx`, in `ChatPanel`, update `inputComponent`:

```typescript
  const inputComponent = useMemo(
    () => makeInterruptAwareInput(hasDocuments, running, effectivePhase),
    [hasDocuments, running, effectivePhase],
  );
```

- [ ] **Step 4: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -20
```
Expected: 0 errors.

---

## Task 4: Phase timeline verification (F15)

**Context:** The `PhaseTimeline` component already exists in `page.tsx`. Verify it:
1. Shows all 5 steps: Parse → Plan → Extract → Review → Export
2. Dots turn green when phase completes (not just pulses blue while active)
3. Intermediate phases (e.g. `plan_generating`) map correctly to the Plan dot

This is a verification task — read the current `PhaseTimeline` implementation and confirm it matches the spec. If gaps exist, fix them.

**Files:**
- Read/verify: `frontend/src/app/session/[id]/page.tsx` (PhaseTimeline component, lines 53–117)
- Test: TypeScript check

- [ ] **Step 1: Read and verify PhaseTimeline**

Read `frontend/src/app/session/[id]/page.tsx` lines 53–117. Check:
- `TIMELINE_STEPS` has exactly 5 entries: `parsing`, `plan_ready`, `extracting`, `review_ready`, `exported`
- `done` logic: `stepIdx < effectiveIdx` — a dot turns green when a later phase is active
- `PHASE_TO_TIMELINE_IDX` maps `plan_generating` → Plan dot and `exporting` → Export dot
- `approved` phase maps to `review_ready` dot being active (via the `active` condition in the component)

- [ ] **Step 2: Fix any gaps found**

If `TIMELINE_STEPS` is missing any of the 5 steps, or if `done` logic is wrong (dot doesn't turn green after phase passes), fix the component.

- [ ] **Step 3: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -10
```

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| F14: Shimmer on running steps | Task 1 |
| C1: Tool Result Block via useRenderTool | Task 2 |
| F16: Dynamic placeholder per phase/state | Task 3 |
| F15: Phase timeline 5 dots verified | Task 4 |

### 2. Placeholder scan
No TBD or vague steps.

### 3. Type consistency
- `getPlaceholder(action, hasDocuments, running?, phase?)` — all callers updated in Task 3
- `makeInterruptAwareInput(hasDocuments, running, phase)` — signature change in Task 3, call site updated in page.tsx
- `useRenderTool` render function — `args` typed as `unknown` cast inline in Task 2
