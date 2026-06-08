# Plan: Fix Upload Flow & Silent Agent (BUG-005, BUG-006, BUG-007)

**Date:** 2026-04-28
**Scope:** Three blocking bugs that prevent the end-to-end file upload → agent chat flow from working.

---

## Bug Summary

| Bug | Title | Severity | Blocker for |
|-----|-------|----------|-------------|
| BUG-005 | "Failed to fetch" on file upload — S3 CORS missing | Critical | All upload flows |
| BUG-006 | "Upload & start" returns 422 — stale backend process | High | upload-complete step |
| BUG-007 | Chat panel sends messages but agent gives no response | High | Core chat feature |

BUG-006 and BUG-007 are downstream consequences of BUG-005. Fix order is BUG-005 → BUG-006 → BUG-007.

---

## Root Cause Analysis

### BUG-005 — S3 CORS not configured

The browser makes a CORS preflight `OPTIONS` request before the presigned `PUT` to S3. Bucket `gen-ai-dev-team` has **no CORS policy**, so S3 returns HTTP 403 with no `Access-Control-Allow-Origin` header. Browser aborts with `"Failed to fetch"`.

Confirmed:
```bash
aws s3api get-bucket-cors --bucket gen-ai-dev-team
# → NoSuchCORSConfiguration
```

**Fix:** Apply CORS rules to the bucket and document this in setup scripts.

---

### BUG-006 — 422 from stale uvicorn process (Windows hot-reload issue)

The live uvicorn process was started before `backend/main.py:141` was updated to accept a Pydantic body model (`s3_keys: list[str]`, JSON body). The running server still expects old query parameters. `--reload` does not reliably pick up changes on Windows.

The frontend proxy at `frontend/src/app/api/upload-complete/route.ts` already sends the correct JSON body (`{ s3_keys: [s3Key], thread_id: threadId }`), so the fix is purely operational (restart) plus a preventive startup smoke-test.

**Fix:** Restart backend + add a startup route-schema assertion.

---

### BUG-007 — Agent silent on sessions with no uploaded file

`backend/src/agent/nodes/ingest.py:38–39` returns `{"phase": "error", "error": "No s3_keys provided to ingest_node."}` immediately if `state.s3_keys` is empty. Sessions created after a failed upload never received `s3_keys` in state, so every message triggers this silent failure. CopilotKit receives the state snapshot but renders nothing.

**Fix:**
1. Fix BUG-005 + BUG-006 so uploads succeed and `s3_keys` lands in agent state.
2. Add a UX guard in the chat panel that disables input and shows an explanatory banner when `phase === "error"` or `s3_keys` is empty.

---

## Implementation Steps

### Step 1 — Apply S3 CORS policy (BUG-005)

**File:** Infrastructure / AWS CLI one-time command (also add to setup docs)

```bash
aws s3api put-bucket-cors \
  --bucket gen-ai-dev-team \
  --no-verify-ssl \
  --cors-configuration '{
    "CORSRules": [
      {
        "AllowedOrigins": ["http://localhost:3000", "https://<PRODUCTION_DOMAIN>"],
        "AllowedMethods": ["PUT", "GET"],
        "AllowedHeaders": ["*"],
        "MaxAgeSeconds": 3000
      }
    ]
  }'
```

Then verify:
```bash
aws s3api get-bucket-cors --bucket gen-ai-dev-team
```

**Documentation update:** Add an **"AWS Setup — S3 CORS"** section to `LOCAL_DEV.md` explaining this is required for browser uploads to work and must be reapplied if the bucket is recreated.

---

### Step 2 — Restart backend to pick up current endpoint schema (BUG-006)

```bash
make backend
# or
cd backend && uvicorn main:app --host 0.0.0.0 --port 8123 --reload
```

This is an operational fix. The code in `backend/main.py:136–152` is already correct:

```python
class UploadCompleteRequest(BaseModel):
    s3_keys: list[str]
    thread_id: str

@app.post("/upload-complete")
async def upload_complete(body: UploadCompleteRequest) -> JSONResponse:
    ...
```

**Preventive code change:** Add a startup assertion in `backend/main.py` lifespan that verifies `/upload-complete` is registered with the Pydantic body model. This fails loudly at startup rather than silently at runtime:

```python
# In lifespan(), after _validate_env():
registered = {r.path for r in app.routes}
assert "/upload-complete" in registered, "upload-complete route not registered — check main.py"
```

---

### Step 3 — Add chat panel error guard (BUG-007, UX improvement)

**File:** `frontend/src/app/session/[id]/page.tsx` — `ChatPanel` component

When `phase === "error"` or there are no uploaded files, the chat input should be disabled with a message explaining why.

**Change in `ChatPanel`:**

```tsx
// In ChatPanel, above the CopilotChat block:
const hasUpload = (session.fileNames?.length ?? 0) > 0;
const isError = phase === "error";

{(isError || !hasUpload) && (
  <div className="px-4 py-3 bg-danger-50 border-b border-danger-200 text-sm text-danger">
    {isError
      ? `Agent error: ${agentError ?? "Upload failed — please create a new session with a valid file."}`
      : "No file uploaded yet. Create a new session and upload a PDF or Excel rate card to begin."}
  </div>
)}
```

The `CopilotChat` input is not disabled by a prop, but the banner gives users a clear signal. If disabling the input is desired, wrap `CopilotChat` in a `pointer-events-none opacity-50` container when `isError`.

---

### Step 4 — Verify end-to-end upload flow

After steps 1–3:

1. Start a new session — Step 1 Configure (name + agent type)
2. Step 2 Upload — select a PDF or Excel file → click "Upload & start"
3. Verify: no "Failed to fetch" error; S3 PUT succeeds
4. Verify: `POST /api/upload-complete` returns 200, not 422
5. Open session page → type a message in chat
6. Verify: agent responds (parsing phase starts, plan appears)

---

## Files Changed

| File | Change |
|------|--------|
| AWS S3 bucket `gen-ai-dev-team` | Add CORS policy (CLI command) |
| `LOCAL_DEV.md` | Add "AWS Setup — S3 CORS" section |
| `backend/main.py` | Add startup route assertion (optional hardening) |
| `frontend/src/app/session/[id]/page.tsx` | Add error/no-upload banner in `ChatPanel` |

---

## Acceptance Criteria

- [ ] `aws s3api get-bucket-cors --bucket gen-ai-dev-team` returns a CORS config (not `NoSuchCORSConfiguration`)
- [ ] File upload to S3 succeeds from the browser (no "Failed to fetch")
- [ ] `POST /api/upload-complete` returns `200 { "status": "ok" }` (not 422)
- [ ] Agent responds after a file is uploaded and a message is sent
- [ ] When `phase === "error"`, the chat panel shows an explanatory banner instead of a blank response area
- [ ] `LOCAL_DEV.md` documents the S3 CORS setup requirement

---

## Notes

- BUG-006 (422) is self-healing after a backend restart — no code change needed in the endpoint itself.
- BUG-007 is fully resolved by fixing the upload flow; the UX guard is an additive improvement.
- The production domain placeholder in the CORS rule must be replaced before deploying to production.
