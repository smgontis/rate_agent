---
title: "fix: LLM Cannot Read Uploaded Documents"
type: fix
status: active
date: 2026-05-08
origin: docs/plans/2026-05-08-011-feat-mcp-servers-aws-lambda-plan.md
---

# fix: LLM Cannot Read Uploaded Documents

## Overview

After a user uploads a PDF or Excel file, the LLM fails to read its content during plan generation and extraction. The file reaches S3 successfully but the agent produces an empty or invented plan because neither document type can be read by the time the plan node runs.

This plan fixes both failure modes using the Lambda MCP architecture already designed in plan 011 as the target state. It also patches the two immediate tool-contract bugs that exist independently of the Lambda migration.

## Problem Frame

Two independent bugs prevent document reading:

**Bug 1 — PDF: in-memory cache lost between nodes**
`ingest_node` parses the PDF and stores the result in the PDF MCP server's in-process `_cache` dict. The `doc_id` returned is a pointer into that RAM dict. By the time `plan_generation_node` runs and the LLM calls `list_tables(doc_id)`, the MCP server may have restarted or the `_cache` may have been cleared. The LLM receives `"Unknown doc_id"` and has no way to recover because `parse_pdf` is absent from `PLAN_MCP_TOOLS`.

Additionally, when `USE_INLINE_PDF=true` (set in the current `backend/.env`), the PDF is parsed inline and the result is written to `/tmp/pdf_uploads/<name>_parsed.json` — but the pdf-reader-mcp `_cache` is never populated at all. The `doc_id = "inline:filename"` returned is meaningless to the MCP server, so every `list_tables` call fails regardless of whether the MCP server is running.

**Bug 2 — Excel: absolute path passed to MCP tool**
`ingest_node` stores `local_path = C:/Users/sm_gontis/excel_files/file.xlsx` in the `DocumentRef`. The `docs_context` string injected into the system prompt includes this `local_path`. The LLM reads it and passes the full absolute path to `read_data_from_excel`. The Excel MCP rejects it: `"must be relative to EXCEL_FILES_PATH"`. The tool only accepts the bare filename (`file.xlsx`).

**Confirmed from logs:** `excel-mcp.log` line 25 shows the exact error happening.

**Root cause summary:** Parsed data is never persisted to a durable store (S3). The plan node's system prompt exposes `local_path` to the LLM without constraining what it passes to tools.

## Requirements Trace

- R1. After uploading a PDF, the LLM must be able to call `list_tables(doc_id)` and receive real table data
- R2. After uploading an Excel file, the LLM must be able to call `read_data_from_excel` and receive real row data
- R3. Document reading must work across process restarts and Lambda container swaps (stateless)
- R4. The fix must not break any existing passing tests
- R5. Local dev (`make backend` without Docker) must continue to work for sessions that only use the inline PDF path
- R6. The backend must call Lambda MCP when `LAMBDA_MCP_URL` is set; fall back to Docker URLs when it is not

## Scope Boundaries

- Does not change LangGraph graph topology, HITL nodes, export logic, or frontend
- Does not add authentication to the Lambda endpoint (deferred per plan 011)
- Does not add S3 lifecycle rules for cache cleanup (deferred per plan 011)
- Does not change how the frontend uploads files (presigned PUT flow unchanged)

### Deferred to Separate Tasks

- IAM auth / API key on Lambda MCP endpoint: separate security PR (noted in plan 011)
- S3 lifecycle rule to expire `mcp-cache/` after 24 h: ops follow-up (noted in plan 011)
- Provisioned Concurrency for Lambda cold-start reduction: post-deploy optimization (noted in plan 011)

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/nodes/ingest.py` — `_parse_pdf`, `_parse_excel`, `_parse_all_documents`; call sites to change
- `backend/src/agent/nodes/plan.py:232-235` — `docs_context` string passed to LLM system prompt; `local_path` must be excluded or replaced with correct tool argument
- `backend/src/agent/nodes/extract.py:86` — `docs_by_id` lookup uses `doc_id`; `_extract_excel_table` passes `filename` to MCP
- `backend/src/agent/tools/mcp_config.py` — `PLAN_MCP_TOOLS`, `EXTRACT_MCP_TOOLS`, `MCP_SERVER_CONFIG`
- `backend/src/agent/state.py:52-58` — `DocumentRef` fields
- `backend/src/config.py` — `pdf_mcp_url`, `excel_mcp_url`, `use_inline_pdf`, `excel_files_path`
- `backend/src/agent/prompts/plan.py:82-87` — Step 1 of EXECUTION SEQUENCE; must instruct LLM to call `parse_pdf(s3_key, session_id)` for PDFs
- `pdf-reader-mcp/src/server.py` — existing PDF tool logic (`_flatten_tables`, `_infer_title`) to port into Lambda server
- `backend/src/parser/pdf_parser.py` — PDF parse logic; must be bundled in Lambda function ZIP
- `backend/tests/test_e2e_pipeline.py` — E2E tests with `use_inline_pdf=True` monkeypatch; regression guard
- `backend/tests/conftest.py` — mock S3 and LLM fixtures

### External References

- `docs/plans/2026-05-08-011-feat-mcp-servers-aws-lambda-plan.md` — full Lambda architecture design; this plan implements it

## Key Technical Decisions

- **S3 as the PDF cache store**: `parse_pdf` writes `{session_id}/mcp-cache/{doc_id}.json` to S3; all subsequent PDF tools read from it. This makes every tool call stateless and container-agnostic. (see origin: docs/plans/2026-05-08-011-feat-mcp-servers-aws-lambda-plan.md)

- **Excel tools accept `s3_key`, not local path**: All Excel tools receive `s3_key` and download to `/tmp` per call. Eliminates the absolute-path bug and removes the Docker volume dependency.

- **`session_id` added to all PDF tool signatures**: Needed to scope `mcp-cache/` objects per session. This is a breaking change to the MCP tool API — `ingest.py` and `extract.py` must pass `session_id=thread_id`.

- **`parse_pdf` added to `PLAN_MCP_TOOLS`**: Allows the LLM to re-load a document into cache if `list_tables` fails. Paired with `s3_key` and `session_id` in `docs_context` so the LLM has enough information to call it.

- **`LAMBDA_MCP_URL` feature flag**: When set, `mcp_config.py` points both MCP server configs at the single Lambda endpoint. When absent, Docker URLs are used unchanged. Local dev is unaffected.

- **Mangum + FastMCP ASGI**: `FastMCP(stateless_http=True, json_response=True).streamable_http_app()` returns a Starlette ASGI app wrapped by Mangum. `json_response=True` is required because API Gateway buffers responses and cannot handle SSE. (see origin: docs/plans/2026-05-08-011-feat-mcp-servers-aws-lambda-plan.md)

- **Re-implement Excel tools with openpyxl**: `excel-mcp-server` is a third-party black-box; cannot import its internals. ~60 lines with openpyxl is simpler and avoids subprocess complexity. (see origin: plan 011)

- **`docs_context` strips `local_path`, adds `s3_key` and `session_id`**: The system prompt context passed to the LLM in `plan.py` must expose `s3_key` (for `parse_pdf`) and omit the absolute `local_path` that caused the Excel path bug.

## Open Questions

### Resolved During Planning

- **Can `ingest_node` pass `session_id` to MCP?** Yes — `thread_id` is available via `config.get("configurable", {}).get("thread_id")` in all LangGraph nodes. Already used in `plan_confirmation_hitl_node`.
- **Does `extract_node` need to change?** Yes — `_extract_pdf_table` passes `doc_id` to `get_table_rows`; after Lambda migration `session_id` must also be passed. `_extract_excel_table` passes `filename` — must change to `s3_key`.
- **Does the inline PDF path still work after this change?** The inline path (`USE_INLINE_PDF=true`) is only used during ingest. After this fix, `plan_node` and `extract_node` always use MCP tools. For local dev with `USE_INLINE_PDF=true`, `LAMBDA_MCP_URL` must also be set so the plan/extract nodes reach a real MCP server that understands `s3_key`. The Docker pdf-reader-mcp is left as the fallback.

### Deferred to Implementation

- Exact FastMCP version API for `stateless_http` and `json_response` constructor args — check installed version; fallback is `mcp.settings.json_response = True`.
- API Gateway 29 s timeout for large PDFs — flag during implementation if `parse_pdf` runs close to the limit on sample PDFs.
- Whether `/tmp` warm-container cache in Lambda reduces S3 reads for repeated calls — implementation detail; the correctness contract is S3-first.

## Output Structure

```
lambda/
  server.py               ← combined FastMCP (PDF + Excel tools, S3 cache)
  handler.py              ← Mangum(server.streamable_http_app()) → lambda_handler
  layer-requirements.txt  ← deps for Lambda Layer
  build-layer.sh          ← pip install to python/lib/python3.14/site-packages/
  build-function.sh       ← zip server.py + handler.py + parser/ → function.zip
  deploy.sh               ← AWS CLI: Layer + function + API Gateway
```

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

```
Upload flow (unchanged):
  Browser → presigned PUT → S3: {session_id}/input/file.pdf

Ingest node (changed):
  ingest_node
    → parse_pdf(s3_key="{session_id}/input/file.pdf", session_id="{session_id}")
        Lambda: download /tmp → parse → PUT {session_id}/mcp-cache/{doc_id}.json
        Returns: {doc_id, page_count, table_count}
    → stores DocumentRef(doc_id, s3_key, session_id, ...) in state

Plan node (LLM loop, changed):
  LLM sees docs_context with s3_key + session_id (not local_path)
  LLM calls: parse_pdf(s3_key, session_id)   ← re-cache if needed
  LLM calls: list_tables(doc_id, session_id) ← reads S3 cache
  LLM calls: get_table_headers(doc_id, session_id)
  LLM calls: get_table_rows(doc_id, session_id)

Extraction node (changed):
  get_table_rows(doc_id=doc_id, session_id=session_id)
  read_data_from_excel(s3_key=s3_key)         ← no local path

Lambda MCP server (new):
  parse_pdf(s3_key, session_id)
    → _s3_download(s3_key) → /tmp
    → pdf_parser.parse_pdf(local_path)
    → _s3_put_json("{session_id}/mcp-cache/{doc_id}.json", {tables, metadata})
    → return {doc_id, page_count, table_count}

  list_tables / get_table_headers / get_table_rows / get_table_metadata / search_tables
    (doc_id, session_id)
    → _s3_get_json("{session_id}/mcp-cache/{doc_id}.json")
    → return requested slice

  get_workbook_metadata / read_data_from_excel / get_merged_cells
    (s3_key)
    → _s3_download(s3_key) → /tmp
    → openpyxl.load_workbook(path)
    → return result

Backend config:
  LAMBDA_MCP_URL set   → single MCP_SERVER_CONFIG entry pointing at Lambda
  LAMBDA_MCP_URL unset → dual Docker config (unchanged local dev)
```

## Implementation Units

- [ ] **Unit 1: Lambda combined MCP server**

**Goal:** Create `lambda/server.py` — all 9 MCP tools in one FastMCP instance, S3-backed PDF cache, S3-key-based Excel tools.

**Requirements:** R1, R2, R3

**Dependencies:** None

**Files:**
- Create: `lambda/server.py`
- Create: `lambda/layer-requirements.txt`

**Approach:**
- S3 helpers: `_s3_download(s3_key) -> Path` (download to `/tmp`, skip if warm), `_s3_put_json(key, data)`, `_s3_get_json(key) -> dict` (raises `ValueError` if not found)
- `BUCKET_NAME = os.environ["BUCKET_NAME"]`
- PDF tools: all accept `doc_id: str, session_id: str`; cache key is `{session_id}/mcp-cache/{doc_id}.json`
  - `parse_pdf(s3_key, session_id)` → download → call `parser.pdf_parser.parse_pdf` → put JSON to S3 → return `{doc_id, page_count, table_count}`
  - `list_tables`, `get_table_headers`, `get_table_rows`, `get_table_metadata`, `search_tables` → `_s3_get_json(cache_key)` → return slice
- Excel tools: all accept `s3_key: str`
  - `get_workbook_metadata(s3_key)` → download → `openpyxl.load_workbook(read_only=True)` → `{sheets: [{name, rows, cols}]}`
  - `read_data_from_excel(s3_key, sheet_name, start_row, end_row)` → download → load sheet → list of row dicts
  - `get_merged_cells(s3_key, sheet_name)` → download → `ws.merged_cells.ranges` → list of range strings
- Copy `_flatten_tables` and `_infer_title` helpers from `pdf-reader-mcp/src/server.py`
- `mcp = FastMCP("combined-mcp", stateless_http=True, json_response=True)`

**Patterns to follow:**
- `pdf-reader-mcp/src/server.py` — existing tool logic for `_flatten_tables`, `_infer_title`, tool function structure
- Keep tool return schemas identical to the existing tools so `plan.py` and `extract.py` don't need prompt changes for schema

**Test scenarios:**
- Happy path PDF: `parse_pdf(s3_key="{session_id}/input/test.pdf", session_id="{session_id}")` → S3 cache object created at `{session_id}/mcp-cache/{doc_id}.json` → returns dict with `doc_id`, `page_count`, `table_count`
- Happy path PDF: `list_tables(doc_id="{doc_id}", session_id="{session_id}")` → reads S3 cache → returns non-empty list of table summaries
- Cross-container PDF: parse in one call, query `list_tables` in a separate call with fresh process → S3 cache hit → returns same data
- Error path PDF: `list_tables` with unknown `doc_id` → `_s3_get_json` raises `ValueError` → tool returns structured error `{"error": "doc_id not found"}`
- Warm container PDF: calling `parse_pdf` twice with same `s3_key` → second call skips S3 download (`/tmp` hit) but still writes cache (idempotent)
- Happy path Excel: `get_workbook_metadata(s3_key="{session_id}/input/rates.xlsx")` → downloads from S3 → returns sheet names and dimensions
- Happy path Excel: `read_data_from_excel(s3_key=..., sheet_name="Sheet1")` → returns list of row dicts with correct headers
- Error path Excel: `s3_key` points to a non-existent key → boto3 `NoSuchKey` caught → tool returns structured error
- Tools list: `POST /mcp` with `{"method":"tools/list"}` → 9 tools listed with correct names

**Verification:**
- Run `python lambda/server.py` locally with `BUCKET_NAME` and AWS creds set → `POST localhost:8000/mcp` with `tools/list` → 9 tools in response
- `parse_pdf` then `list_tables` in sequence → second call reads from S3 without error

---

- [ ] **Unit 2: Lambda entrypoint (Mangum wrapper)**

**Goal:** Create `lambda/handler.py` — wraps the FastMCP ASGI app for Lambda invocation.

**Requirements:** R3

**Dependencies:** Unit 1

**Files:**
- Create: `lambda/handler.py`

**Approach:**
- `from server import mcp`
- `app = mcp.streamable_http_app()`
- `lambda_handler = Mangum(app, lifespan="off")` — `lifespan="off"` prevents ASGI startup/shutdown errors in Lambda's stateless model
- No custom routing — Mangum + FastMCP handle all dispatch

**Test scenarios:**
- Smoke test: `python -c "from handler import lambda_handler; print('ok')"` exits without import errors
- Synthetic event: `{rawPath: "/mcp", requestContext: {http: {method: "POST"}}, body: '{"method":"tools/list"}'}` → `lambda_handler(event, {})` → status 200 with tools array
- Test expectation: unit tests are smoke only — full integration covered by Unit 1 + Unit 5 E2E

**Verification:**
- Import smoke test passes with no errors

---

- [ ] **Unit 3: Packaging scripts**

**Goal:** Create `lambda/build-layer.sh` and `lambda/build-function.sh` to produce Layer ZIP and function ZIP.

**Requirements:** R3

**Dependencies:** Unit 1, Unit 2

**Files:**
- Create: `lambda/build-layer.sh`
- Create: `lambda/build-function.sh`

**Approach:**
- `build-layer.sh`: `pip install -r layer-requirements.txt --platform manylinux2014_x86_64 --python-version 3.14 --implementation cp --only-binary=:all: --target python/lib/python3.14/site-packages/` → `zip -r layer.zip python/`
- `build-function.sh`: copy `lambda/server.py`, `lambda/handler.py` into `package/`; copy `backend/src/parser/` into `package/parser/` (import path in `server.py` must be `from parser.pdf_parser import ...`); ensure `package/parser/__init__.py` exists; `zip -r function.zip .` from `package/`
- Confirm `function.zip` < 10 MB (code only)

**Test scenarios:**
- Test expectation: none — packaging scripts; validated by size checks and smoke import test

**Verification:**
- `bash build-layer.sh` → `layer.zip` ~48 MB (confirmed in plan 011 research)
- `bash build-function.sh` → `function.zip` < 10 MB
- `unzip -l function.zip | grep pdf_parser` confirms parser is included

---

- [ ] **Unit 4: AWS deployment script**

**Goal:** Create `lambda/deploy.sh` — idempotent AWS CLI commands for Layer, Lambda function, and API Gateway HTTP API.

**Requirements:** R3, R6

**Dependencies:** Unit 3

**Files:**
- Create: `lambda/deploy.sh`

**Approach:**
- Publish Lambda Layer: `aws lambda publish-layer-version --layer-name combined-mcp-deps --zip-file fileb://layer.zip --compatible-runtimes python3.14` → capture `LayerVersionArn`
- Create or update Lambda function: runtime `python3.14`, architecture `x86_64`, handler `handler.lambda_handler`, memory 1024 MB, timeout 60 s, env vars `BUCKET_NAME=gen-ai-dev-team`, `AWS_DEFAULT_REGION=us-east-1`
- Create API Gateway HTTP API: `POST /mcp` and `GET /mcp` routes, Lambda integration payload format 2.0, auto-deploy `$default` stage
- Add Lambda invoke permission for API Gateway
- Print the final `https://{api-id}.execute-api.us-east-1.amazonaws.com/mcp` URL

**IAM pre-requisite (manual, once):** Lambda execution role needs `AWSLambdaBasicExecutionRole` + inline S3 `GetObject`/`PutObject` on `arn:aws:s3:::gen-ai-dev-team/*`

**Test scenarios:**
- Test expectation: none — infra script; validated by Unit 5 E2E test

**Verification:**
- `curl -X POST https://{api-id}.../mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}'` → JSON with 9 tools

---

- [ ] **Unit 5: Backend config — add `LAMBDA_MCP_URL` feature flag**

**Goal:** Add `LAMBDA_MCP_URL` to `config.py` and update `mcp_config.py` so the backend routes to Lambda when the env var is set, and falls back to Docker URLs when it is not.

**Requirements:** R4, R5, R6

**Dependencies:** Unit 4 (Lambda URL must exist before testing end-to-end)

**Files:**
- Modify: `backend/src/config.py`
- Modify: `backend/src/agent/tools/mcp_config.py`
- Modify: `backend/.env.example`

**Approach:**
- `config.py`: add `lambda_mcp_url: str = ""`
- `mcp_config.py`: if `config.lambda_mcp_url` is non-empty → `MCP_SERVER_CONFIG = {"combined": {"url": config.lambda_mcp_url, "transport": "streamable_http"}}` with combined tool allowlist (`PDF_TOOL_ALLOWLIST + EXCEL_TOOL_ALLOWLIST`); else keep existing dual-server config unchanged
- `.env.example`: add `LAMBDA_MCP_URL=  # set to Lambda API GW URL; leave blank for Docker`

**Test scenarios:**
- `LAMBDA_MCP_URL` set → `MCP_SERVER_CONFIG` has single `"combined"` key pointing at Lambda URL
- `LAMBDA_MCP_URL` not set → `MCP_SERVER_CONFIG` has `"pdf_reader"` and `"excel_reader"` keys (unchanged dual-server config)
- Regression: all existing tests in `backend/tests/` pass without modification

**Verification:**
- `make test-backend` passes with no failures

---

- [ ] **Unit 6: `ingest_node` — switch to S3-key-based MCP calls**

**Goal:** Update `ingest_node` to call `parse_pdf(s3_key, session_id)` and Excel tools with `s3_key` instead of downloading files locally and passing local paths.

**Requirements:** R1, R2, R4

**Dependencies:** Unit 5

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`
- Modify: `backend/src/agent/state.py`
- Test: `backend/tests/test_agent_graph.py`
- Test: `backend/tests/test_e2e_pipeline.py`

**Approach:**
- `state.py` `DocumentRef`: add `session_id: str` field to carry `thread_id` through state for use in plan and extract nodes
- `ingest_node`: extract `thread_id = config.get("configurable", {}).get("thread_id", "")` at entry
- `_parse_pdf`: remove local S3 download and `/tmp` write; call `parse_pdf(s3_key=s3_key, session_id=thread_id)` via MCP; use returned `doc_id` in `DocumentRef`
- `_parse_excel`: remove local S3 download and `/data/excel` write; call `get_workbook_metadata(s3_key=s3_key)` via MCP; set `doc_id = f"excel:{s3_key}"`
- `DocumentRef` in state stores `s3_key` and `session_id`; `local_path` field can be kept as empty string for backwards compat with any downstream code that reads it without crashing
- Remove the `boto3.client("s3")` download block from `_parse_all_documents` — Lambda MCP handles download

**Patterns to follow:**
- `backend/src/agent/nodes/plan.py` — how `thread_id` is extracted from `config` (line 157)

**Test scenarios:**
- Happy path PDF: `ingest_node` called with state containing `s3_keys=["{session_id}/input/test.pdf"]` → MCP `parse_pdf` called with `s3_key` and `session_id` → `documents` list contains one entry with `doc_id`, `s3_key`, `session_id`
- Happy path Excel: `ingest_node` called with state containing `s3_keys=["{session_id}/input/rates.xlsx"]` → MCP `get_workbook_metadata` called with `s3_key` → `documents` list contains one entry
- Multi-file: `s3_keys` contains both PDF and Excel → both parsed → `documents` has two entries with correct `type` fields
- Error path: MCP returns error for `parse_pdf` → `ingest_node` returns `{"phase": "error", "error": ...}`
- Regression: `test_e2e_pipeline.py` E2E tests pass (they monkeypatch MCP tools — update mocks to match new `s3_key`/`session_id` signatures)

**Verification:**
- Upload a PDF through the UI → backend log shows `parse_pdf` called with `s3_key` and `session_id` → no "Unknown doc_id" error in subsequent plan node

---

- [ ] **Unit 7: `plan_node` — fix `docs_context` and add `parse_pdf` to allowed tools**

**Goal:** Fix the two plan-node issues: expose `s3_key` and `session_id` (not `local_path`) in the LLM context, and add `parse_pdf` to `PLAN_MCP_TOOLS` so the LLM can re-cache a document if needed.

**Requirements:** R1, R2, R4

**Dependencies:** Unit 6

**Files:**
- Modify: `backend/src/agent/tools/mcp_config.py`
- Modify: `backend/src/agent/nodes/plan.py`
- Modify: `backend/src/agent/prompts/plan.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- `mcp_config.py`: add `"parse_pdf"` to `PLAN_MCP_TOOLS`
- `plan.py` `docs_context` string: replace `local_path` with `s3_key` and `session_id` fields from `DocumentRef`; do not expose `local_path` to the LLM
- `prompts/plan.py` Step 1: update EXECUTION SEQUENCE to instruct: "For each PDF document, call `parse_pdf(s3_key=<s3_key>, session_id=<session_id>)` to ensure it is cached before calling `list_tables`"
- The prompt must make clear that `session_id` comes from the `Documents Available` section, not invented

**Patterns to follow:**
- `backend/src/agent/prompts/plan.py` — existing Step 1 structure; extend, do not rewrite

**Test scenarios:**
- `docs_context` does not contain `local_path` for any document
- `docs_context` contains `s3_key` and `session_id` for each document
- `PLAN_MCP_TOOLS` includes `"parse_pdf"`
- LLM tool dispatch loop: when `parse_pdf` is called by LLM, `tool_fn` is found in `tools_by_name` and invoked (not "Unknown tool")
- Regression: `test_agent_graph.py` tests that mock LLM tool calls pass with updated tool list

**Verification:**
- Run `make test-backend` — all tests pass
- In a live session, backend logs show LLM calling `parse_pdf` then `list_tables` without errors

---

- [ ] **Unit 8: `extraction_node` — pass `session_id` to PDF tools and `s3_key` to Excel tools**

**Goal:** Update `_extract_pdf_table` to pass `session_id` alongside `doc_id`, and `_extract_excel_table` to pass `s3_key` instead of `filename`.

**Requirements:** R1, R2, R4

**Dependencies:** Unit 6

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Test: `backend/tests/test_e2e_pipeline.py`

**Approach:**
- `_extract_pdf_table`: add `session_id: str` parameter; include `session_id` in `get_table_rows` and `get_table_metadata` MCP calls
- `_extract_excel_table`: change MCP call from `{"filepath": filename}` to `{"s3_key": doc_ref.get("s3_key")}` — removes the absolute-path bug permanently
- `_run_extraction`: pass `session_id` (from `config` or from `doc_ref.get("session_id")`) when calling `_extract_pdf_table`
- The `docs_by_id` lookup key (`doc_id`) is unchanged

**Patterns to follow:**
- `backend/src/agent/nodes/extract.py:86` — `docs_by_id` lookup pattern; keep it unchanged

**Test scenarios:**
- PDF extraction: `_extract_pdf_table` called with `doc_id` and `session_id` → `get_table_rows` MCP invocation includes both fields → rows returned
- Excel extraction: `_extract_excel_table` called with `doc_ref` containing `s3_key` → MCP receives `{"s3_key": ...}` not `{"filepath": "C:/..."}` → data returned
- Error path: MCP `get_table_rows` returns `{"error": ...}` → extraction logs error and breaks the row loop gracefully (existing behavior preserved)
- Regression: `test_e2e_pipeline.py` E2E test with mock MCP passes

**Verification:**
- Upload a PDF + Excel together → extraction node completes with real data in `cir_document` → export node produces a non-empty CSV

## System-Wide Impact

- **Interaction graph**: `ingest_node` → `mcp_config.py` → `MultiServerMCPClient` → Lambda `/mcp` → S3 cache. No changes to graph topology, HITL nodes, or export logic.
- **Error propagation**: Lambda cold starts add ~1–2 s on first invocation. FastMCP tool errors return `isError: true` in MCP result (not HTTP 5xx). LangGraph error handling is unchanged.
- **State lifecycle risks**: `DocumentRef.session_id` must be populated by `ingest_node` before `plan_node` and `extract_node` run — these nodes must not silently proceed with an empty `session_id`. `s3_key` was already in `DocumentRef`; `session_id` is additive.
- **API surface parity**: `post_session.py` reviewer reads `doc_id` and `filename` from documents — these fields are unchanged.
- **Integration coverage**: The end-to-end correctness proof is: upload PDF + Excel → ingest → plan produces real column assignments (not fallback) → extraction produces non-empty `cir_document`. This cannot be verified by unit tests alone — requires a live session with the Lambda MCP running and real S3 access.
- **Unchanged invariants**: Tool names in `PLAN_MCP_TOOLS` and `EXTRACT_MCP_TOOLS` are unchanged except for adding `parse_pdf` to `PLAN_MCP_TOOLS`. LangGraph node names, HITL interrupt contracts, and export logic are unchanged.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| FastMCP version doesn't accept `stateless_http` or `json_response` as constructor args | Check installed version before implementing; fallback is `mcp.settings.json_response = True` after instantiation |
| API Gateway 29 s hard timeout for large PDF parsing | Lambda timeout is 60 s but API GW cuts at 29 s. Test against largest sample PDF in `sample-data/`. If parsing exceeds 20 s, return `doc_id` early and write cache async — flag as implementation decision |
| `pdf_parser.py` relative imports break when copied into Lambda `package/` | Import in `server.py` must be `from parser.pdf_parser import ...` (not the `sys.path` hack in `pdf-reader-mcp/src/server.py`). Confirm `package/parser/__init__.py` exists |
| `test_e2e_pipeline.py` mocks `parse_pdf` with `local_path` signature — breaks when signature changes to `s3_key` | Update mock signatures in `test_e2e_pipeline.py` and `conftest.py` when implementing Units 6–8 |
| `DocumentRef.local_path` is read by code outside the mapped files | Grep for all `local_path` references before removing the field; keep it as an optional empty string if read anywhere |
| Excel `read_data_from_excel` schema change (from `filepath` to `s3_key`) breaks extraction silently | `_extract_excel_table` must be updated in the same PR as Unit 1 Lambda server — keep argument names consistent |

## Documentation / Operational Notes

- Add `LAMBDA_MCP_URL` to `CLAUDE.md` commands table and `.env.example`
- Lambda logs: CloudWatch `/aws/lambda/combined-mcp`
- S3 cache path: `{session_id}/mcp-cache/{doc_id}.json` — objects persist until lifecycle rule is added (deferred)
- `BUCKET_NAME` env var controls the bucket in Lambda — same value as backend (`gen-ai-dev-team`)

## Sources & References

- **Origin document:** [docs/plans/2026-05-08-011-feat-mcp-servers-aws-lambda-plan.md](docs/plans/2026-05-08-011-feat-mcp-servers-aws-lambda-plan.md)
- `pdf-reader-mcp/src/server.py` — PDF tool logic to port
- `backend/src/agent/tools/mcp_config.py` — MCP client config to extend
- `backend/src/agent/nodes/ingest.py` — primary call site for document parsing
- `backend/src/agent/nodes/plan.py` — LLM tool loop and `docs_context`
- `backend/src/agent/nodes/extract.py` — MCP call sites for extraction
- `backend/src/parser/pdf_parser.py` — must be bundled in Lambda function ZIP
- `backend/tests/test_e2e_pipeline.py` — regression guard for the full pipeline
