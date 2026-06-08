# Frontend E2E Test Log — LAI-1393

Tests live at `frontend/tests/e2e/full_flow.spec.ts` (Playwright).

---

## How to Run

```bash
# From project root — make sure backend + frontend are running first
make dev

# Run all E2E tests (headless)
cd frontend && npx playwright test

# Run headed (see browser)
cd frontend && npx playwright test --headed

# Run only the full flow test with extended timeout
cd frontend && npx playwright test tests/e2e/full_flow.spec.ts --headed --timeout=180000

# Run only a single test by name
cd frontend && npx playwright test -g "dashboard loads"
```

**Prerequisites:**
- `make dev` running (backend :8123, frontend :3000)
- `USE_INLINE_PDF=true` in `backend/.env`
- AWS credentials available (for Test 5 — Bedrock call is real)
- No real S3 needed — presigned PUT is intercepted

---

## Test Suite (as of 2026-05-20)

| # | Test name | What it verifies | Requires backend? |
|---|-----------|-----------------|-------------------|
| 1 | Login page renders and accepts credentials | Login form → dashboard redirect | No |
| 2 | Dashboard loads with new session button | Dashboard renders for auth'd user | No |
| 3 | New session button creates session and navigates | Click → `/session/<id>` | No |
| 4 | Session page renders CopilotChat | Chat textarea visible after mount | Yes (CopilotKit connect) |
| 5 | Full agent flow | Upload → plan confirm → approve → download link | Yes (Bedrock) |

---

## Run Log

### 2026-05-20 — Initial run after triple-useAgent fix + chat_node guard fix

**Env:**
- Backend: `make backend` (localhost:8123, USE_INLINE_PDF=true, MemorySaver)
- Frontend: `make frontend` (localhost:3000)
- AWS: Bedrock us-east-1, claude-sonnet-4-6

**Command:**
```bash
cd frontend && npx playwright test --headed
```

**Results:**

| Test | Status | Notes |
|------|--------|-------|
| Login page renders | PENDING | |
| Dashboard loads | PENDING | |
| New session navigates | PENDING | |
| Session page renders chat | PENDING | |
| Full agent flow | PENDING | Requires live Bedrock |

> Update this table after each run. Copy the block and add a new date heading.

---

## Known Issues

| Issue | Workaround |
|-------|-----------|
| Test 5 flaky if Bedrock cold-starts > 45s | Re-run; plan_generation_node retries up to 4 rounds |
| File input not visible in headless | Test exposes it via `page.evaluate` before `setInputFiles` |
| CopilotKit attachment button label varies | Test falls back to direct `input[type=file]` targeting |

---

## Updating This Log

After each test run, add a new date section above with:
- The command used
- Pass/fail per test
- Any errors seen and what was changed to fix them
