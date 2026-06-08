# E2E Test Runbook — LAI-1393

**Purpose:** Step-by-step procedure for running the login-to-chat-input end-to-end flow.
Update the **Status** column as each step completes — never redo a completed step in the same test run.

---

## Pre-flight checklist

Run these before opening a browser:

```bash
# 1. Docker infra (postgres, PDF MCP, Excel MCP)
docker ps --format "{{.Names}}\t{{.Status}}" | grep -E "postgres|pdf|excel"

# 2. Backend
curl -s http://localhost:8123/health        # → {"status":"ok"}

# 3. Frontend
curl -s http://localhost:3000 | head -1     # → <!DOCTYPE html>

# 4. S3 CORS (must be set once per bucket lifetime)
aws s3api get-bucket-cors --bucket gen-ai-dev-team --no-verify-ssl
# → must NOT return "NoSuchCORSConfiguration"
# If missing, run: (see LOCAL_DEV.md → "AWS Setup — S3 CORS")
```

If backend or frontend are not running:
```bash
make dev        # starts infra + backend (port 8123) + frontend (port 3000)
```

---

## Test steps

| # | Action | Expected result | Status |
|---|--------|-----------------|--------|
| 01 | Open http://localhost:3000 | Login page renders — EXL logo, email + password fields, "Sign in" button | ✅ Done |
| 02 | Sign in with `ntest@test.com` / password | Redirect to `/dashboard` — "New session" button visible, sessions sidebar present | ✅ Done |
| 03 | Click "New session" | Modal opens — Step 1 "Configure" with session name field and agent type dropdown | ✅ Done |
| 04 | Enter session name (e.g. "HVWL E2E Test") and click Next | Step 2 "Upload" appears — drag-and-drop zone + "Upload & start" button | ✅ Done |
| 05 | Drop `HVWL_CV-Rates.xlsx` (or any test file) into the upload zone | File listed with name and size; "Upload & start" button activates | ✅ Done |
| 06 | Click "Upload & start" | No "Failed to fetch"; modal closes; dashboard shows new session card | ✅ Done |
| 07 | Click the new session card | Navigates to `/session/[id]`; timeline shows **Parse** dot pulsing | ✅ Done |
| 08 | Wait for Parse to complete | **Parse** dot turns green; timeline advances to **Plan** (orange pulse) | ✅ Done |
| 09 | Type a message in chat input and send (e.g. "What extraction plan did you come up with?") | Send button activates; message appears in chat; agent starts responding | ⬜ In progress |
| 10 | Wait for agent plan response | Plan card appears in chat OR agent text describes the extraction plan; **Plan** dot turns green | ⬜ Pending |
| 11 | Confirm the plan (approve or send "looks good") | Timeline advances to **Extract** (orange pulse) | ⬜ Pending |
| 12 | Wait for extraction to complete | **Extract** dot turns green; rate table visible in UI; timeline at **Review** | ⬜ Pending |
| 13 | Approve extraction in Review HITL card | Timeline advances to **Export** | ⬜ Pending |
| 14 | Wait for export to complete | **Export** dot turns green; download link appears | ⬜ Pending |
| 15 | Click download link | CSV file downloads successfully | ⬜ Pending |

---

## Known issues & workarounds

| Issue | Symptom | Fix |
|-------|---------|-----|
| BUG-005 (fixed) | "Failed to fetch" on upload | S3 CORS must be applied — see pre-flight step 4 |
| BUG-006 (fixed) | 422 on upload-complete | Restart backend with `make backend` |
| BUG-007 (fixed) | Agent silent on chat | Fixed by completing upload; error banner shows if session has no file |
| Context overflow (API 400: tool_use.name >200 chars) | Claude Code session itself hits Bedrock's 200-char tool name limit after ~198 messages | Start a **new** Claude Code conversation; do NOT re-do completed steps — check this table first |
| Stale backend (Windows --reload) | New routes/endpoints not picked up | Run `make backend` to restart |

---

## Resuming a partial run

1. Check the **Status** column above — find the first ⬜ step.
2. Verify services are running (pre-flight).
3. Check the most recent screenshot in the project root (`t01-*.png` … `t15-*.png`) to confirm actual browser state.
4. Navigate directly to the URL for the in-progress step — do not restart from login unless step 01/02 is the first ⬜.

Current partial state (as of 2026-04-30): Steps 01–08 complete. Session "HVWL E2E Test 2" exists at `/session/[id]` with Parse done and Plan phase active. Next: send message in chat (step 09).

---

## Screenshot naming convention

Take one screenshot per step, named `t{NN}-{description}.png` and save to the project root.

Example: `t09-plan-response.png`, `t10-plan-confirmed.png`
