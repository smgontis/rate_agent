---
title: "fix: Config Fixes and Startup Hardening"
type: fix
status: active
date: 2026-04-28
origin: docs/brainstorms/2026-04-28-config-fixes-and-hardening-requirements.md
---

# fix: Config Fixes and Startup Hardening

## Overview

Five configuration gaps prevent the LAI-1393 stack from running end-to-end. Three are immediate blockers (wrong backend port in frontend env, database persistence disabled, missing CORS middleware). Two are reliability hardening items (MCP service health checks, startup env-var validation). All fixes are config or light code changes — no agent logic, graph nodes, or UI components are touched.

## Problem Frame

The application is fully implemented but not runnable in its current state:
- Frontend `.env.local` points to port `8124` instead of the backend's port `8123`, so every AG-UI/CopilotKit call fails with connection refused.
- `DATABASE_URL` is commented out in `backend/.env`, so the lifespan falls back to in-memory checkpointing — sessions are lost on restart and all admin endpoints error.
- `CORSMiddleware` is missing from `backend/main.py`, so browser requests from `localhost:3000` are blocked before they reach any route.
- MCP docker-compose services have no health checks, so the backend can start before MCPs are ready.
- No startup validation exists; missing `INPUT_BUCKET`/`OUTPUT_BUCKET` produce silent boto3 errors on first request rather than a clear startup message.

Additionally, the docker-compose backend service maps port `8000:8000` while `main.py` binds `8123` — a pre-existing mismatch that must be fixed for the docker-compose path to work at all.

*Primary local dev path is `make dev` (native uvicorn). Docker-compose is a secondary path that must also be corrected. `DATABASE_URL` hostname `localhost` is correct for `make dev`; for docker-compose the postgres service hostname is `postgres`.*

(see origin: docs/brainstorms/2026-04-28-config-fixes-and-hardening-requirements.md)

## Requirements Trace

- R1. `AGENT_URL` in `frontend/.env.local` corrected to `http://localhost:8123`
- R2. `DATABASE_URL` uncommented in `backend/.env`; docker-compose backend port mapping corrected; `backend/.env.docker` added for containerised path with `postgres` hostname
- R3. `CORSMiddleware` registered in `backend/main.py` for `http://localhost:3000`; headers and methods enumerated
- R4. `docker-compose.yml` pdf-reader-mcp and excel-mcp services get TCP-level health checks; backend `depends_on` upgraded to `service_healthy`
- R5. `backend/main.py` lifespan validates `INPUT_BUCKET` and `OUTPUT_BUCKET` (hard fail — empty string causes silent boto3 error) and logs a warning for `BEDROCK_MODEL_ID`, `PDF_MCP_URL`, `EXCEL_MCP_URL` (all have safe in-code defaults)

## Scope Boundaries

- No changes to agent logic, graph nodes, MCP tool definitions, or frontend UI components
- AWS credentials (`AWS_PROFILE`, IAM role) are out of scope — assumed working locally
- Production Aurora Serverless v2 / ECS config is out of scope for this pass
- Admin endpoint authentication/authorization is out of scope — local dev only, network-boundary protected

### Deferred to Separate Tasks

- Admin endpoint access control: separate task before any staging/production deployment
- CORS origins for staging/production: revisit before first non-local deployment

## Context & Research

### Relevant Code and Patterns

- `backend/main.py` — FastAPI app, lifespan context manager, `add_langgraph_fastapi_endpoint`; `uvicorn.run` at bottom uses `port=8123`
- `backend/src/agent/tools/mcp_config.py:11-12` — `PDF_MCP_URL` and `EXCEL_MCP_URL` default to `localhost:5001/mcp` and `localhost:8017/mcp` respectively
- `backend/src/agent/nodes/plan.py:43` — `BEDROCK_MODEL_ID` defaults to `'anthropic.claude-sonnet-4-6'`
- `backend/src/agent/tools/s3.py:33,59,77` — `INPUT_BUCKET` and `OUTPUT_BUCKET` default to `""`, which silently produces malformed boto3 requests
- `pdf-reader-mcp/src/server.py:217` — FastMCP runs on port `5001`, exposes only `/mcp` (streamable-http); no `/health` route
- `docker-compose.yml` — postgres service already has a `healthcheck` (pg_isready); backend `depends_on` uses `service_started` for MCPs; port mapping is `8000:8000`
- `frontend/src/app/api/copilotkit/route.ts` — reads `process.env.AGENT_URL`, fallback `http://localhost:8123`
- `backend/.env` — line 9 is `# DATABASE_URL=postgresql://agent:agent@localhost:5432/agent`

### Institutional Learnings

- Document review confirmed: FastMCP (used by both MCPs) exposes only `/mcp`; a `/health` HTTP probe would return 404 and permanently block startup. TCP socket probe is the correct approach.
- `asyncpg` was missing from `backend/pyproject.toml` dependencies despite being imported in `main.py` lines 163 and 184 — already fixed in doc-review phase.

## Key Technical Decisions

- **TCP health check, not HTTP:** FastMCP mounts only `/mcp`; a GET `/health` probe returns 404. A Python TCP socket probe (`socket.create_connection`) correctly validates that the server is accepting connections without requiring a custom health route in the MCP code.
- **Hard fail on INPUT_BUCKET/OUTPUT_BUCKET, warn on others:** `BEDROCK_MODEL_ID`, `PDF_MCP_URL`, `EXCEL_MCP_URL` each have in-code defaults that allow the service to start in a degraded-but-functional state. `INPUT_BUCKET` and `OUTPUT_BUCKET` default to `""`, which causes a silent boto3 error — these must cause a startup failure with a clear message.
- **Separate `.env.docker` for containerised path, wired via `env_file` directive:** Rather than complicating the single `.env` file, `backend/.env.docker` contains the full containerised config with `postgres` as the DATABASE_URL host. Critically, `docker-compose.yml`'s `env_file` directive for the backend service is changed from `./backend/.env` to `./backend/.env.docker` — without this change, the file is created but never loaded and the postgres hostname fix is inert. The native-path `backend/.env` is unchanged.
- **Docker-compose backend port corrected to `8123:8123`:** The `8000:8000` mapping was wrong; aligning it with `main.py`'s actual bind port is a correctness fix.
- **CORS `allow_headers` and `allow_methods` enumerated:** The AG-UI streaming endpoint sends `Content-Type` and `Accept` headers and triggers OPTIONS preflight. Wildcard headers and methods are required — scope is already restricted to one origin (`localhost:3000`), so wildcard headers/methods are safe.
- **Log only var names, not values:** Startup validation logs the name of any missing var, never its value, to prevent secrets appearing in log output.
- **Excel MCP `uvx` availability:** The current `excel-mcp` command is `pip install excel-mcp-server && uvx excel-mcp-server ...`. `uvx` is the CLI for the `uv` package manager and is NOT included in `python:3.12-slim`. Without installing `uv` first, the container crashes before binding port 8017. Fix: `pip install uv excel-mcp-server && uvx excel-mcp-server ...`.
- **Excel MCP start_period:** `pip install uv excel-mcp-server` runs at container startup and can take 30–90 seconds. The health check must use a long `start_period` (120s) to avoid false failures during install.

## Open Questions

### Resolved During Planning

- **What health check path do MCP servers expose?** Resolved: FastMCP exposes only `/mcp` (streamable-http handler). No `/health` route. Use TCP socket probe.
- **Which env vars are truly required at startup?** Resolved: `INPUT_BUCKET` and `OUTPUT_BUCKET` are required (empty string default → silent boto3 error). `BEDROCK_MODEL_ID`, `PDF_MCP_URL`, `EXCEL_MCP_URL` are warn-only (all have in-code defaults).
- **Backend docker-compose port mapping?** Resolved: `main.py` binds `8123`; docker-compose mapped `8000:8000`. Must be corrected to `8123:8123`.
- **DATABASE_URL hostname in docker-compose?** Resolved: `localhost` is correct for `make dev` (native). For docker-compose path, hostname must be `postgres` (the service name). Separate `.env.docker` documents the containerised config.

### Resolved During Planning (doc-review pass)

- **`.env.docker` wiring:** The original plan created `backend/.env.docker` but never updated `env_file` in docker-compose, making the file inert. Resolved: Unit 2 now changes `env_file` to `./backend/.env.docker` for the backend service.
- **`uvx` not in `python:3.12-slim`:** Excel MCP container command `pip install excel-mcp-server && uvx ...` crashes because `uvx` (uv CLI) is absent. Resolved: Unit 2 changes command to `pip install uv excel-mcp-server && uvx ...`.
- **Missing backend Dockerfile:** `docker-compose.yml` has `build: ./backend` but no Dockerfile exists. Resolved: docker-compose backend build path is explicitly deferred out of scope; `make dev` is the primary path.
- **False dependency declarations:** Units 2 and 3 listed Unit 1 as a dependency incorrectly. Resolved: both now declare `Dependencies: None`.

### Deferred to Implementation

- Whether `allow_credentials=True` is needed in CORS: depends on whether CopilotKit sends `Authorization` header or cookies. Safe default: omit `allow_credentials` (defaults to False). If preflight still fails at runtime, add it then.
- Exact `start_period` tuning for excel-mcp health check: 120s is a safe starting value; can be tightened after observing actual pip install times.

## Implementation Units

- [ ] **Unit 1: Fix frontend AGENT_URL port**

**Goal:** Correct the one-character port mismatch so the Next.js dev server reaches the backend.

**Requirements:** R1

**Dependencies:** None

**Files:**
- Modify: `frontend/.env.local`

**Approach:**
- Change `AGENT_URL=http://localhost:8124` to `AGENT_URL=http://localhost:8123`
- The `route.ts` fallback already defaults to `8123`; `.env.local` was overriding it with the wrong port
- No other files require changes for this fix

**Test scenarios:**
- Happy path: After change, `curl http://localhost:8123/health` from the terminal returns `{"status":"ok"}`; the Next.js dev server connects without a "connection refused" error in the browser console
- Edge case: `.env.local.example` already contains the correct port (`8123`) — verify the example is not also wrong

**Verification:**
- Backend health check reachable from frontend at `http://localhost:8123/health`
- No "connection refused" or "ERR_CONNECTION_REFUSED" in browser network tab when opening the dashboard

---

- [ ] **Unit 2: Enable database persistence**

**Goal:** Uncomment `DATABASE_URL` so the lifespan uses PostgreSQL checkpointing instead of in-memory, and correct the docker-compose backend port mapping and containerised hostname.

**Requirements:** R2

**Dependencies:** None

**Files:**
- Modify: `backend/.env`
- Modify: `docker-compose.yml`
- Modify: `.gitignore` *(add `backend/.env.docker` alongside `backend/.env`)*
- Create: `backend/.env.docker` *(containerised DATABASE_URL with `postgres` hostname)*

**Approach:**
- In `backend/.env`: uncomment `DATABASE_URL=postgresql://agent:agent@localhost:5432/agent` (correct for `make dev` / native uvicorn path)
- In `docker-compose.yml`:
  - Change backend port mapping from `8000:8000` to `8123:8123`
  - Change `env_file: ./backend/.env` to `env_file: ./backend/.env.docker` for the backend service (so the containerised DATABASE_URL using the `postgres` hostname is actually loaded)
  - **Fix `excel-mcp` command**: replace `pip install excel-mcp-server && uvx excel-mcp-server ...` with `pip install uv excel-mcp-server && uvx excel-mcp-server ...` — `uvx` is part of the `uv` package and is NOT available in `python:3.12-slim` by default; without installing `uv` first, the container crashes before binding port 8017
- Create `backend/.env.docker` containing all vars from `backend/.env` with `DATABASE_URL=postgresql://agent:agent@postgres:5432/agent` (uses the `postgres` docker-compose service name) — this file is a complete env file for the containerised path, not just the DATABASE_URL override
- Add `backend/.env.docker` to `.gitignore` to prevent credentials entering source control
- Postgres service already has a `healthcheck` in docker-compose.yml and backend `depends_on` already uses `service_healthy` for postgres — no change needed there
- The `run_migrations()` call in `main.py` lifespan runs automatically when `DATABASE_URL` is set

**Note on docker-compose build:** `docker-compose.yml` references `build: ./backend` but no `Dockerfile` exists in `backend/`. The docker-compose path cannot build without one. Addressing the missing Dockerfile is deferred — the fixes in this unit apply only to port mapping, env wiring, and the excel-mcp command. The `make dev` (native uvicorn) path is not affected.

**Test scenarios:**
- Happy path (`make dev`): After uncommenting, backend startup log shows "Aurora PostgreSQL checkpointer ready" instead of "using in-memory checkpointer"
- Happy path (docker-compose): `docker-compose up` brings up backend on port `8123`; session persists across a backend container restart
- Edge case: Stopping and restarting the backend with `make dev` does not lose an in-progress session (checkpoint row survives in `checkpoints` table)
- Error path: If postgres is not running when backend starts natively, the lifespan raises a clear connection error — not a silent failure

**Verification:**
- Backend log on startup contains "Aurora PostgreSQL checkpointer ready"
- Admin dashboard pages (`/admin/drift-alerts`, `/admin/skill-drafts`, `/admin/skill-experiences`) load data from PostgreSQL without error
- `docker-compose up` backend container listens on `8123` (verify via `curl http://localhost:8123/health`)

---

- [ ] **Unit 3: Add CORS middleware**

**Goal:** Register `CORSMiddleware` in the FastAPI app so browser requests from the Next.js dev server are not blocked.

**Requirements:** R3

**Dependencies:** None

**Files:**
- Modify: `backend/main.py`

**Approach:**
- Add `from fastapi.middleware.cors import CORSMiddleware` import
- Register middleware on `app` immediately after `app = FastAPI(...)` and before `add_langgraph_fastapi_endpoint`:
  - `allow_origins=["http://localhost:3000"]`
  - `allow_methods=["*"]` — AG-UI streaming uses POST and OPTIONS preflight
  - `allow_headers=["*"]` — CopilotKit sends `Content-Type` and `Accept`; AG-UI streaming sets non-simple `Accept` header
  - `allow_credentials` omitted (defaults to False) — add only if preflight fails at runtime
- Middleware must be registered before `add_langgraph_fastapi_endpoint` so it wraps the AG-UI streaming route

**Test scenarios:**
- Happy path: Browser `fetch("http://localhost:8123/health")` from `localhost:3000` returns 200 without CORS error
- Happy path: CopilotKit session opens in the dashboard without "blocked by CORS policy" error in browser console
- Edge case: OPTIONS preflight to `http://localhost:8123/` (the AG-UI streaming endpoint) returns a 200 with `Access-Control-Allow-Origin: http://localhost:3000` header
- Error path: Request from an unlisted origin (e.g., `localhost:4000`) is still blocked — CORS restriction is not accidentally widened

**Verification:**
- Browser network tab shows no CORS errors when the dashboard makes API calls
- OPTIONS preflight to `/` includes correct `Access-Control-Allow-*` response headers

---

- [ ] **Unit 4: Add MCP service health checks**

**Goal:** Add TCP-level health checks to `pdf-reader-mcp` and `excel-mcp` docker-compose services and upgrade the backend `depends_on` condition to `service_healthy`, eliminating the race condition where the backend starts before MCPs are ready.

**Requirements:** R4

**Dependencies:** Unit 2 (docker-compose changes should land together)

**Files:**
- Modify: `docker-compose.yml`

**Approach:**
- For `pdf-reader-mcp`: add a `healthcheck` using a Python TCP socket probe on port `5001`:
  ```
  test: ["CMD", "python", "-c", "import socket; socket.create_connection(('localhost', 5001), timeout=2).close()"]
  interval: 5s
  timeout: 3s
  retries: 10
  start_period: 15s
  ```
- For `excel-mcp`: same probe on port `8017`, but with a longer `start_period` (120s) to account for the `pip install excel-mcp-server` step at container startup:
  ```
  test: ["CMD", "python", "-c", "import socket; socket.create_connection(('localhost', 8017), timeout=2).close()"]
  interval: 10s
  timeout: 5s
  retries: 12
  start_period: 120s
  ```
- In the `backend` service `depends_on` block: change `pdf-reader-mcp` and `excel-mcp` conditions from `service_started` to `service_healthy`
- Python is already available in both containers (pdf-reader-mcp is a Python service; excel-mcp uses `python:3.12-slim` base image)

**Test scenarios:**
- Happy path: `docker-compose up` shows pdf-reader-mcp and excel-mcp transition to "healthy" before backend starts
- Edge case: If pdf-reader-mcp crashes and becomes unhealthy, backend does not start (depends_on blocks correctly)
- Edge case: Excel MCP health check does not time out during the pip install window (start_period absorbs the install latency)

**Verification:**
- `docker-compose ps` shows `(healthy)` status for both MCP services before backend service starts
- No "connection refused" errors from backend to MCPs on startup

---

- [ ] **Unit 5: Add startup env-var validation**

**Goal:** Validate required env vars at startup so missing configuration fails fast with a clear message rather than surfacing as a cryptic error on the first request.

**Requirements:** R5

**Dependencies:** Unit 2 (DATABASE_URL must be set; validates the startup path works correctly)

**Files:**
- Modify: `backend/main.py`

**Approach:**
- Add a `_validate_env()` helper function called at the top of the `lifespan` context manager, before the DATABASE_URL branch
- **Hard fail** (raise `RuntimeError` with the var name, never the value) for: `INPUT_BUCKET`, `OUTPUT_BUCKET` — both default to `""` in the S3 tool, which produces a silent boto3 error on first call
- **Log warning only** (use `logger.warning`) for: `BEDROCK_MODEL_ID`, `PDF_MCP_URL`, `EXCEL_MCP_URL` — all have functional in-code defaults; absence is unusual but not immediately fatal
- Log format for hard fail: `"Required env var '%s' is not set. Set it in backend/.env before starting the server."` — uses `%s` placeholder so the var name appears in the message but no value is ever logged
- The `RuntimeError` propagates through the lifespan context manager, causing FastAPI/uvicorn to exit at startup rather than silently continue

**Test scenarios:**
- Happy path: All required vars set → backend starts normally, no validation warnings
- Error path: `INPUT_BUCKET` unset → startup fails with a message naming `INPUT_BUCKET`, server does not start
- Error path: `OUTPUT_BUCKET` unset → startup fails with a message naming `OUTPUT_BUCKET`
- Edge case: `BEDROCK_MODEL_ID` unset → warning logged, server starts normally (in-code default applies)
- Edge case: Both `PDF_MCP_URL` and `EXCEL_MCP_URL` unset → two warnings logged, server starts (defaults apply)
- Edge case: Validation message contains the var name but NOT its value (e.g., no bucket name or URL appears in the log line)

**Patterns to follow:**
- `backend/main.py` lifespan uses `logger = logging.getLogger(__name__)` for all logging
- Error messages in the file follow the pattern "... not set" for missing config

**Verification:**
- Deleting `INPUT_BUCKET` from `backend/.env` and starting the server produces a startup error naming `INPUT_BUCKET` and exits before serving requests
- Deleting `BEDROCK_MODEL_ID` produces a warning but the server starts and `/health` returns 200

## System-Wide Impact

- **Interaction graph:** CORSMiddleware wraps all routes including the AG-UI streaming endpoint at `/`. The middleware must be registered before `add_langgraph_fastapi_endpoint` to ensure the wrapper is in place for that route.
- **Error propagation:** The lifespan `RuntimeError` from missing env vars propagates to uvicorn's startup, causing the process to exit. This is intentional — the server should not serve requests in a broken state.
- **State lifecycle risks:** Switching from MemorySaver to AsyncPostgresSaver changes checkpointing durability. Any in-flight sessions from the in-memory run will not migrate — this is expected behaviour; the fix applies to new sessions only.
- **Unchanged invariants:** The agent graph, node logic, MCP tool definitions, frontend components, and API route contracts are all unchanged by this fix.
- **Integration coverage:** The CORS fix is not testable by the backend's own unit tests (CORS is a browser-enforced mechanism). Verification requires a real browser request or an integration test with a CORS-aware HTTP client.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| Excel MCP pip install exceeds 120s start_period in slow environments | Increase `start_period` and `retries` for excel-mcp health check if CI/CD pipelines are slower than local dev |
| AsyncPostgresSaver connection retry: if postgres becomes ready after the backend lifespan starts, is there a retry? | Postgres service already has a healthcheck and backend `depends_on: service_healthy` — postgres is guaranteed ready before lifespan runs |
| `.env.docker` not added to `.gitignore` | Add `backend/.env.docker` to `.gitignore` alongside `backend/.env` to prevent credentials entering source control — included in Unit 2 scope |
| CORS `allow_credentials` omitted — may need to be added if CopilotKit sends cookies | Deferred: add `allow_credentials=True` at runtime if OPTIONS preflight still fails after this fix |
| Missing backend `Dockerfile` — `docker-compose.yml` has `build: ./backend` but no Dockerfile exists | Docker-compose build path is deferred out of scope for this fix pass. `make dev` (native uvicorn) is the primary path. A separate task is needed before docker-compose backend build works. |
| `uvx` missing from `python:3.12-slim` — excel-mcp crashes before binding port 8017 | Fix included in Unit 2: change `pip install excel-mcp-server` to `pip install uv excel-mcp-server` so `uvx` is available |

## Sources & References

- **Origin document:** [docs/brainstorms/2026-04-28-config-fixes-and-hardening-requirements.md](docs/brainstorms/2026-04-28-config-fixes-and-hardening-requirements.md)
- `backend/main.py` — lifespan, app creation, `add_langgraph_fastapi_endpoint`
- `backend/src/agent/tools/mcp_config.py` — MCP URL defaults confirming warn-only vars
- `backend/src/agent/nodes/plan.py:43` — BEDROCK_MODEL_ID default
- `backend/src/agent/tools/s3.py:33,59,77` — INPUT_BUCKET/OUTPUT_BUCKET empty-string defaults
- `pdf-reader-mcp/src/server.py:217` — FastMCP binds port 5001, no /health route
- `docker-compose.yml` — existing postgres healthcheck pattern to mirror for MCPs
- FastAPI CORS docs: https://fastapi.tiangolo.com/tutorial/cors/
