# BUGS v3

> Document tracking known bugs, environment issues, and open defects.

---

## BUG-V3-001 — User avatar misaligned with message bubble

**Status:** Fixed → Superseded by BUG-V3-003

**Symptom:**
On a new session, sending a message like "Hi" showed the user avatar (dark blue circle with person icon) and "You" label **left-aligned**, while the CopilotKit user bubble rendered on the **right**.

**Resolution:**
Avatar and "You" label were removed entirely in favour of a clean bubble-only layout (see BUG-V3-003).

---

## BUG-V3-002 — Copy icon appears on user messages with extra spacing

**Status:** Fixed

**Symptom:**
Each user chat message showed a "copy" icon button. Even when visually hidden by an earlier CSS rule (`display: none`), the element still occupied space, creating an awkward gap beside the bubble.

**Root cause:**
The existing rule `[data-testid="copilot-copy-button"] { display: none; }` lacked `!important`, so CopilotKit's own specificity could override it. It also didn't zero out width/height/padding/margin, leaving layout space behind.

**Fix:**
- [frontend/src/app/globals.css](frontend/src/app/globals.css) — multi-selector rule covering `data-testid`, aria-label variants, and the `[data-copilotkit]` scope. Added `!important` and zeroed out width, height, padding, and margin to fully collapse the element.

---

## BUG-V3-003 — User/AI avatar redesign

**Status:** Fixed

**Symptom:**
- User avatars and "You" label were cluttering the chat and misaligning with CopilotKit's built-in bubble layout
- No assistant avatar was present — assistant messages looked bare

**Resolution:**
- Removed all user-side avatars and labels — user messages render as clean right-aligned bubbles
- Added custom robot SVG icon as assistant avatar, rendered via the CopilotKit `before` slot on each assistant message, positioned absolutely (zero-height wrapper) so it floats left beside the message text without pushing content down
- Assistant message content indented `3rem` via CSS to clear the avatar

**Files changed:**
- [frontend/src/app/session/[id]/layout.tsx](frontend/src/app/session/%5Bid%5D/layout.tsx) — `RobotAvatar` component, removed `UserIcon`/`AIIcon`, updated `MessageRenderer`
- [frontend/src/app/globals.css](frontend/src/app/globals.css) — `padding-left: 3rem` on `[data-testid="copilot-assistant-message"]`

---

## BUG-V3-004 — "Thought for N seconds" thinking disclosure visible

**Status:** Investigated — Not reproducible / Not applicable

**Symptom:**
CopilotKit's default "Thought for N seconds ∨" collapsible disclosure was visible above assistant messages, including a sparkle icon.

**Investigation (verified via Playwright live DOM inspection):**
The backend model is **Claude Haiku 4.5 via AWS Bedrock**, which does **not** emit thinking/reasoning tokens. CopilotKit's `role="reasoning"` message is therefore **never present in the DOM**. The sparkle icon seen in earlier screenshots was CopilotKit's built-in `copilot-loading-cursor` streaming dot.

**Fix applied:**
- [frontend/src/app/globals.css](frontend/src/app/globals.css) — hidden `[data-testid="copilot-loading-cursor"]` and all activity indicator variants to eliminate the streaming dot
- Safety net CSS `[data-message-id]:not([data-testid]):not([data-copilotkit])` added to hide the reasoning block if a future model with thinking tokens is used
- Dead code removed: `role="reasoning"` shimmer slot in `MessageRenderer` (never triggered)

**Note:** If the backend model is switched to one that emits thinking tokens (e.g. Claude Sonnet with extended thinking), the "Thought for N seconds" block will be hidden and a "Thinking…" shimmer indicator should be re-implemented.

---

## BUG-V3-006 — Model selector outside prompt input / input too small

**Status:** Fixed

**Symptom:**
- Model selector ("Claude Haiku 4.5") rendered as a floating chip **outside and above** the prompt input box
- Prompt input was a single-row compact pill with very little height — hard to type in
- No bottom spacing between the pill and the viewport edge

**Root cause:**
The `InterruptAwareInput` component rendered a separate toolbar div above `CopilotChatInput` for the model selector. CopilotKit's default single-row layout left no room for a bottom action bar.

**Fix:**
- [frontend/src/components/InterruptAwareInput.tsx](frontend/src/components/InterruptAwareInput.tsx) — switched from the `addMenuButton` slot to CopilotKit's `children` render prop for full layout control. New two-row pill: textarea (top row, `minHeight: 72px`) + action bar with `+` / model selector / send button (bottom row). Added `pb-4` bottom spacing so the pill sits clear of the viewport edge.
- [frontend/src/components/ModelSelector.tsx](frontend/src/components/ModelSelector.tsx) — added `inline` prop: ghost style (no border, `bg-transparent`), shortened label (strips "Claude " prefix → e.g. "Haiku 4.5").

---

## BUG-V3-007 — ingest_node routes back to chat_node in same turn (skips user intent wait)

**Status:** Fixed

**Symptom:**
After uploading a file, the agent immediately jumped to plan generation without waiting for the user to state their extraction intent. The message sequence showed "Got it — analysing…" right after parse, with no pause for the user.

**Root cause:**
`graph.py` had `builder.add_edge("ingest_node", "chat_node")` — a static edge. Per LangGraph fundamentals, static edges always fire. So in one single run: `chat_node → ingest_node → chat_node (again)`. The second `chat_node` saw `documents` populated and `HumanMessage` ("get rates for give file") still as `messages[-1]`, so it routed directly to `plan_generation_node` — skipping the HITL park entirely.

**Fix:**
- [backend/src/agent/graph.py](backend/src/agent/graph.py) — changed `builder.add_edge("ingest_node", "chat_node")` to `builder.add_edge("ingest_node", END)`. Graph now parks after parse and waits for the next user message.

---

## BUG-V3-008 — Parse ack and "Documents ready" messages not persisted in checkpoint

**Status:** Fixed

**Symptom:**
The parse ack ("I've received 1 file…") and "Documents are ready" messages streamed visibly during the run but disappeared after the run ended. They never appeared in the message history on page reload.

**Root cause:**
`copilotkit_emit_message()` fires a streaming CUSTOM event in the SSE stream but does **not** write to `state["messages"]`. The LangGraph persistence layer only checkpoints what is returned in `Command(update={"messages": [...]})` or the node return dict. Confirmed via SSE trace: `MESSAGES_SNAPSHOT` had 0 of the 3 emitted messages.

**Fix:**
- [backend/src/agent/nodes/chat.py](backend/src/agent/nodes/chat.py) — added `AIMessage(ack)` to `Command(update={"messages": [...]})` alongside `emit_message` so the ack is both streamed and checkpointed.
- [backend/src/agent/nodes/ingest.py](backend/src/agent/nodes/ingest.py) — added `"messages": [AIMessage(ready_msg)]` to the return dict so "Documents are ready" persists.

---

## BUG-V3-009 — Summary card / clarification card / plan card / rate table not rendering

**Status:** Fixed

**Symptom:**
After parse completes, the summary card did not appear. After plan generation, the clarification card and plan card did not appear. After extraction, the rate table did not appear.

**Root cause (confirmed via SSE trace):**
`copilotkit_manually_emit_tool_call` fires a streaming CUSTOM event but **never creates a durable tool message in the checkpoint**. The final `MESSAGES_SNAPSHOT` contains zero tool messages. The frontend `MessageRenderer` was waiting for `message.role === "tool"` with matching `message.name`, which never arrived.

The state snapshots DO contain `render_summary_card` / `render_extraction_plan` / `render_rate_table` correctly — these arrive via `STATE_SNAPSHOT` and are accessible via `useRateSession()`.

**Fix:**
- [frontend/src/app/session/[id]/layout.tsx](frontend/src/app/session/%5Bid%5D/layout.tsx) — removed the dead `role="tool"` rendering block entirely. Cards now render from state in the `after/assistant` slot via `summaryCard`, `extractionPlan`, `rateTable` from `useRateSession()`. A module-level anchor map (`_cardAnchors`) locks each card to the first assistant message where its state becomes available, preventing cards from jumping to newer messages as the conversation grows.

---

## BUG-V3-010 — plan_generation_node crashes to start_over_node

**Status:** Fixed

**Symptom:**
When the user sends an extraction intent, `plan_generation_node` routes to `start_over_node` instead of `plan_clarification_hitl_node`. Session phase resets to idle. Error in state: `'"question"'`.

**Root cause (confirmed via full traceback):**
`SYSTEM_PROMPT.format()` in `_run_plan_generation` (plan.py line 769) threw `KeyError: '"question"'`. The prompt template in `prompts/plan.py` line 261 contained a JSON example with unescaped braces:

```python
# WRONG — Python's .format() treats {" as a format placeholder
instead: e.g. {"question": "Skill 'cfo_a100' mapped column 3 incorrectly..."}
```

Python's `.format()` sees `{"question"` and looks for a kwarg named `"question"` — which doesn't exist → `KeyError`. The exception was caught by `plan_generation_node`'s broad `except Exception` and forwarded to `start_over_node` as `error=str(exc)` = `'question'` (after `json.dumps` → `'"question"'`).

**Fix:**
- [backend/src/agent/prompts/plan.py](backend/src/agent/prompts/plan.py) — escaped `{` → `{{` and `}` → `}}` on the JSON example line so `.format()` treats it as a literal brace.

**Impact:** This blocked every plan generation attempt — clarification card, plan card, rate table, and export were all unreachable.

---

## BUG-V3-011 — Agent steps panel appears on wrong message / wrong position

**Status:** Fixed

**Symptom:**
The "Agent is working… / N steps completed" panel attached to the wrong assistant message and appeared below the assistant text instead of above it.

**Root cause:**
Steps were anchored to `isLastAssistant` in the `before` slot (above text), so they appeared visually above the message they belonged to. CopilotKit renders `before` ABOVE the bubble. Steps should appear BELOW the text they describe. Also `agentSteps` persisted in state across turns, causing steps to reappear on old messages.

**Fix:**
- [frontend/src/app/session/[id]/layout.tsx](frontend/src/app/session/%5Bid%5D/layout.tsx) — moved agent steps panel from the `before` slot to the `after` slot (below the assistant bubble), guarded by `isLastAssistant && running`. The `running` guard ensures steps only show during the active run and disappear once the turn completes.

---

## BUG-V3-005 — Black dot appears briefly before LLM reply

**Status:** Fixed

**Symptom:**
A small black dot appeared in the left column immediately after sending a message, before the LLM response text arrived. It then disappeared once the reply streamed in.

**Root cause:**
CopilotKit renders a `[data-testid="copilot-loading-cursor"]` animated pulse dot while the assistant message is streaming but has no content yet. The earlier CSS hide rule was missing `!important` and didn't cover the top-level selector without `[data-copilotkit]` scope.

**Fix:**
- [frontend/src/app/globals.css](frontend/src/app/globals.css) — added `[data-testid="copilot-loading-cursor"]` as a top-level selector (without scope prefix) alongside all `animate-pulse-cursor` class variants, all with `display: none !important`.
