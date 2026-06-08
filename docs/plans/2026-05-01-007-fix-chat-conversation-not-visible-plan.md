---
title: "fix: Chat conversation invisible — graph rejects all messages without upload"
type: fix
status: active
date: 2026-05-01
---

# fix: Chat conversation invisible — graph rejects all messages without upload

## Overview

User messages typed into the chat panel disappear with no visible response. The
agent never produces a message the user can see, so the CopilotChat panel stays
blank. Three independent faults combine to produce this symptom: the LangGraph
graph has a single hardwired entry point that immediately errors on every
message that arrives before a file upload; the error state is never surfaced as
a chat message; and CopilotChat only renders conversation turns after it has
received at least one agent message, so the input appears to vanish entirely.

## Problem Frame

The graph topology is `START → ingest_node → plan_generation_node → …`. The
`ingest_node` is designed for file processing only. Its first action is:

```
s3_keys = state.get("s3_keys", [])
if not s3_keys:
    return {"phase": "error", "error": "No s3_keys provided …"}
```

Because `_bootstrap_agent` only writes `s3_keys` to the checkpoint *after* a
successful upload, any message sent to a fresh session (or to a session where
the upload has not yet completed) immediately hits this guard and returns
`phase: "error"` — no LLM call is made, no assistant message is emitted, and
the graph exits.

The frontend has a banner that reads the error phase (`page.tsx` lines 143-148),
but that banner does not add a visible message into the CopilotChat conversation
thread. From the user's perspective: they type, hit send, the input field clears,
and nothing appears.

## Requirements Trace

- R1. User messages must produce a visible response in the chat panel in all
  session states, including before any file is uploaded.
- R2. When no file has been uploaded, the agent must reply with a clear
  conversational message explaining that a file is required to start extraction.
- R3. After a file is uploaded, subsequent messages must trigger the full
  ingest → plan → extract workflow as before.
- R4. The existing upload-then-extract happy path must not regress.

## Scope Boundaries

- This plan does not redesign the overall workflow topology beyond adding the
  pre-upload conversational path.
- This plan does not change how the generative UI cards (SummaryCard,
  ExtractionPlanCard, RateTable) are rendered — those work correctly.
- This plan does not move session storage from localStorage to the backend.

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/graph.py:53` — hardwired `START → ingest_node` edge
- `backend/src/agent/nodes/ingest.py:36-38` — s3_keys guard that returns error
- `backend/main.py:149-160` — `_bootstrap_agent` seeds s3_keys after upload
- `frontend/src/app/session/[id]/page.tsx:105-215` — ChatPanel, CopilotChat, banner
- `frontend/src/app/session/[id]/layout.tsx:9` — CopilotKitProvider with threadId
- `frontend/src/app/api/copilotkit/route.ts` — AG-UI proxy to backend port 8123
- `backend/src/agent/state.py:17-32` — Phase enum; `Phase.IDLE = "idle"`

### Institutional Learnings

- The graph uses `LangGraphAGUIAgent` + `copilotkit_emit_state` for streaming;
  any assistant text message emitted through the standard LangChain `AIMessage`
  mechanism will appear in the CopilotChat panel automatically.
- `copilotkit_interrupt` is the HITL mechanism — it must not be called from a
  conversational fallback node, only from proper HITL nodes.

## Key Technical Decisions

- **Add a `chat_node` as the new graph entry point**: rather than changing
  `ingest_node`, insert a lightweight routing/chat node at `START`. It reads
  `s3_keys`; if empty it calls the LLM to produce a short conversational reply
  and ends the turn via `END`. If `s3_keys` is present it routes to
  `ingest_node`. This keeps `ingest_node` unchanged (R4).

- **`chat_node` uses the same Bedrock LLM as `plan_generation_node`**: reuse
  `config.bedrock_model_id` to stay consistent; a simple system prompt + the
  user's last message is sufficient — no MCP tools needed for the pre-upload
  case.

- **Graph routing via `Command`**: `chat_node` returns
  `Command(goto="ingest_node")` when s3_keys are present, or
  `Command(goto=END)` after emitting a conversational reply. This is the same
  pattern already used by `plan_confirmation_hitl_node`.

- **Do not touch the frontend banner**: the banner still shows for error and
  no-upload states — it is a secondary guard. The primary fix is that the agent
  now always sends a chat message back, so the panel is no longer blank.

- **`Phase.IDLE` is the correct phase for the pre-upload conversational turn**:
  the agent stays idle; no workflow phase is advanced.

## Open Questions

### Resolved During Planning

- *Should `chat_node` be the sole entry point for all messages?* Yes. After
  upload, `s3_keys` will be present in state (seeded by `_bootstrap_agent`),
  so `chat_node` will transparently route to `ingest_node` — preserving the
  existing workflow for subsequent messages in the same session.

- *Do we need to handle the case where `ingest_node` has already run (state has
  `documents` populated) but another message arrives?* The existing
  `plan_confirmation_hitl_node` handles re-entry after ingest correctly; this
  plan does not need to change that flow. The `chat_node` only needs to route
  when `s3_keys` is present — LangGraph resumes from the last checkpoint
  automatically for mid-workflow messages.

### Deferred to Implementation

- Exact system prompt wording for the pre-upload conversational reply (a
  short, friendly message telling the user to upload a file is sufficient).
- Whether to also handle the case of a mid-workflow user question gracefully —
  deferred; not part of the reported bug.

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for
> review, not implementation specification.*

```
Before fix:
  START → ingest_node → plan_generation_node → …
                ↑ fails silently when s3_keys = []

After fix:
  START → chat_node ──(s3_keys present)──→ ingest_node → plan_generation_node → …
                    ──(s3_keys empty)───→ [LLM reply] → END
```

The `chat_node` is the only new node. All other nodes and edges are unchanged.

## Implementation Units

- [ ] **Unit 1: Add `chat_node` to the backend graph**

  **Goal:** Create a new entry node that routes messages based on whether s3_keys
  are present, and emits a conversational LLM reply when they are not.

  **Requirements:** R1, R2, R3, R4

  **Dependencies:** None

  **Files:**
  - Create: `backend/src/agent/nodes/chat.py`
  - Modify: `backend/src/agent/graph.py`

  **Approach:**
  - `chat_node` reads `state["s3_keys"]`. If non-empty, return
    `Command(goto="ingest_node")` with no state mutation.
  - If empty, extract the last `HumanMessage` from `state["messages"]`, build a
    minimal prompt, call the Bedrock LLM (same model as `plan_generation_node`),
    append the `AIMessage` to messages, emit `phase: "idle"` via
    `copilotkit_emit_state`, and return `Command(goto=END)`.
  - In `graph.py`, replace `builder.add_edge(START, "ingest_node")` with
    `builder.add_node("chat_node", chat_node)` and
    `builder.add_edge(START, "chat_node")`. The existing
    `builder.add_edge("ingest_node", "plan_generation_node")` and all other
    edges remain unchanged.

  **Patterns to follow:**
  - `backend/src/agent/nodes/plan.py` — how `Command(goto=...)` is used for
    conditional routing from a node
  - `backend/src/agent/nodes/plan.py` — how the Bedrock LLM is instantiated
    with `config.bedrock_model_id`
  - `backend/src/agent/nodes/ingest.py` — `copilotkit_emit_state` usage pattern

  **Test scenarios:**
  - Happy path: message arrives with `s3_keys=[]` → node calls LLM, appends
    AIMessage to messages, returns `Command(goto=END)`, phase stays `"idle"`
  - Happy path: message arrives with `s3_keys=["some/key"]` → node returns
    `Command(goto="ingest_node")` immediately, no LLM call, messages unchanged
  - Edge case: `state["messages"]` is empty (first invocation with no prior
    messages) → node handles gracefully without IndexError
  - Error path: LLM call raises an exception → node catches and returns
    `{"phase": "error", "error": <message>}` (same pattern as `ingest_node`)

  **Verification:**
  - Sending a message to a fresh session (no upload) results in a visible
    assistant reply in the chat panel.
  - Sending a message after upload still triggers the full ingest → plan workflow.
  - No existing tests fail.

- [ ] **Unit 2: Expose `chat_node` in the graph module and update graph wiring**

  **Goal:** Wire `chat_node` as the sole entry point, replacing the direct
  `START → ingest_node` edge.

  **Requirements:** R3, R4

  **Dependencies:** Unit 1

  **Files:**
  - Modify: `backend/src/agent/graph.py`

  **Approach:**
  - Import `chat_node` from `src.agent.nodes.chat`.
  - Register it: `builder.add_node("chat_node", chat_node)`.
  - Replace `builder.add_edge(START, "ingest_node")` with
    `builder.add_edge(START, "chat_node")`.
  - All other existing edges remain exactly as they are. The docstring at the
    top of `graph.py` should be updated to reflect `START → chat_node` as the
    new entry.

  **Patterns to follow:**
  - Existing node registrations in `graph.py` lines 43-50.

  **Test scenarios:**
  - Test expectation: none — this unit is pure wiring; behavioral coverage is
    in Unit 1 and the integration test in Unit 3.

  **Verification:**
  - `graph.py` compiles without error when `compile_graph(checkpointer)` is
    called.
  - `builder.edges` includes `(START, "chat_node")` and not `(START, "ingest_node")`.

- [ ] **Unit 3: Integration smoke test — pre-upload chat round-trip**

  **Goal:** Verify the full path: message sent to a session with no s3_keys →
  agent returns an assistant message → chat panel would display it.

  **Requirements:** R1, R2

  **Dependencies:** Unit 1, Unit 2

  **Files:**
  - Create: `backend/tests/test_chat_node.py`

  **Approach:**
  - Use `MemorySaver` and `compile_graph` to get a compiled graph in tests
    (same pattern as other backend tests).
  - Invoke the graph with a `HumanMessage` and `s3_keys=[]`.
  - Assert the final state has at least one `AIMessage` in `messages`.
  - Assert `phase` is `"idle"` (not `"error"`).
  - Invoke the graph with `s3_keys=["fake/key"]` and mock `ingest_node` or
    patch S3 — assert routing goes to ingest, not back to END.

  **Patterns to follow:**
  - Existing tests in `backend/tests/` for graph invocation patterns.

  **Test scenarios:**
  - Integration: pre-upload message → state.messages contains AIMessage, phase
    is idle
  - Integration: post-upload routing → graph proceeds to ingest_node (not END)
  - Edge case: empty messages list → no crash

  **Verification:**
  - `pytest backend/tests/test_chat_node.py -v` passes.

- [ ] **Unit 4: Remove the misleading no-upload banner guard (optional cleanup)**

  **Goal:** Once `chat_node` ensures the agent always replies, the conditional
  banner in `ChatPanel` that says "No file uploaded yet" is no longer the
  user's only feedback. Simplify or remove it to avoid duplicate messaging.

  **Requirements:** R1

  **Dependencies:** Unit 1, Unit 2

  **Files:**
  - Modify: `frontend/src/app/session/[id]/page.tsx`

  **Approach:**
  - At `page.tsx:143-149`, the banner renders when `!hasUpload`. After this fix,
    the agent itself tells the user what to do. The banner can be removed
    entirely, or kept only for the `isError` case (not the `!hasUpload` case).
  - Decision: keep the `isError` branch of the banner (it shows agent errors),
    remove only the `!hasUpload` branch so the chat panel alone carries that
    messaging.

  **Patterns to follow:**
  - Existing conditional rendering in `ChatPanel` in `page.tsx`.

  **Test scenarios:**
  - Happy path: fresh session with no upload → no "No file uploaded" banner
    shown, chat panel shows agent message instead
  - Happy path: session in error phase → error banner still shows

  **Verification:**
  - The "No file uploaded yet" text does not appear in the rendered DOM for a
    fresh session.
  - The error banner still renders when `phase === "error"`.

## System-Wide Impact

- **Interaction graph:** `chat_node` sits at `START`; it is the new gate for
  every message. The HITL nodes, extraction node, and export node are
  unaffected — they are only reachable after `ingest_node` succeeds.
- **Error propagation:** Pre-upload errors now surface as conversational AI
  messages rather than silent `phase: "error"` state. Post-ingest errors still
  propagate via `phase: "error"` as before.
- **State lifecycle risks:** `chat_node` must not mutate `s3_keys`, `documents`,
  or `phase` when routing to `ingest_node` — it must pass state through
  unchanged so ingest begins with a clean slate.
- **API surface parity:** No API surface changes. The `/upload-complete`
  bootstrap endpoint and the AG-UI `POST /` endpoint are unchanged.
- **Integration coverage:** The critical cross-layer scenario is: message →
  `chat_node` routes to `ingest_node` → `ingest_node` reads `s3_keys` from
  state → plan generation follows. This must be validated in Unit 3.
- **Unchanged invariants:** The `ingest_node`, `plan_generation_node`, HITL
  nodes, `extraction_node`, and `export_node` are not modified. The
  `_bootstrap_agent` mechanism that seeds s3_keys after upload is unchanged.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `chat_node` LLM call adds latency to the first message in every session | The LLM path only executes when `s3_keys` is empty (pre-upload). After upload, `chat_node` returns `Command(goto="ingest_node")` immediately with no LLM call. |
| LangGraph `Command(goto=END)` from a non-HITL node may not stream the AIMessage correctly via AG-UI | Verify in Unit 3 that messages are present in final state; if streaming is an issue, append the AIMessage to `state["messages"]` before returning so it is part of the checkpoint. |
| AWS Bedrock cold-start in the test environment | Unit 3 should mock the Bedrock call or use a low-cost test model invocation; the live integration test can be marked for skipping in CI if Bedrock is not available. |

## Sources & References

- Related code: `backend/src/agent/nodes/ingest.py:36-38`
- Related code: `backend/src/agent/graph.py:53`
- Related code: `backend/main.py:149-160`
- Related code: `frontend/src/app/session/[id]/page.tsx:143-149`
- Related code: `backend/src/agent/nodes/plan.py` (Command routing pattern)
