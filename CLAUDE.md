# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## Commands

> **Windows:** Run all `make` commands from **Git Bash** or **WSL2**, not PowerShell or CMD. Docker Desktop must be running.

```bash
# First-time setup (creates .env files, installs deps)
make setup

# Start everything: docker infra + backend + frontend
make dev

# Start services individually
make infra        # postgres + PDF MCP + Excel MCP (Docker)
make backend      # FastAPI on :8123 (requires infra running)
make frontend     # Next.js on :3000
make stop         # stop all docker services

# AWS setup (run once per bucket)
make setup-cors   # apply S3 CORS policy to gen-ai-dev-team

# Tests
make test                              # backend + frontend
make test-backend                      # pytest -v (from backend/)
make test-frontend                     # jest (from frontend/)
cd backend && pytest tests/path/test_file.py::test_name -v   # single test

# Phase enum codegen (run after changing backend Phase enum)
make generate-phases
make check-phases  # CI gate — errors if frontend/src/lib/phases.ts is out of sync

# LangGraph Studio (visual graph debugger on :2024)
make studio

# Maintenance
make health       # curl health endpoints + /health/s3 for AWS credential check
make db-reset     # wipe postgres volume
make clean        # remove __pycache__, .next, egg-info
make logs         # tail docker logs
```

**Ports:** Frontend `:3000`, Backend `:8123` (`make dev`) or `:8000` (`docker compose up`), PostgreSQL `:5432`, PDF MCP `:5001`, Excel MCP `:8017`.

**Kill stale backend on Windows:** `taskkill` from Git Bash silently fails. Use PowerShell:
```bash
powershell -Command "Stop-Process -Id <pid> -Force"
# or find by port:
netstat -ano | grep :8123
```

> **Note:** `backend/.env` is git-ignored and must never be committed.

---

## Architecture

```
Browser (localhost:3000)
  └── Next.js 16 / React 19 / CopilotKit 1.56.x
        │  AG-UI / CopilotKit protocol
        ▼
FastAPI + LangGraph (localhost:8123)
        ├── PostgreSQL (localhost:5432)  ← session/checkpoint persistence
        ├── PDF Reader MCP (localhost:5001)  or  Lambda MCP (LAMBDA_MCP_URL)
        ├── Excel MCP (localhost:8017)       ↑ single Lambda replaces both when set
        └── AWS Bedrock (Claude Sonnet 4.6) + S3
```

### Backend Source Layout

```
backend/src/
├── agent/          ← LangGraph graph, nodes (chat, ingest, plan, extraction, export), state.py
├── cir/            ← CIRDocument / RateAtom schema (canonical data model)
├── db/             ← AsyncPostgresSaver pool, SQL migrations (all idempotent IF NOT EXISTS)
├── parser/         ← PDF parsing utilities
├── skills/         ← Skill loading and skill_guard enforcement
├── validation/     ← Extraction validation rules
├── provenance/     ← Source-cell tracking
└── middleware.py   ← Auth middleware
```

`backend/main.py` is the FastAPI entrypoint — registers all HTTP routes and the AG-UI streaming endpoint (`POST /`).

### Agent Workflow

The LangGraph graph (`backend/src/agent/graph.py`) runs these nodes:

```
START → chat_node
         ├── s3_keys present, documents empty → ingest_node
         │         └── plan_generation_node
         │               ├── clarification needed → plan_clarification_hitl_node → plan_generation_node
         │               ├── plan ready           → plan_confirmation_hitl_node
         │               │         ├── confirmed  → extraction_node → approval_hitl_node
         │               │         │                       ├── approved → export_node → END
         │               │         │                       └── rejected → review_ready_node → END
         │               │         └── 10 correction cycles → start_over_node → END
         │               └── error → start_over_node → END
         └── post-processing (documents present) → LLM reply → END
```

- **HITL** nodes pause the graph and surface a UI card; the user approves or corrects, and the graph resumes from the checkpoint.
- Post-session reviewers (`backend/src/agent/reviewers/`) run after export to capture experiences and generate skill drafts.

### Data Model (CIR)

`backend/src/cir/schema.py` defines the **Common Intermediate Representation** — the internal data format for extracted rates. `CIRDocument` (list of `RateAtom` objects) flows between extraction_node, approval_hitl_node, and export_node. The export node converts CIR → LifePRO CSV format.

### Session Persistence

- `LangGraphAGUIAgent` (in `backend/main.py`) streams responses over `POST /`.
- Sessions are stored in PostgreSQL via `AsyncPostgresSaver`; if `DATABASE_URL` is absent the app falls back to `MemorySaver`.
- `backend/src/db/connection.py` manages the async pool and runs SQL migrations from `backend/src/db/migrations/` on startup. All migrations use `IF NOT EXISTS` and are idempotent.

### Self-Evolving Agent (Admin Panel)

After each export, post-session reviewers write learning signal to PostgreSQL (same local DB as sessions — despite "Aurora" appearing in some docs, local dev uses the Docker postgres container):
- `skill_experiences` — per-session outcomes (correction count, format, result)
- `skill_drafts` — AI-proposed patches to `rate-extraction-skill/SKILL.md`; require human approval via `/admin/skill-drafts`
- `drift_alerts` — anomaly signals from `drift_detector.py`
- `synthesis_log` — auto-synthesis events when patterns cluster

Admin pages live at `/admin/` and proxy to backend CRUD routes in `main.py`.

### Phase Enum Sync

`backend/src/agent/state.py` defines the canonical `Phase` enum. `scripts/generate_phases.py` regenerates `frontend/src/lib/phases.ts` from it. Always run `make generate-phases` after adding or renaming phases, then commit both files together. CI enforces this via `make check-phases`.

### CopilotKit Provider Nesting

The frontend uses two separate CopilotKit providers:
- `frontend/src/app/layout.tsx` — root provider (wraps auth/dashboard pages)
- `frontend/src/app/session/[id]/layout.tsx` — per-session provider connecting to `AGENT_URL`

**CopilotKit v2 rules (1.56.3):**
- `threadId` belongs on `<CopilotChat threadId={session.id}>`, NOT on `<CopilotKitProvider>` (the prop is silently ignored there)
- All hooks (`useInterrupt`, `useFrontendTool`, `useRenderTool`, `useAgent`) must include `agentId: "rate_extraction_agent"` — the runtime has no `"default"` agent

### Frontend API Routes (Proxies)

`frontend/src/app/api/` routes are thin proxies to the backend — they exist so the browser never makes cross-origin calls. `copilotkit/route.ts` is the AG-UI streaming proxy.

### Chat Submit Interception (CONTEXT.md)

The session page (`/session/[id]`) intercepts the chat submit event. If an active HITL interrupt exists, the user's typed message is routed to `resolve()` instead of being sent as a normal chat message — the chat is the universal interrupt-resolution surface. This logic lives alongside `useInterrupt` in the session page component.

`InterruptAwareInput` is slotted into `<CopilotChat>` as its `input` prop, replacing the built-in input entirely. There is no second input — only one input box exists.

---

## Key Constraints

### Pinned Dependencies — Do Not Upgrade Independently

| Package | Pinned To | Reason |
|---------|-----------|--------|
| `@copilotkit/react-core` + `runtime` | 1.56.3 | Both must match exactly |
| `tailwindcss` | ^4.2.x | **Must be v4** — CopilotKit 1.56.x ships CSS built with v4; using v3 throws `CssSyntaxError: @layer base` at build time |
| `next` | 16.2.4 | Turbopack-based dev server |
| `langgraph` | 1.0.1 | Graph execution API |
| `ag-ui-langgraph` | 0.0.22 | LangGraph ↔ AG-UI bridge |
| `copilotkit` (backend) | 0.1.74 | AG-UI protocol support |

### Tailwind v4 (Not v3)

`globals.css` uses `@import "tailwindcss"` (not `@tailwind base/components/utilities`). Theme tokens live in an `@theme {}` block inside `globals.css`. There is no `tailwind.config.ts`.

`postcss.config.js` must use `"@tailwindcss/postcss": {}` only — no `autoprefixer`.

### AWS

- LLM: AWS Bedrock, model `anthropic.claude-sonnet-4-6`, region `us-east-1`
- Storage: S3 bucket `gen-ai-dev-team`
- Browser uploads go directly to S3 via presigned PUT URL. The bucket requires a CORS policy allowing `PUT`/`GET` from `localhost:3000` — run `make setup-cors` once per bucket. Without it, uploads silently fail with `"Failed to fetch"`.
- Hit `GET /health/s3` to diagnose AWS credential/bucket issues in one call.

### Feature Flags (`backend/.env`)

| Flag | Default | Effect |
|------|---------|--------|
| `USE_INLINE_PDF=true` | false | Uses inline PDF parser; skips pdf-reader-mcp Docker service entirely. Use for local dev without Docker. |
| `LAMBDA_MCP_URL=<url>` | "" | Routes all MCP calls to a single Lambda endpoint instead of the two Docker containers. |

---

## Known Open Bugs

See `BUGS.md` for full details. Open issues:

- **BUG-025**: Rate table renders as a full-height flex sibling above the chat panel (~686px), squashing chat to ~170px during Review phase — chat history inaccessible.
- **BUG-026**: Raw plan JSON and intermediate LLM reasoning text stream into chat during plan generation then disappear.

Recurrent environment issues (not code bugs):
- Upload fails with `"Failed to fetch"` — S3 CORS not applied. Fix: `make setup-cors`.
- `422` from `/upload-complete` — stale backend with old signature. Fix: `make backend`.
