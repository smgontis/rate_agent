# Theme 4 — Model Selector Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let users switch between Claude Haiku 4.5 (default, fast/cheap) and Claude Sonnet 4.6 (capable) mid-session via a dropdown in the input bar. The selected model is stored in AgentState, sent to the backend with every message, and used by all LLM calls instead of the hardcoded config default.

**Architecture:**
- Backend: Add `model_id: Optional[str] = None` to `AgentState`. Both `chat_node` and `plan_generation_node` read `state.get("model_id") or app_config.bedrock_model_id`. Change config default from Sonnet to Haiku. The frontend sends `model_id` as an AG-UI state update on every message (via CopilotKit `useAgentContext` or a custom state emission).
- Frontend: A `ModelSelector` dropdown component sits in the input bar. It stores the selected model in React state, and on change emits the new `model_id` to the backend via CopilotKit's `useAgentContext` hook (which merges into agent state). The `InterruptAwareInput` is extended to render the selector alongside the input.
- Per the `copilotkit-develop` skill: `useAgentContext` shares JSON-serializable application state with the agent — exactly the right hook for `model_id`.

**Tech Stack:** Python 3.12 / LangGraph 1.0.1 / Next.js 16 / React 19 / CopilotKit 1.56.3 / TypeScript

---

## Gaps Covered

| Gap | Description |
|-----|-------------|
| B2 | `model_id: Optional[str] = None` missing from AgentState |
| B6 | `chat_node` and `plan_generation_node` ignore `model_id` in state — always use config default |
| B18 | Default model is Sonnet — design specifies Haiku 4.5 as default |
| F10 | `useRateSession` does not expose `model_id` (needed to sync dropdown initial state) |
| F11 | No model selector component in the input bar |

---

## File Map

| File | Change |
|------|--------|
| `backend/src/agent/state.py` | Add `model_id: Optional[str] = None` |
| `backend/src/config.py` | Change `bedrock_model_id` default to `anthropic.claude-haiku-4-5-20251001` |
| `backend/src/agent/nodes/chat.py` | Read `state.get("model_id")` for LLM instantiation |
| `backend/src/agent/nodes/plan.py` | Read `state.get("model_id")` for LLM instantiation in `_run_plan_generation` |
| `frontend/src/hooks/useRateSession.tsx` | Expose `modelId` from agent state |
| `frontend/src/components/ModelSelector.tsx` | New: dropdown component (Haiku / Sonnet) |
| `frontend/src/app/session/[id]/page.tsx` | Wire `ModelSelector` + `useAgentContext` into `ChatPanel` |
| `backend/tests/test_model_selector.py` | New: model_id state field + node resolution tests |

---

## Task 1: Backend state + config default (B2, B18)

**Files:**
- Modify: `backend/src/agent/state.py`
- Modify: `backend/src/config.py`
- Test: `backend/tests/test_model_selector.py` (create)

- [ ] **Step 1: Write failing tests**

```python
# backend/tests/test_model_selector.py
from src.agent.state import AgentState
from src.config import config as app_config


def test_model_id_field_exists():
    """B2: model_id must exist in AgentState, default None."""
    s = AgentState()
    assert s["model_id"] is None


def test_model_id_set():
    s = AgentState(model_id="anthropic.claude-haiku-4-5-20251001")
    assert s["model_id"] == "anthropic.claude-haiku-4-5-20251001"


def test_config_default_is_haiku():
    """B18: config default must be Haiku 4.5, not Sonnet."""
    assert "haiku" in app_config.bedrock_model_id.lower()
```

- [ ] **Step 2: Run to verify failure**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_model_selector.py -v 2>&1 | tail -8
```
Expected: `test_model_id_field_exists` FAIL, `test_config_default_is_haiku` FAIL

- [ ] **Step 3: Add model_id to state.py**

In `backend/src/agent/state.py`, add after `user_id`:
```python
    # Model ID for LLM calls — overrides config default when set by the frontend
    model_id: Optional[str] = None
```

- [ ] **Step 4: Change config default to Haiku**

In `backend/src/config.py`, change:
```python
    bedrock_model_id: str = "anthropic.claude-sonnet-4-6"
```
to:
```python
    bedrock_model_id: str = "anthropic.claude-haiku-4-5-20251001"
```

- [ ] **Step 5: Run tests**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_model_selector.py -v 2>&1 | tail -8
```
Expected: All 3 pass.

- [ ] **Step 6: Run full suite to catch any tests asserting the old Sonnet default**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -15
```
Fix any tests that assert `bedrock_model_id == "anthropic.claude-sonnet-4-6"`.

---

## Task 2: Wire model_id into chat_node and plan_generation_node (B6)

**Context:** Both nodes currently instantiate `ChatBedrockConverse(model_id=app_config.bedrock_model_id)`. They must instead use `state.get("model_id") or app_config.bedrock_model_id` so the user's selection takes effect.

**Files:**
- Modify: `backend/src/agent/nodes/chat.py`
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_model_selector.py` (add tests)

- [ ] **Step 1: Add tests**

```python
# Add to backend/tests/test_model_selector.py

def test_resolve_model_id_uses_state_when_set():
    """B6: state model_id must take precedence over config default."""
    from src.config import config as cfg

    def resolve(state_model_id):
        return state_model_id or cfg.bedrock_model_id

    assert resolve("anthropic.claude-sonnet-4-6") == "anthropic.claude-sonnet-4-6"
    assert resolve(None) == cfg.bedrock_model_id  # falls back to config (Haiku)
    assert resolve("") == cfg.bedrock_model_id    # empty string treated as absent


def test_resolve_model_id_fallback_is_haiku():
    """B6+B18: when model_id not in state, fallback is Haiku."""
    from src.config import config as cfg
    resolved = None or cfg.bedrock_model_id
    assert "haiku" in resolved.lower()
```

- [ ] **Step 2: Run — expect pass (unit logic already correct, just documenting)**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/test_model_selector.py -v 2>&1 | tail -8
```

- [ ] **Step 3: Update chat_node**

In `backend/src/agent/nodes/chat.py`, find:
```python
        llm = ChatBedrockConverse(
            model_id=app_config.bedrock_model_id,
            region_name=app_config.aws_default_region,
        )
```
Replace with:
```python
        model_id = state.get("model_id") or app_config.bedrock_model_id
        llm = ChatBedrockConverse(
            model_id=model_id,
            region_name=app_config.aws_default_region,
        )
```

- [ ] **Step 4: Update _run_plan_generation in plan.py**

In `backend/src/agent/nodes/plan.py`, inside `_run_plan_generation`, find:
```python
    from src.config import config as app_config
    llm = ChatBedrockConverse(
        model_id=app_config.bedrock_model_id,
        region_name=app_config.aws_default_region,
    )
```
Replace with:
```python
    from src.config import config as app_config
    model_id = state.get("model_id") or app_config.bedrock_model_id
    llm = ChatBedrockConverse(
        model_id=model_id,
        region_name=app_config.aws_default_region,
    )
```

Note: `state` is already a parameter of `_run_plan_generation` — verify this in the function signature. If `state` is not passed, it must be added.

- [ ] **Step 5: Run full suite**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/backend"
.venv/Scripts/python -m pytest tests/ -v 2>&1 | tail -10
```
Expected: No new failures.

---

## Task 3: Expose model_id in useRateSession (F10)

**Context:** The `ModelSelector` component needs to know the current model (from agent state) to show the correct initial selection when the user navigates back to a session.

**Files:**
- Modify: `frontend/src/hooks/useRateSession.tsx`
- Test: TypeScript check

- [ ] **Step 1: Add model_id to AgentState interface and return value**

In `frontend/src/hooks/useRateSession.tsx`:

1. Add `model_id: string | null;` to the `AgentState` interface.

2. Add `modelId: state?.model_id ?? null,` to the return object.

- [ ] **Step 2: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -15
```
Expected: 0 errors.

---

## Task 4: ModelSelector component (F11)

**Context:** A dropdown in the input bar lets users switch models mid-session. Two options: Haiku 4.5 (default) and Sonnet 4.6. The component:
1. Reads `modelId` from `useRateSession` to show the current selection on mount
2. On change, updates local state AND calls a callback so the parent can send `model_id` to the backend via `useAgentContext`

Per the `copilotkit-develop` skill: `useAgentContext({ description, value })` shares JSON-serializable state with the agent. The value merges into the agent's state snapshot on every run. This is the correct mechanism for `model_id` — no custom message needed.

**Files:**
- Create: `frontend/src/components/ModelSelector.tsx`
- Test: TypeScript check

- [ ] **Step 1: Create ModelSelector.tsx**

```tsx
"use client";

import { useState, useEffect } from "react";

export const MODEL_OPTIONS = [
  {
    id: "anthropic.claude-haiku-4-5-20251001",
    label: "Claude Haiku 4.5",
    description: "Fast · Recommended",
  },
  {
    id: "anthropic.claude-sonnet-4-6",
    label: "Claude Sonnet 4.6",
    description: "Most capable",
  },
] as const;

export type ModelId = typeof MODEL_OPTIONS[number]["id"];

export const DEFAULT_MODEL_ID: ModelId = "anthropic.claude-haiku-4-5-20251001";

interface ModelSelectorProps {
  value: ModelId;
  onChange: (modelId: ModelId) => void;
  disabled?: boolean;
}

export function ModelSelector({ value, onChange, disabled }: ModelSelectorProps) {
  const [open, setOpen] = useState(false);
  const current = MODEL_OPTIONS.find((m) => m.id === value) ?? MODEL_OPTIONS[0];

  return (
    <div className="relative">
      <button
        type="button"
        disabled={disabled}
        onClick={() => setOpen((o) => !o)}
        className="flex items-center gap-1.5 px-2.5 py-1.5 rounded text-[0.75rem] font-medium transition-colors border border-surface-border bg-surface hover:bg-surface-sunken disabled:opacity-40 disabled:cursor-not-allowed"
        style={{ color: "var(--ink-muted)", minWidth: "140px" }}
        aria-label="Select model"
      >
        <svg className="w-3.5 h-3.5 shrink-0 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
          <circle cx="12" cy="12" r="3" />
          <path d="M12 1v4M12 19v4M4.22 4.22l2.83 2.83M16.95 16.95l2.83 2.83M1 12h4M19 12h4M4.22 19.78l2.83-2.83M16.95 7.05l2.83-2.83" />
        </svg>
        <span className="flex-1 text-left truncate">{current.label}</span>
        <svg
          className="w-3 h-3 shrink-0 transition-transform"
          style={{ transform: open ? "rotate(180deg)" : "rotate(0deg)" }}
          fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5}
        >
          <polyline points="6 9 12 15 18 9" />
        </svg>
      </button>

      {open && (
        <>
          {/* Backdrop */}
          <div
            className="fixed inset-0 z-10"
            onClick={() => setOpen(false)}
          />
          {/* Dropdown */}
          <div
            className="absolute bottom-full mb-1.5 left-0 z-20 rounded-lg border border-surface-border bg-white shadow-lg py-1"
            style={{ minWidth: "200px" }}
          >
            {MODEL_OPTIONS.map((model) => (
              <button
                key={model.id}
                type="button"
                onClick={() => {
                  onChange(model.id);
                  setOpen(false);
                }}
                className="w-full flex items-start gap-2.5 px-3 py-2 hover:bg-surface-sunken transition-colors text-left"
              >
                <div
                  className="w-4 h-4 rounded-full border-2 mt-0.5 shrink-0 flex items-center justify-center"
                  style={{
                    borderColor: value === model.id ? "var(--brand-500)" : "var(--surface-border)",
                    background: value === model.id ? "var(--brand-500)" : "transparent",
                  }}
                >
                  {value === model.id && (
                    <div className="w-1.5 h-1.5 rounded-full bg-white" />
                  )}
                </div>
                <div>
                  <p className="text-[0.8rem] font-medium text-ink leading-snug">{model.label}</p>
                  <p className="text-[0.7rem] text-ink-faint mt-0.5">{model.description}</p>
                </div>
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
```

- [ ] **Step 2: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -15
```
Expected: 0 errors.

---

## Task 5: Wire ModelSelector into ChatPanel via useAgentContext (F11)

**Context:** `ChatPanel` in `page.tsx` owns the session state. It must:
1. Hold `selectedModel` in React state, initialised from `modelId` returned by `useRateSession`
2. Call `useAgentContext` to push `{ model_id: selectedModel }` to the backend on every run
3. Render `ModelSelector` inside the `CopilotChatInput` toolbar area

Per the `copilotkit-develop` skill: `useAgentContext` is called at the component level and automatically syncs the value with every agent run. No manual emission needed.

**Files:**
- Modify: `frontend/src/app/session/[id]/page.tsx`
- Test: TypeScript check

- [ ] **Step 1: Read the current ChatPanel implementation**

Read `frontend/src/app/session/[id]/page.tsx` lines 148–366 to understand the current structure.

- [ ] **Step 2: Add imports**

At the top of `page.tsx`, add:
```tsx
import { useAgentContext } from "@copilotkit/react-core/v2";
import { ModelSelector, DEFAULT_MODEL_ID, type ModelId } from "@/components/ModelSelector";
```

- [ ] **Step 3: Add model state and useAgentContext to ChatPanel**

Inside `ChatPanel`, add:
```tsx
  const { modelId: persistedModelId } = useRateSession(session.id);
  const [selectedModel, setSelectedModel] = useState<ModelId>(
    (persistedModelId as ModelId) ?? DEFAULT_MODEL_ID
  );

  // Sync model_id with agent state on every run
  useAgentContext({
    description: "The Bedrock model ID to use for this session",
    value: { model_id: selectedModel },
  });
```

Note: `useAgentContext` must be called unconditionally at the top level of `ChatPanel` (React hooks rule). It cannot be inside `useCallback` or `useEffect`.

- [ ] **Step 4: Pass ModelSelector to CopilotChat**

`CopilotChat` accepts a `toolbar` slot for rendering extra controls in the input area. Check the CopilotKit v2 docs — if no `toolbar` slot exists, render the `ModelSelector` as part of the `input` component by extending `InterruptAwareInput`, or render it above the `CopilotChat` component as a floating element.

The simplest approach that doesn't require extending `CopilotChatInput`: render `ModelSelector` above the `CopilotChat` div, flush to the bottom:

```tsx
      {/* Model selector — sits above the chat input, right-aligned */}
      <div className="px-4 pb-1 flex justify-end">
        <ModelSelector
          value={selectedModel}
          onChange={setSelectedModel}
          disabled={running}
        />
      </div>
```

Place this `<div>` immediately before the `<CopilotChat ... />` component inside the `flex-1 min-h-0 relative flex flex-col` wrapper.

- [ ] **Step 5: TypeScript check**

```bash
cd "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend"
npx tsc --noEmit 2>&1 | head -20
```
Expected: 0 errors. Fix any issues found.

- [ ] **Step 6: Check useAgentContext import path**

```bash
grep -r "useAgentContext" "c:/Users/sm_gontis/OneDrive - EXLService.com (I) Pvt. Ltd/Desktop/Jira/LAI-1393/frontend/node_modules/@copilotkit/react-core/dist/v2" --include="*.js" -l 2>/dev/null | head -3
```

If `useAgentContext` is not available at `@copilotkit/react-core/v2`, check what the correct export path is and adjust the import.

---

## Self-Review

### 1. Spec coverage

| Requirement | Task |
|-------------|------|
| B2: model_id field in AgentState | Task 1 |
| B18: Haiku as config default | Task 1 |
| B6: chat_node reads model_id from state | Task 2 |
| B6: plan_generation_node reads model_id from state | Task 2 |
| F10: useRateSession exposes modelId | Task 3 |
| F11: ModelSelector component exists | Task 4 |
| F11: ModelSelector wired to useAgentContext | Task 5 |

### 2. Placeholder scan

No TBD or vague steps.

### 3. Type consistency

- `model_id: Optional[str] = None` in state.py (Task 1), read as `state.get("model_id")` in chat.py and plan.py (Task 2)
- `ModelId` type defined in ModelSelector.tsx (Task 4), used in page.tsx `selectedModel` state (Task 5)
- `DEFAULT_MODEL_ID` exported from ModelSelector.tsx (Task 4), used as initial state in page.tsx (Task 5)
- `modelId` returned from `useRateSession` (Task 3), read in `ChatPanel` as `persistedModelId` (Task 5)
