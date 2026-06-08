---
date: 2026-04-28
topic: config-fixes-and-hardening
---

# Config Fixes and Hardening

## Problem Frame

The LAI-1393 application is fully built — backend, frontend, MCP servers, and agent graph are all implemented. Three configuration gaps prevent the stack from running correctly end-to-end:

1. The frontend `.env.local` points to the wrong backend port (`8124` instead of `8123`), so all CopilotKit/AG-UI calls fail with a connection refused error.
2. `DATABASE_URL` is commented out in `backend/.env`, so the app starts in in-memory mode — sessions are lost on every restart and all admin features (skill drafts, drift alerts, synthesis log, user preferences) are broken.
3. No `CORSMiddleware` is registered in `backend/main.py`, so browser requests from `localhost:3000` are blocked by browser CORS policy even if the port is correct.

Beyond the blockers, two secondary hardening gaps make the stack fragile in local development: MCP server docker-compose services have no health checks (race condition on startup), and there is no startup validation that fails fast on missing required env vars.

---

## Requirements

**Blockers — must fix before the app works end-to-end**

- R1. `frontend/.env.local` `AGENT_URL` must be `http://localhost:8123` (currently `8124`).
- R2. `backend/.env` `DATABASE_URL` must be uncommented and set to `postgresql://agent:agent@localhost:5432/agent` so sessions are persisted and admin tables are reachable.
- R3. `backend/main.py` must register `CORSMiddleware` allowing origin `http://localhost:3000` with all methods and headers, so browser requests from the Next.js dev server are not blocked.

**Hardening — improve local dev reliability**

- R4. `docker-compose.yml` `pdf-reader-mcp` and `excel-mcp` services must define health checks so the `backend` service only starts after both MCP servers are truly ready (eliminates race-condition startup failures).
- R5. `backend/main.py` lifespan must validate required env vars (`BEDROCK_MODEL_ID`, `INPUT_BUCKET`, `OUTPUT_BUCKET`, `PDF_MCP_URL`, `EXCEL_MCP_URL`) at startup and log a clear error with the missing var name if any are absent, rather than surfacing cryptic failures on the first request.

---

## Success Criteria

- Running `make dev` (or docker-compose up) brings up all services without manual intervention.
- The frontend chat UI successfully reaches the backend agent (`/health` returns 200, CopilotKit session opens without CORS error).
- Uploading a PDF or Excel file and triggering the agent completes without session-loss errors.
- The admin dashboard (`/admin/drift-alerts`, `/admin/skill-drafts`, `/admin/skill-experiences`) loads data from PostgreSQL rather than erroring on missing DATABASE_URL.
- Stopping and restarting the backend does not lose an in-progress session (session persists in PostgreSQL).

---

## Scope Boundaries

- No new features — this is config fixes and startup hardening only.
- No changes to agent logic, graph nodes, MCP tool definitions, or frontend UI components.
- AWS credentials (`AWS_PROFILE`, IAM role) are out of scope — assumed to be working in the local dev environment already.
- Production deployment config (Aurora Serverless v2 connection strings, ECS task roles) is out of scope for this fix pass.

---

## Key Decisions

- **Fix `.env.local` directly, not via `route.ts` fallback:** The fallback already defaults to `8123`, but `.env.local` overrides it. Fixing the source is cleaner than adding override logic.
- **Use `localhost:3000` as the only allowed CORS origin for now:** Avoid `allow_origins=["*"]` — restrict to the known dev origin. Production origins are a separate concern.
- **Hardcode the DATABASE_URL default value in `.env` (uncommented):** The docker-compose postgres service uses `agent:agent@localhost:5432/agent` — this is already the correct local default, just needs uncommenting.

---

## Dependencies / Assumptions

- Docker-compose postgres service is already defined and uses credentials `agent:agent`, database `agent` on port `5432` (verified in `docker-compose.yml`).
- `backend/main.py` already imports `FastAPI` and `os` — adding `CORSMiddleware` requires only one new import from `fastapi.middleware.cors`.
- MCP servers expose HTTP endpoints suitable for docker health checks (PDF MCP on `localhost:5001`, Excel MCP on `localhost:8017`).

---

## Outstanding Questions

### Resolve Before Planning
_(none — all items are verified and decisions are made)_

### Deferred to Planning
- [Affects R4][Technical] Confirm the correct health check path for each MCP service (`/health`, `/mcp`, or another endpoint) by reading `pdf-reader-mcp/src/server.py` and the excel-mcp-server docs.
- [Affects R5][Technical] Confirm which env vars are truly required at startup vs. safely defaultable — review each node and the S3 tool to avoid false-positive startup failures.

## Next Steps
-> `/ce-plan` for structured implementation planning
