---
date: 2026-04-28
topic: e2e-integration-gaps
focus: end-to-end integration audit — frontend↔backend↔AWS (S3, Bedrock, Aurora)
mode: repo-grounded
---

# Ideation: End-to-End Integration Gaps

## Grounding Context

**Project shape:** Next.js 16 + CopilotKit v2 AG-UI frontend, FastAPI + LangGraph backend, AWS Bedrock (Claude Sonnet 4.6), single S3 bucket (`exl-genai-RateExtractionAgent`), Aurora PostgreSQL (AsyncPostgresSaver checkpointer). Insurance rate extraction pipeline: upload PDF/Excel → LLM plan → HITL confirm → extract → HITL approve → export LifePRO CSV.

**Notable patterns:** Session identity = `crypto.randomUUID()` created client-side in `createSession()`, used as LangGraph `thread_id` throughout. CopilotKit emits agent state via `copilotkit_emit_state`. Self-evolving layer (`skill_experiences`, `skill_drafts`) stored in Aurora. MCP servers (pdf-reader-mcp, excel-mcp) used for document parsing.

**Pain points identified:**
1. `upload-complete` verifies S3 but never starts the agent — nothing runs after upload
2. `backend/.env.docker` missing — Docker backend has zero env vars
3. S3 keys use `uploads/{uuid}/{filename}` not `{thread_id}/inputs/{filename}`
4. HITL nodes check `response == "approved"` (string) but CopilotKit sends `{action: "approved"}` (object)
5. `FileUpload.tsx` reads `threadId` from `useAgent()` which is `undefined` before agent init
6. `export_node` emits phase `"exporting"` not in frontend `SessionPhase` type
7. `delete_session` uses `asyncpg`, rest of DB layer uses `psycopg` — two drivers
8. `pdf-reader-mcp` directory not in repo — `ingest_node` raises `StopIteration`
9. No AWS credentials path for Docker backend
10. `plan_generation_node` emits `"plan_generating"` not in frontend `SessionPhase` type

**Leverage points:** Single `thread_id` is the universal key linking all services. `AsyncPostgresSaver` handles HITL resumption. `copilotkit_emit_state` propagates agent state automatically. `backend/src/parser/pdf_parser.py` already exists as an inline fallback.

## Ranked Ideas

### 1. Upload-Complete Agent Bootstrap
**Description:** After `upload-complete` verifies the S3 object, immediately launch `graph.astream({"s3_keys": [...], "phase": "idle"}, config={"configurable": {"thread_id": thread_id}})` as a FastAPI background task. Pass `session.id` from the request body (already sent by both `NewSessionModal` and `FileUpload`) as `thread_id` — do not read from `useAgent()` which is undefined at this point.
**Rationale:** The single biggest gap. The agent never starts today. Every downstream feature — plan confirmation, HITL approval, extraction, export — is unreachable because this one wire is missing. The `_GraphProxy` in `main.py` already makes the compiled graph available to route handlers.
**Downsides:** Background task runs detached from the request; errors must be logged rather than returned to the caller. Acceptable given CopilotKit already polls agent state via AG-UI.
**Confidence:** 97%
**Complexity:** Low
**Status:** Unexplored

---

### 2. Thread-Scoped S3 Keys via Single Utility
**Description:** Add one `s3_key(thread_id, role, filename) -> str` function in `backend/src/agent/tools/s3.py` returning `{thread_id}/inputs/{filename}` or `{thread_id}/outputs/{filename}`. Pass `thread_id` as required param to the `/upload-url` endpoint. Update the Next.js proxy at `frontend/src/app/api/upload-url/route.ts` to forward `threadId` in the POST body.
**Rationale:** Files land at `uploads/{uuid}/{filename}` today — the ingest node can never find them because it knows the thread_id but not the uuid. Also aligns with the agreed single-bucket session-folder design in `docs/aws-setup/aws-policy-requirements.md`.
**Downsides:** Any existing uploads at old paths are orphaned. Not a concern in dev; note for prod migration.
**Confidence:** 96%
**Complexity:** Low
**Status:** Unexplored

---

### 3. Pydantic HITLResponse at Interrupt Boundaries
**Description:** Define `class HITLResponse(BaseModel): action: Literal["confirmed","approved","rejected","corrections"]; text: Optional[str] = None` in `backend/src/agent/state.py` or a new `schema.py`. In both `plan_confirmation_hitl_node` and `approval_hitl_node`, replace `response == "approved"` with `HITLResponse.model_validate(response if isinstance(response, dict) else {"action": response}).action == "approved"`. Same pattern for `"confirmed"` in plan node.
**Rationale:** Every HITL gate is permanently stuck today. The plan confirmation and export approval both silently fail because `{action: "confirmed"} != "confirmed"`. The frontend already sends the correct shape; the backend just needs to parse it.
**Downsides:** None material — the shim accepts both dict and legacy string, so it handles any future CopilotKit version changes.
**Confidence:** 98%
**Complexity:** Low
**Status:** Unexplored

---

### 4. AppConfig Pydantic BaseSettings
**Description:** Create `backend/src/config.py` with a `pydantic-settings` `BaseSettings` class for all env vars: `bucket_name`, `output_prefix`, `bedrock_model_id`, `aws_default_region`, `pdf_mcp_url`, `excel_mcp_url`, `database_url`. Replace all `os.environ.get("INPUT_BUCKET", "")` calls across `s3.py`, `ingest.py`, `export.py`, `mcp_config.py`, `plan.py`. Create `backend/.env.docker` with Docker-internal URLs (`http://pdf-reader-mcp:5001/mcp`). Add `~/.aws:/root/.aws:ro` volume mount to the backend service in `docker-compose.yml`.
**Rationale:** The Docker backend has zero env vars and no AWS credentials — every Bedrock call, S3 operation, and DB connection fails at the first request. Pydantic validation at startup converts silent runtime failures into loud startup errors with clear remediation messages.
**Downsides:** Requires adding `pydantic-settings` to `pyproject.toml`. Note: `INPUT_BUCKET` and `OUTPUT_BUCKET` collapse to one `BUCKET_NAME` per the new single-bucket design.
**Confidence:** 95%
**Complexity:** Low–Medium
**Status:** Unexplored

---

### 5. Shared Phase Enum with Frontend Codegen
**Description:** Add `class Phase(StrEnum)` in `backend/src/agent/state.py` with all values including `plan_generating` and `exporting`. Add a `scripts/generate_phases.py` (~20 lines) that reads the enum and writes `frontend/src/lib/phases.ts` as `export const PHASES = [...] as const; export type Phase = typeof PHASES[number]`. Replace the hand-maintained `SessionPhase` in `sessions.ts` with the imported `Phase` type. Add a `make check-phases` CI step.
**Rationale:** Two confirmed missing phases (`plan_generating`, `exporting`) mean the frontend goes blank during LLM planning and during the final export — the two most critical moments. The codegen approach eliminates this class of bug permanently rather than patching individual values one at a time.
**Downsides:** Requires a small codegen script and CI step. Generated file must be committed or built in CI.
**Confidence:** 94%
**Complexity:** Low–Medium
**Status:** Unexplored

---

### 6. asyncpg Unification — One Driver, Shared Pool
**Description:** Standardize the entire backend on `asyncpg`. Replace `psycopg.AsyncConnection` in `backend/src/db/connection.py` with an `asyncpg` connection pool on `app.state.db_pool` during FastAPI lifespan. Update `execute_query` / `execute_insert` to use `pool.fetch` / `pool.execute`. Update all 12 SQL queries from `%s` params to `$1` positional params. Remove `psycopg` from `pyproject.toml`. The `AsyncPostgresSaver` (LangGraph checkpointer) already uses asyncpg — this unifies both layers under one pool.
**Rationale:** Two drivers against the same Aurora cluster means two connection pools, two param syntax styles, and two failure modes. Under concurrent HITL sessions, pool exhaustion from the second driver can cause mysterious 500s that are hard to trace.
**Downsides:** All queries need param-style updates (`%s` → `$1`). Mechanical but ~12 queries across `main.py` and `connection.py`.
**Confidence:** 92%
**Complexity:** Medium
**Status:** Unexplored

---

### 7. Inline PDF Parser Feature Flag
**Description:** Add `USE_INLINE_PDF=true` env var. When set, `ingest_node` calls an in-process `parse_pdf_inline(local_path)` using the existing `backend/src/parser/pdf_parser.py` instead of connecting to `pdf-reader-mcp` over HTTP. The MCP route remains intact for production Docker deployments. Document `pdf-reader-mcp` as a required external service in `docs/aws-setup/` and add a startup health-check warning when `USE_INLINE_PDF` is not set and the MCP URL is unreachable.
**Rationale:** `pdf-reader-mcp` is referenced throughout but the directory is not in the repo. Without it, `ingest_node` raises `StopIteration` and the entire pipeline errors before plan generation — not even the LLM is invoked. The feature flag unblocks local dev and CI without abandoning the MCP architecture.
**Downsides:** Two code paths for PDF parsing. The inline parser output must match the MCP tool result shape (`{"doc_id": ..., "tables": ...}`). Requires verifying `backend/src/parser/pdf_parser.py` produces that shape.
**Confidence:** 90%
**Complexity:** Medium
**Status:** Unexplored

---

## Rejection Summary

| Idea | Reason Rejected |
|------|----------------|
| Flight Deck Sequential Gate Runner | Heavyweight observability pattern; the missing handoff is one function call, not a missing framework |
| S3 paths derived from DB session record | Overengineered — the path is a pure deterministic function of thread_id, not a DB concern |
| Server-issued thread ID | Major architecture change misaligned with localStorage session model already working throughout the frontend |
| Lazy threadId pending queue in FileUpload | Unnecessary — Idea 1 passes `session.id` from component props, bypassing the race condition entirely |
| Rocket Launch Go/No-Go Poll | Masks root gaps rather than fixing them; adds latency to happy path with no structural benefit |
| git submodule for pdf-reader-mcp | Correct long-term; Idea 7's inline flag unblocks dev faster without repo restructuring |
| env.schema.yaml Single Schema File | Superseded by Pydantic BaseSettings (Idea 4) which gives the same guarantees more elegantly |
| Genetic allele DB driver injection factory | Correct problem, abstract framing; Idea 6's direct asyncpg unification is simpler and more direct |
| SessionPhase codegen (duplicate framings) | Merged into Idea 5; multiple agents proposed this, kept the strongest formulation |
| Thread Injection Middleware | Duplicate of Idea 1; background task in the route handler is simpler than middleware |
| All-in MCP-as-library reframe | Too invasive; the MCP architecture is correct for production; Idea 7's flag is the right scope |
| Cross-domain analogy framings (logistics, surgery, construction) | Captured more concretely in the winning ideas above; analogy framing adds no extra actionability |
