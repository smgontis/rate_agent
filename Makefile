# LAI-1393 — Rate Extraction Agent
# Local development Makefile
#
# Usage:
#   make setup       — first-time environment setup
#   make dev         — start all services (docker infra + backend + frontend)
#   make backend     — start backend only (requires postgres running)
#   make frontend    — start frontend only
#   make infra       — start docker services only (postgres, pdf-mcp, excel-mcp)
#   make stop        — stop all docker services
#   make logs        — tail docker service logs
#   make test        — run all tests
#   make clean       — remove build artifacts and __pycache__

SHELL := bash
.DEFAULT_GOAL := help

BACKEND_DIR  := backend
FRONTEND_DIR := frontend
# copilotkit==0.1.74 is installed in system Python (not on PyPI), so we use
# the system Python/uvicorn rather than a venv.
PYTHON       := python
PIP          := pip
UVICORN      := uvicorn

# ── Colours ─────────────────────────────────────────────────────────────────
BOLD  := \033[1m
CYAN  := \033[36m
GREEN := \033[32m
RESET := \033[0m

# ── Help ─────────────────────────────────────────────────────────────────────
.PHONY: help
help:
	@printf "$(BOLD)LAI-1393 Local Dev$(RESET)\n\n"
	@printf "  $(CYAN)make setup$(RESET)       First-time setup (venv, deps, env files)\n"
	@printf "  $(CYAN)make dev$(RESET)         Start everything: infra + backend + frontend\n"
	@printf "  $(CYAN)make infra$(RESET)       Start docker infra only (postgres, mcp servers)\n"
	@printf "  $(CYAN)make backend$(RESET)     Start backend FastAPI server (port 8123)\n"
	@printf "  $(CYAN)make frontend$(RESET)    Start Next.js dev server (port 3000)\n"
	@printf "  $(CYAN)make stop$(RESET)        Stop all docker services\n"
	@printf "  $(CYAN)make logs$(RESET)        Tail docker service logs\n"
	@printf "  $(CYAN)make test$(RESET)        Run backend + frontend tests\n"
	@printf "  $(CYAN)make test-backend$(RESET) Run backend tests only\n"
	@printf "  $(CYAN)make test-frontend$(RESET) Run frontend tests only\n"
	@printf "  $(CYAN)make clean$(RESET)       Remove build artifacts\n"
	@printf "  $(CYAN)make db-reset$(RESET)    Wipe and recreate local postgres\n"
	@printf "  $(CYAN)make health$(RESET)      Check service health endpoints\n"
	@printf "  $(CYAN)make setup-cors$(RESET)  Apply S3 CORS policy (run once per bucket)\n"

# ── First-time Setup ──────────────────────────────────────────────────────────
.PHONY: setup
setup: _check-python _check-node _setup-backend-env _setup-frontend-env _install-backend _install-frontend
	@printf "$(GREEN)Setup complete. Run 'make dev' to start.$(RESET)\n"

.PHONY: _check-python
_check-python:
	@python --version 2>/dev/null | grep -qE "Python 3\.(1[0-9])" \
		|| { printf "ERROR: Python 3.10+ required. Got: $$(python --version 2>&1)\n"; exit 1; }

.PHONY: _check-node
_check-node:
	@node --version 2>/dev/null | grep -qE "v(18|20|21|22|23)" \
		|| { printf "ERROR: Node 18+ required. Got: $$(node --version 2>&1)\n"; exit 1; }

.PHONY: _setup-backend-env
_setup-backend-env:
	@if [ ! -f $(BACKEND_DIR)/.env ]; then \
		cp $(BACKEND_DIR)/.env.example $(BACKEND_DIR)/.env; \
		printf "$(CYAN)Created backend/.env from .env.example — add your AWS credentials.\$(RESET)\n"; \
	else \
		printf "$(GREEN)backend/.env already exists, skipping.$(RESET)\n"; \
	fi

.PHONY: _setup-frontend-env
_setup-frontend-env:
	@if [ ! -f $(FRONTEND_DIR)/.env.local ]; then \
		cp $(FRONTEND_DIR)/.env.local.example $(FRONTEND_DIR)/.env.local; \
		printf "$(CYAN)Created frontend/.env.local from .env.local.example$(RESET)\n"; \
	else \
		printf "$(GREEN)frontend/.env.local already exists, skipping.$(RESET)\n"; \
	fi

.PHONY: _install-backend
_install-backend:
	@printf "$(CYAN)Installing backend dependencies into system Python...$(RESET)\n"
	@$(PIP) install -e $(BACKEND_DIR) --quiet
	@printf "$(GREEN)Backend dependencies installed.$(RESET)\n"

.PHONY: _install-frontend
_install-frontend:
	@printf "$(CYAN)Installing frontend dependencies...$(RESET)\n"
	@cd $(FRONTEND_DIR) && npm install --silent
	@printf "$(GREEN)Frontend dependencies installed.$(RESET)\n"

# ── Infrastructure (Docker) ───────────────────────────────────────────────────
.PHONY: infra
infra:
	@printf "$(CYAN)Starting docker services (postgres, pdf-mcp, excel-mcp)...$(RESET)\n"
	docker compose up -d postgres pdf-reader-mcp excel-mcp
	@printf "$(CYAN)Waiting for postgres to be healthy...$(RESET)\n"
	@docker compose exec postgres bash -c \
		'until pg_isready -U agent; do sleep 1; done' 2>/dev/null || true
	@printf "$(GREEN)Infra ready.$(RESET)\n"

.PHONY: stop
stop:
	docker compose down

.PHONY: logs
logs:
	docker compose logs -f --tail=100

.PHONY: logs-postgres
logs-postgres:
	docker compose logs -f postgres

# ── Backend ───────────────────────────────────────────────────────────────────
.PHONY: backend
backend:
	@printf "$(CYAN)Starting backend on http://localhost:8123$(RESET)\n"
	cd $(BACKEND_DIR) && python -c "\
import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); \
import uvicorn; cfg = uvicorn.Config('main:app', host='0.0.0.0', port=8123, reload=True, loop='none'); \
s = uvicorn.Server(cfg); asyncio.run(s.serve(), loop_factory=lambda: asyncio.SelectorEventLoop())"

# ── Frontend ──────────────────────────────────────────────────────────────────
.PHONY: frontend
frontend:
	@printf "$(CYAN)Starting frontend on http://localhost:3000$(RESET)\n"
	cd $(FRONTEND_DIR) && npm run dev

# ── Dev (all together, each in its own window note) ───────────────────────────
# Opens infra via docker, then starts backend and frontend in the background.
# Logs are tailed at the end. Press Ctrl+C to stop backend/frontend.
.PHONY: dev
dev: infra
	@printf "$(BOLD)Starting backend and frontend in parallel...$(RESET)\n"
	@printf "  Backend → http://localhost:8123\n"
	@printf "  Frontend → http://localhost:3000\n"
	@printf "  Press Ctrl+C to stop.\n\n"
	@trap 'kill %1 %2 2>/dev/null; exit 0' INT; \
	 (cd $(BACKEND_DIR) && ../$(UVICORN) main:app --host 0.0.0.0 --port 8123 --reload 2>&1 | sed 's/^/[backend] /') & \
	 (cd $(FRONTEND_DIR) && npm run dev 2>&1 | sed 's/^/[frontend] /') & \
	 wait

# ── AWS Setup ────────────────────────────────────────────────────────────────
.PHONY: setup-cors
setup-cors:
	@printf "$(CYAN)Applying S3 CORS policy to gen-ai-dev-team bucket...$(RESET)\n"
	bash scripts/setup-s3-cors.sh
	@printf "$(GREEN)CORS policy applied.$(RESET)\n"

# ── Phase Codegen ─────────────────────────────────────────────────────────────
.PHONY: generate-phases
generate-phases:
	@printf "$(CYAN)Generating frontend phases from backend Phase enum...$(RESET)\n"
	$(PYTHON) scripts/generate_phases.py
	@printf "$(GREEN)Done.$(RESET)\n"

.PHONY: check-phases
check-phases:
	@printf "$(CYAN)Checking frontend phases are up-to-date...$(RESET)\n"
	$(PYTHON) scripts/generate_phases.py
	@git diff --exit-code frontend/src/lib/phases.ts \
		|| { printf "$(BOLD)ERROR: frontend/src/lib/phases.ts is out of sync. Run 'make generate-phases' and commit.$(RESET)\n"; exit 1; }
	@printf "$(GREEN)Phases are up-to-date.$(RESET)\n"

# ── Tests ─────────────────────────────────────────────────────────────────────
.PHONY: test
test: test-backend test-frontend

.PHONY: test-backend
test-backend:
	@printf "$(CYAN)Running backend tests...$(RESET)\n"
	cd $(BACKEND_DIR) && pytest -v

.PHONY: test-frontend
test-frontend:
	@printf "$(CYAN)Running frontend tests...$(RESET)\n"
	cd $(FRONTEND_DIR) && npm test

# ── Health Checks ─────────────────────────────────────────────────────────────
.PHONY: health
health:
	@printf "$(CYAN)Checking backend health...$(RESET)\n"
	@curl -sf http://localhost:8123/health | python -m json.tool \
		|| printf "  backend not reachable\n"
	@printf "$(CYAN)Checking pdf-mcp...$(RESET)\n"
	@curl -sf http://localhost:5001/health 2>/dev/null \
		&& printf "  pdf-mcp OK\n" || printf "  pdf-mcp not reachable (may not have /health)\n"
	@printf "$(CYAN)Checking excel-mcp...$(RESET)\n"
	@curl -sf http://localhost:8017/health 2>/dev/null \
		&& printf "  excel-mcp OK\n" || printf "  excel-mcp not reachable (may not have /health)\n"

# ── DB Reset ──────────────────────────────────────────────────────────────────
.PHONY: db-reset
db-reset:
	@printf "$(CYAN)Resetting local postgres volume...$(RESET)\n"
	docker compose down -v
	docker compose up -d postgres
	@printf "$(GREEN)Postgres reset. Run 'make infra' to start all services.$(RESET)\n"

# ── LangGraph Studio ──────────────────────────────────────────────────────────
.PHONY: studio
studio:
	@printf "$(CYAN)Starting LangGraph local server on :2024...$(RESET)\n"
	@printf "$(CYAN)Open https://smith.langchain.com/studio and connect to http://localhost:2024$(RESET)\n"
	cd $(BACKEND_DIR) && . .venv/Scripts/activate && langgraph dev --host 0.0.0.0 --port 2024

# ── Clean ─────────────────────────────────────────────────────────────────────
.PHONY: clean
clean:
	@find $(BACKEND_DIR) -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	@find $(BACKEND_DIR) -type d -name .pytest_cache -exec rm -rf {} + 2>/dev/null; true
	@find $(BACKEND_DIR) -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null; true
	@rm -rf $(FRONTEND_DIR)/.next
	@printf "$(GREEN)Cleaned build artifacts.$(RESET)\n"
