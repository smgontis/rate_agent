# Local Development Guide — LAI-1393

Rate Extraction AI Agent. This guide covers everything you need to run the full stack locally.

---

## Architecture Overview

```
Browser (localhost:3000)
  └── Next.js 16 / React 19 / CopilotKit 1.56.x
        │
        │  AG-UI / CopilotKit protocol
        ▼
FastAPI + LangGraph (localhost:8123)
        │
        ├── PostgreSQL (localhost:5432)  ← session/checkpoint persistence
        ├── PDF Reader MCP  (localhost:5001)  ← PDF table extraction
        ├── Excel MCP       (localhost:8017)  ← Excel file reading
        └── AWS Bedrock (Claude Sonnet 4.6)  ← LLM backbone
                └── AWS S3  ← file storage (upload/download)
```

---

## Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| Python | 3.10+ | `python --version` |
| Node.js | 18+ | `node --version` |
| Docker Desktop | latest | `docker --version` |
| AWS CLI | v2 | `aws --version` |
| make | any | `make --version` |

> **Windows note:** Run all `make` commands from **Git Bash** or **WSL2**, not PowerShell/CMD. Docker Desktop must be running.

---

## First-Time Setup

### 1. Enter the project directory

```bash
cd "LAI-1393"
```

### 2. Run setup

```bash
make setup
```

This will:
- Check Python 3.10+ and Node 18+ are available
- Create `backend/.env` from `backend/.env.example`
- Create `frontend/.env.local` from `frontend/.env.local.example`
- Install backend Python dependencies (`pip install -e backend/`)
- Install frontend Node dependencies (`npm install`)

### 3. Configure AWS credentials

The backend uses AWS Bedrock (LLM) and S3 (file storage). You need valid AWS credentials with access to both.

**Option A — AWS profile (recommended for local dev):**

```bash
aws configure --profile lai-dev
```

Then add to `backend/.env`:

```env
AWS_PROFILE=lai-dev
```

**Option B — IAM role (EC2/ECS):**
No change needed if your instance has the correct role attached.

**Option C — Direct keys (not recommended):**

```env
AWS_ACCESS_KEY_ID=AKIA...
AWS_SECRET_ACCESS_KEY=...
```

### 4. Verify `backend/.env`

```env
INPUT_BUCKET=gen-ai-dev-team
OUTPUT_BUCKET=gen-ai-dev-team
OUTPUT_PREFIX=lai-1393/output/
BEDROCK_MODEL_ID=anthropic.claude-sonnet-4-6
AWS_DEFAULT_REGION=us-east-1
PDF_MCP_URL=http://localhost:5001/mcp
EXCEL_MCP_URL=http://localhost:8017/mcp
EXCEL_FILES_PATH=/data/excel
DATABASE_URL=postgresql://agent:agent@localhost:5432/agent
```

> When running services via `make dev` (not Docker), the MCP URLs point to `localhost`. Docker Compose wires them differently (internal hostnames) — `make dev` always uses localhost.

### 5. Verify `frontend/.env.local`

```env
AGENT_URL=http://localhost:8123
NEXT_PUBLIC_APP_URL=http://localhost:3000
```

---

## Running Locally

### Start everything

```bash
make dev
```

This does three things in order:

1. Starts Docker services (PostgreSQL, PDF MCP, Excel MCP) via `docker compose up -d`
2. Starts the FastAPI backend on **http://localhost:8123** with hot-reload
3. Starts the Next.js frontend on **http://localhost:3000**

Press `Ctrl+C` to stop backend and frontend. Run `make stop` to stop Docker services.

---

### Start services individually

```bash
# Docker infra only (postgres + mcp servers)
make infra

# Backend only (assumes infra is already running)
make backend

# Frontend only
make frontend
```

---

### Run via Docker Compose (fully containerised)

```bash
docker compose up --build
```

All 4 services run inside containers. Backend is on port 8000 in this mode (not 8123). Update `frontend/.env.local`:

```env
AGENT_URL=http://localhost:8000
```

---

## Ports Reference

| Service | Port | URL |
|---------|------|-----|
| Frontend (Next.js) | 3000 | http://localhost:3000 |
| Backend (FastAPI) `make dev` | 8123 | http://localhost:8123 |
| Backend (FastAPI) `docker compose` | 8000 | http://localhost:8000 |
| PostgreSQL | 5432 | `postgresql://agent:agent@localhost:5432/agent` |
| PDF Reader MCP | 5001 | http://localhost:5001/mcp |
| Excel MCP | 8017 | http://localhost:8017/mcp |

---

## Key Dependency Versions

These are pinned or constrained for compatibility — do not upgrade them independently.

### Frontend

| Package | Version | Why pinned |
|---------|---------|------------|
| `next` | 16.2.4 | Turbopack-based dev server |
| `@copilotkit/react-core` | 1.56.3 | AG-UI v2 API |
| `@copilotkit/runtime` | 1.56.3 | Must match react-core exactly |
| `tailwindcss` | ^4.2.x | **Must be v4** — CopilotKit ships its CSS pre-built with Tailwind v4; using v3 causes a `CssSyntaxError` at build time (see [Troubleshooting](#copilotkit-css-error-layer-base-no-tailwind-base)) |
| `@tailwindcss/postcss` | ^4.2.x | Replaces `tailwindcss` + `autoprefixer` in `postcss.config.js` for v4 |
| `react` / `react-dom` | ^19.2.x | Required by Next.js 16 |

### Backend

| Package | Version | Why pinned |
|---------|---------|------------|
| `copilotkit` | 0.1.74 | AG-UI protocol support |
| `ag-ui-langgraph` | 0.0.22 | LangGraph ↔ AG-UI bridge |
| `langgraph` | 1.0.1 | Graph execution engine |
| `langgraph-checkpoint-postgres` | >=2.0.0 | Session persistence in Postgres |
| `langchain-aws` | >=0.2.0 | Bedrock LLM integration |
| `fastapi` | 0.115.12 | HTTP + streaming runtime |

---

## Testing

```bash
# All tests
make test

# Backend only
make test-backend

# Frontend only
make test-frontend
```

Backend tests are in `backend/tests/`. Frontend tests use Jest (`jest --passWithNoTests`).

---

## Health Checks

```bash
make health
```

Or manually:

```bash
curl http://localhost:8123/health   # → {"status":"ok"}
```

---

## Common Tasks

### Reset the database

Wipes the postgres Docker volume and starts fresh:

```bash
make db-reset
```

### View Docker logs

```bash
make logs            # all services, tail 100
make logs-postgres   # postgres only
```

### Clean build artifacts

```bash
make clean
```

Removes `__pycache__`, `.pytest_cache`, `.next/`, and egg-info dirs.

### Reinstall dependencies

```bash
# Backend
pip install -e backend/ --upgrade

# Frontend
cd frontend && npm install
```

---

## Project Structure Quick Reference

```
LAI-1393/
├── Makefile                  ← local dev commands
├── LOCAL_DEV.md              ← this file
├── docker-compose.yml        ← postgres + mcp servers + backend container
│
├── backend/
│   ├── main.py               ← FastAPI entrypoint (port 8123)
│   ├── pyproject.toml        ← Python dependencies
│   ├── .env                  ← local env vars (git-ignored)
│   ├── .env.example          ← env template
│   └── src/
│       ├── agent/            ← LangGraph graph, nodes, state
│       ├── cir/              ← Common Intermediate Representation schema
│       ├── db/               ← PostgreSQL connection + migrations
│       ├── parser/           ← PDF parsing utilities
│       ├── skills/           ← Skill definitions and guards
│       └── validation/       ← Extraction validation rules
│
├── frontend/
│   ├── package.json          ← npm scripts + dependency pinning
│   ├── postcss.config.js     ← uses @tailwindcss/postcss (Tailwind v4)
│   ├── next.config.ts        ← Next.js + Turbopack config
│   ├── .env.local            ← local env vars (git-ignored)
│   ├── .env.local.example    ← env template
│   └── src/
│       ├── app/              ← Next.js App Router pages + API routes
│       │   ├── globals.css   ← Tailwind v4 CSS (@import "tailwindcss" + @theme)
│       │   └── layout.tsx    ← Root layout; imports CopilotKit CSS
│       ├── components/       ← React components
│       ├── hooks/            ← Custom React hooks
│       └── lib/              ← Auth + session utilities
│
├── pdf-reader-mcp/           ← FastMCP server for PDF table extraction
└── rate-extraction-skill/    ← Skill definitions and evaluation data
```

---

## Frontend CSS Architecture (Tailwind v4)

The frontend uses **Tailwind CSS v4** (not v3). This is a hard requirement driven by CopilotKit.

### Why v4 is required

`@copilotkit/react-core` 1.56.x ships its component styles pre-built with **Tailwind v4**. When the project was originally set up with Tailwind v3, Turbopack processed the CopilotKit CSS file in isolation through the v3 PostCSS plugin. Tailwind v3's validator threw:

```
CssSyntaxError: `@layer base` is used but no matching `@tailwind base` directive is present.
```

This error is not fixable with import order tweaks or PostCSS config workarounds — Turbopack processes each CSS module independently, so no `@import` from your own CSS can help.

### What changed from v3

| Item | Tailwind v3 | Tailwind v4 (current) |
|------|------------|----------------------|
| `postcss.config.js` plugin | `tailwindcss: {}` + `autoprefixer: {}` | `"@tailwindcss/postcss": {}` only |
| CSS entry directive | `@tailwind base;` + `@tailwind components;` + `@tailwind utilities;` | `@import "tailwindcss";` |
| Theme customisation | `tailwind.config.ts` | `@theme {}` block inside `globals.css` |
| Config file | `tailwind.config.ts` required | No config file (deleted) |
| Autoprefixer | Separate package | Built into `@tailwindcss/postcss` |

### Current `postcss.config.js`

```js
module.exports = {
  plugins: {
    "@tailwindcss/postcss": {},
  },
};
```

### Current `globals.css` structure

```css
@import "tailwindcss";   /* replaces the three @tailwind directives */

@theme {
  /* all design tokens: colours, fonts, animations */
}

@layer base { … }
@layer components { … }
```

---

## Agent Workflow

The LangGraph agent processes documents through these phases:

```
ingest → plan → confirm (HITL) → extract → approve (HITL) → export
                                                              └── post-session review
```

- **HITL** = Human-in-the-loop: the agent pauses and the UI shows a confirmation card.
- **Session persistence**: each run is a LangGraph thread stored in PostgreSQL. You can resume interrupted sessions.
- **Skills**: extracted from `rate-extraction-skill/SKILL.md` and loaded at agent startup.

---

## Troubleshooting

### `make: command not found` (Windows)

Install `make` via [Chocolatey](https://chocolatey.org/):

```bash
choco install make
```

Or run commands inside Git Bash / WSL2.

---

### CopilotKit CSS error — `@layer base` / no `@tailwind base`

```
CssSyntaxError: `@layer base` is used but no matching `@tailwind base` directive is present.
```

**Cause:** You have Tailwind v3 installed. CopilotKit 1.56.x requires v4.

**Fix:**

```bash
cd frontend
npm install tailwindcss@latest @tailwindcss/postcss
npm uninstall autoprefixer
```

Then ensure `postcss.config.js` contains only `@tailwindcss/postcss` (see [Frontend CSS Architecture](#frontend-css-architecture-tailwind-v4) above). Delete `tailwind.config.ts` if it exists.

---

### Backend fails with `DATABASE_URL` error

Ensure postgres Docker container is healthy before starting the backend:

```bash
make infra
# wait for "Infra ready."
make backend
```

---

### `ModuleNotFoundError` in backend

The Makefile runs system Python/uvicorn directly (no venv activation needed). If running manually:

```bash
# Git Bash / WSL
source backend/.venv/Scripts/activate   # if using a venv
cd backend && uvicorn main:app --port 8123 --reload
```

---

### Frontend can't reach backend (`AGENT_URL` error)

Check `frontend/.env.local` has the correct backend port:

```env
AGENT_URL=http://localhost:8123   # for make dev / make backend
# or
AGENT_URL=http://localhost:8000   # for docker compose up
```

Restart the Next.js dev server after changing `.env.local`.

---

### AWS Setup — S3 CORS

Browser uploads use a presigned PUT URL directly to S3. S3 requires a CORS policy on the bucket or the browser's preflight `OPTIONS` request returns HTTP 403 and the upload fails with `"Failed to fetch"`.

Run this **once per bucket** (and again if the bucket is ever recreated):

```bash
make setup-cors
```

This runs `scripts/setup-s3-cors.sh`, which applies the policy and verifies it was accepted. The `--no-verify-ssl` flag is included for corporate proxy environments.

To verify manually:

```bash
aws s3api get-bucket-cors --bucket gen-ai-dev-team --no-verify-ssl
```

> **Note:** `make setup-cors` is intentionally excluded from `make setup` because it requires AWS credentials that may not be present in CI.

---

### S3 upload fails with `S3 upload failed (403)`

This is different from `"Failed to fetch"` (which is a CORS issue). A 403 response from S3 means the PUT reached the bucket but was rejected — usually because the AWS credentials used to sign the presigned URL have expired.

**Step 1 — Confirm credentials are valid:**

```bash
aws sts get-caller-identity --no-verify-ssl
```

If this returns an error like `ExpiredTokenException` or `InvalidClientTokenId`, your credentials have expired.

**Step 2 — Refresh credentials** (method depends on your auth setup):

```bash
# SSO
aws sso login --profile <your-profile>

# MFA / assume-role — re-run your assume-role command, then export the new env vars
```

**Step 3 — Restart the backend** to pick up the refreshed credentials:

```bash
make backend
```

**Step 4 — If credentials are valid but the 403 persists**, check whether the CORS config is still set (can be lost if the bucket was recreated):

```bash
aws s3api get-bucket-cors --bucket gen-ai-dev-team --no-verify-ssl
```

If the output is `NoSuchCORSConfiguration`, re-apply CORS:

```bash
make setup-cors
```

**Tip:** Hit `http://localhost:8123/health/s3` to get a single-call diagnosis — it returns the caller identity and confirms bucket access (or the exact error if credentials are invalid).

---

### AWS Bedrock `AccessDeniedException`

Your AWS credentials don't have `bedrock:InvokeModel` permission for `anthropic.claude-sonnet-4-6` in `us-east-1`. Ask the AWS admin to attach the `AmazonBedrockFullAccess` policy (or a scoped policy) to your IAM user/role.

---

### PDF MCP not responding

```bash
docker compose logs pdf-reader-mcp
```

If the container failed to build, rebuild:

```bash
docker compose build pdf-reader-mcp
docker compose up -d pdf-reader-mcp
```

---

### Port already in use

```bash
# Find what's using a port (Git Bash / WSL)
netstat -ano | grep :8123

# Kill it (Windows Git Bash)
powershell -Command "Stop-Process -Id <pid> -Force"

# Kill it (WSL / Linux)
kill <pid>
```

> Note: `taskkill /PID <pid> /F` may not work correctly from Git Bash on Windows — use the PowerShell form above instead.

---

### Next.js "Another dev server already running"

```bash
# Find the PID shown in the error, then:
powershell -Command "Stop-Process -Id <pid> -Force"
```

Then re-run `npm run dev` or `make frontend`.

---

## Adding a New Environment Variable

1. Add it to `backend/.env.example` (or `frontend/.env.local.example`) with a comment.
2. Load it in the relevant code:
   - Backend: `os.environ.get("MY_VAR")` — already loaded via `load_dotenv()` in `main.py`
   - Frontend: prefix with `NEXT_PUBLIC_` if it must be browser-accessible
3. Update this guide's env table if it's required for local dev.
