# Plan: BUG-008 — Fix Chat Regression (`threadId` silently dropped by CopilotKit v2)

**Date:** 2026-05-04  
**Bug:** BUG-008  
**Severity:** Critical  
**Affected route:** `/session/[id]` → chat input (all session states)

---

## Problem Summary

Chat is completely non-functional. Typing a message and pressing Enter clears the input, but no user message or agent reply ever appears in the conversation panel. This affects every session — both sessions with files uploaded and sessions awaiting upload.

### Confirmed non-root-causes

- The backend works correctly. Direct `POST` to `http://localhost:3000/api/copilotkit` with a properly structured `agent/run` request returns a full SSE stream with the LLM generating a response. The proxy route (`frontend/src/app/api/copilotkit/route.ts`) is also correct.
- The `chat_node` → `ingest_node` unconditional routing (the "Scenario A" hypothesis from the investigation plan) is a separate concern — the frontend bug is upstream of it and prevents any message from completing.

---

## Root Cause

`frontend/src/app/session/[id]/layout.tsx` passes `threadId={params?.id}` as a prop to `<CopilotKitProvider>`:

```tsx
// layout.tsx (current — BROKEN)
<CopilotKitProvider runtimeUrl="/api/copilotkit" threadId={params?.id}>
  {children}
</CopilotKitProvider>
```

In CopilotKit v2 (1.56.3), `CopilotKitProviderProps` does **not** include a `threadId` field. TypeScript does not error on this because the extra prop passes through JSX without a compile-time check (CopilotKit's types may use an index signature or spread). The prop is silently discarded at runtime.

The `threadId` prop belongs on `<CopilotChat>` — `CopilotChatProps` in v2 does include `threadId?: string`.

**Effect:** `CopilotChat` operates in an anonymous/default thread. When the user sends a message:
1. The `agent/run` request is sent without a stable `threadId` tied to the session UUID.
2. CopilotKit's internal state machine can't correlate the SSE response stream with any tracked conversation.
3. The response is received and discarded; conversation state stays empty.
4. From the user's perspective: input clears, panel stays blank, appears to "refresh".

**Evidence:**
- TypeScript type inspection of `node_modules/@copilotkit/react-core/dist/copilotkit-DFaI4j2r.d.mts` confirms `CopilotKitProviderProps` has no `threadId`. `CopilotChatProps` does.
- Direct curl to the backend returns a valid, complete LLM streaming response — backend is not the problem.
- Both pre-upload and post-upload sessions are broken identically, pointing to the provider-level issue rather than any upload/state issue.

---

## Fix

### Change 1 — `frontend/src/app/session/[id]/layout.tsx`

Remove the `threadId` prop from `CopilotKitProvider`.

**Before:**
```tsx
<CopilotKitProvider runtimeUrl="/api/copilotkit" threadId={params?.id}>
```

**After:**
```tsx
<CopilotKitProvider runtimeUrl="/api/copilotkit">
```

### Change 2 — `frontend/src/app/session/[id]/page.tsx`

Pass `threadId` directly to `<CopilotChat>` inside `ChatPanel`. The `session` prop already carries `session.id` (the UUID / LangGraph thread ID).

**Before** (around line 202):
```tsx
<CopilotChat
  agentId="rate_extraction_agent"
  className="h-full"
  labels={{
    modalHeaderTitle: session.name,
    welcomeMessageText: `Session ready. Ask me to extract rates from "${session.fileNames?.[0] ?? "your uploaded file"}".`,
  }}
/>
```

**After:**
```tsx
<CopilotChat
  agentId="rate_extraction_agent"
  threadId={session.id}
  className="h-full"
  labels={{
    modalHeaderTitle: session.name,
    welcomeMessageText: `Session ready. Ask me to extract rates from "${session.fileNames?.[0] ?? "your uploaded file"}".`,
  }}
/>
```

That is the complete fix — two files, minimal change.

---

## Secondary Concern: Post-Processing Chat Re-Ingest (BUG-009 candidate)

After BUG-008 is fixed, post-processing chat may expose a second issue: `chat_node` routes unconditionally to `ingest_node` whenever `s3_keys` is present in state, regardless of whether documents have already been ingested. This means typing a message after the full pipeline completes (`phase: exported`) would re-trigger `ingest_node`, restarting the pipeline.

**This is a separate bug** — it cannot be confirmed until BUG-008 is fixed and chat messages actually reach the backend. Do not include this fix in the BUG-008 PR.

If confirmed after BUG-008 is deployed, the fix in `backend/src/agent/nodes/chat.py` is:

```python
# Current — unconditional re-ingest whenever s3_keys present
if s3_keys:
    return Command(goto="ingest_node")

# Proposed — only ingest when documents not yet ingested
documents = state.get("documents", [])
if s3_keys and not documents:
    return Command(goto="ingest_node")

# Otherwise fall through to conversational LLM reply
```

The conversational LLM call for post-processing turns would need a different system prompt that includes context about extracted rates so the agent can answer questions about the data.

---

## Test Plan

### Regression tests to run after fix

| Test | Expected Result |
|------|----------------|
| Open a session (any state) → type "Hello" → press Enter | User message appears in conversation thread; agent replies within 5 s |
| Confirm agent reply content is relevant (pre-upload: guidance message; post-upload: rate context) | Reply is contextual, not blank |
| Send a second message → type "Thanks" | Second turn accumulates in thread; no reset |
| Create a new session → navigate to it → send a message | Session UUID in URL matches the thread — conversation persists if page is refreshed |
| Navigate away to dashboard → return to same session | Prior conversation turns still visible |
| Sign out → sign in → return to same session | Conversation persists (backend checkpoint via PostgreSQL) |

### Files to cover in backend unit tests

`backend/tests/test_chat_node.py` (new or extend existing):
- `test_chat_node_routes_to_ingest_when_s3_keys_and_no_documents` — confirms current routing when documents empty
- `test_chat_node_replies_conversationally_when_no_s3_keys` — pre-upload path (already exercised by BUG-007 tests if present)
- After BUG-009 fix: `test_chat_node_replies_conversationally_when_documents_present` — confirms no re-ingest on post-processing chat

---

## Implementation Checklist

- [ ] Edit `frontend/src/app/session/[id]/layout.tsx` — remove `threadId` from `CopilotKitProvider`
- [ ] Edit `frontend/src/app/session/[id]/page.tsx` — add `threadId={session.id}` to `<CopilotChat>`
- [ ] Verify TypeScript compiles with zero errors: `cd frontend && npx tsc --noEmit`
- [ ] Start dev server (`make dev`) and test manually:
  - Pre-upload session: send a message → reply appears
  - Post-upload session: send a message → reply appears (note if re-ingest triggered for BUG-009 triage)
- [ ] Update `BUGS.md` BUG-008 status to Fixed ✅ after verification
- [ ] Update Testing Summary table in `BUGS.md`
- [ ] If post-processing chat re-ingest confirmed: open BUG-009 and create follow-up plan

---

## Files Changed

| File | Change |
|------|--------|
| `frontend/src/app/session/[id]/layout.tsx` | Remove `threadId={params?.id}` from `<CopilotKitProvider>` |
| `frontend/src/app/session/[id]/page.tsx` | Add `threadId={session.id}` to `<CopilotChat>` |
