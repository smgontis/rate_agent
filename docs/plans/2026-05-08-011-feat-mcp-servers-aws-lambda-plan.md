---
title: "feat: Deploy both MCP servers to a single AWS Lambda"
type: feat
status: active
date: 2026-05-08
---

# feat: Deploy both MCP servers to a single AWS Lambda

## Overview

Replace the two Docker-hosted MCP servers (PDF Reader on :5001, Excel on :8017) with a single AWS Lambda function exposed via API Gateway HTTP API. The Lambda combines all 9 MCP tools into one endpoint and uses S3 as the cache/storage layer — eliminating both the Docker volume dependency and the existing in-memory cache bugs.

## Problem Frame

### Current architecture (broken in two ways)

**PDF (in-memory cache bug):**
```
upload → S3
ingest → download S3 → /tmp/file.pdf → parse_pdf() → _cache["abc123"] = {tables}
plan   → list_tables("abc123") → _cache["abc123"] → "Unknown doc_id" if process restarted
```
The parsed tables live only in RAM. Any process restart (or different Lambda container) loses them.

**Excel (path bug):**
```
ingest → download S3 → C:\Users\sm_gontis\excel_files\file.xlsx → doc_id = "excel:file.xlsx"
plan   → read_data_from_excel("C:\Users\...") → "must be relative path" error
```
The absolute Windows path is baked into the doc_id. The Excel MCP rejects it.

### Target architecture (stateless, S3-backed)

```
upload → S3: {session_id}/input/file.pdf

parse_pdf(s3_key="{session_id}/input/file.pdf")
  → Lambda downloads to /tmp
  → parses tables
  → writes {session_id}/mcp-cache/{doc_id}.json to S3
  → returns doc_id

list_tables(doc_id="{doc_id}", session_id="{session_id}")
  → reads {session_id}/mcp-cache/{doc_id}.json from S3
  → returns tables (works from ANY Lambda container)

get_workbook_metadata(s3_key="{session_id}/input/file.xlsx")
  → Lambda downloads to /tmp
  → openpyxl reads it
  → returns sheet names + metadata
```

Every tool call is stateless. No shared volume. No in-memory state required.

## Requirements Trace

- R1. All 9 MCP tools available at a single HTTPS endpoint via API Gateway HTTP API
- R2. PDF tools use S3 as cache — `parse_pdf` writes, all other PDF tools read — works across Lambda containers
- R3. Excel tools accept `s3_key`, download to `/tmp` per call — no shared volume, no path bugs
- R4. S3 structure follows session-based prefix: `{session_id}/input/`, `{session_id}/output/`, `{session_id}/mcp-cache/`
- R5. Bucket name read from `BUCKET_NAME` env var (already used by backend)
- R6. Deployed as ZIP + Lambda Layer via AWS CLI, runtime `python3.14`
- R7. Backend config change is minimal — one env var (`LAMBDA_MCP_URL`) overrides both Docker MCP URLs

## Scope Boundaries

- Does not change the FastAPI backend, LangGraph graph, or frontend
- Does not add authentication to the Lambda endpoint (same trust model as current Docker setup)
- Does not migrate the backend itself to Lambda
- Excel tools are re-implemented with `openpyxl` — `excel-mcp-server` subprocess is not used

### Deferred to Separate Tasks

- IAM auth (API key / Cognito) on the MCP endpoint: separate security PR
- Provisioned Concurrency for cold-start reduction: post-deploy optimization
- S3 lifecycle rule to auto-expire `mcp-cache/` objects after 24 h: ops follow-up

## Context & Research

### Relevant Code and Patterns

- `pdf-reader-mcp/src/server.py` — FastMCP server; all 6 PDF tools; `_cache` dict that must be replaced with S3 reads/writes
- `pdf-reader-mcp/pyproject.toml` — deps: `fastmcp>=2.0.0`, `opendataloader-pdf>=0.1.0`
- `backend/src/agent/tools/mcp_config.py` — `PDF_MCP_URL`, `EXCEL_MCP_URL`, tool allowlists
- `backend/src/agent/nodes/ingest.py` — calls `parse_pdf(file_path=...)` and Excel tools; must switch to `s3_key=`; must pass `session_id` for S3 cache scoping
- `backend/src/config.py` — Pydantic BaseSettings; reads `BUCKET_NAME`, `PDF_MCP_URL`, `EXCEL_MCP_URL` from env
- `backend/src/parser/pdf_parser.py` — actual PDF parse logic imported by the MCP server; must be copied into Lambda ZIP

### Confirmed Lambda Layer Facts

- Layer built and verified: **108 MB unzipped, 48 MB zipped** — within Lambda limits (250 MB / 50 MB)
- All packages resolved without error: `fastmcp`, `opendataloader-pdf`, `openpyxl`, `mangum`
- Build command: `pip install -r layer-requirements.txt --platform manylinux2014_x86_64 --python-version 3.14 --implementation cp --only-binary=:all: --target python/lib/python3.14/site-packages/`
- Runtime: `python3.14` on Amazon Linux 2023 (supported until Jun 30, 2029)

### External References

- [Medium — Lambda Web Adapter + FastMCP](https://medium.com/@shahkintur/a-complete-guide-deploying-a-mcp-server-on-aws-lambda-and-connecting-it-to-agentcore-gateway-87179189ab9b): source of `stateless_http=True` and `json_response=True` flags — key for API Gateway compatibility
- [Medium — FastAPI on Lambda via Mangum](https://medium.com/@kaliarch/deploying-python-fastapi-on-aws-lambda-a-practical-guide-66c9df217cdc): Mangum adapter pattern; `manylinux` platform flag for binary deps
- [hidekazu-konishi — complete guide](https://hidekazu-konishi.com/entry/mcp_server_aws_lambda_complete_guide.html): stdio subprocess adapter pattern (considered, ruled out — subprocess overhead, no in-process cache)
- [dev.to — awslabs mcp-lambda-handler](https://dev.to/zhizhiarv/hosting-remote-mcp-server-on-aws-lambda-for-nearly-free-2h8j): ruled out — incompatible with FastMCP

## Key Technical Decisions

- **Mangum + FastMCP ASGI** instead of subprocess adapter: `FastMCP(stateless_http=True, json_response=True).streamable_http_app()` returns a Starlette ASGI app; Mangum wraps it for Lambda. No subprocess per invocation. Works with ZIP + API Gateway HTTP API.

- **`json_response=True` is required**: API Gateway buffers all responses. FastMCP's default `text/event-stream` (SSE) breaks through API Gateway. `json_response=True` switches to plain JSON — API Gateway handles it correctly.

- **S3 replaces `_cache` dict**: In-memory cache is fragile (lost on restart) and completely broken on Lambda (each container has its own memory). Writing parsed data to `{session_id}/mcp-cache/{doc_id}.json` makes all tool calls stateless and container-agnostic. This also fixes the existing Docker bug.

- **Re-implement Excel tools with `openpyxl`**: `excel-mcp-server` is a third-party black-box FastMCP app — we cannot import its tool functions. Re-implementing `get_workbook_metadata`, `read_data_from_excel`, `get_merged_cells` with `openpyxl` is ~60 lines and avoids subprocess complexity.

- **Lambda Layer for heavy deps**: `opendataloader-pdf` + `fastmcp` + `openpyxl` + `mangum` go in a Layer (confirmed 48 MB zipped). Function ZIP contains only code (~50 KB). Faster deploys, cleaner separation.

- **`session_id` added to all PDF tool signatures**: PDF tools need `session_id` to locate `mcp-cache/` objects in S3. This is a breaking change to the tool API — `ingest.py` must pass it.

## S3 Structure

```
s3://{BUCKET_NAME}/
  {session_id}/
    input/
      file.pdf            ← uploaded by frontend (presigned PUT)
      file.xlsx           ← uploaded by frontend (presigned PUT)
    output/
      extracted.csv       ← agent output (unchanged)
    mcp-cache/
      {doc_id}.json       ← written by parse_pdf, read by PDF query tools
```

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification.*

```
API Gateway HTTP API
  ANY /mcp  ──► Lambda (ZIP + Layer)
                  handler.py
                    Mangum(asgi_app, lifespan="off")
                      │
                    lambda/server.py
                    FastMCP("combined-mcp",
                            stateless_http=True,
                            json_response=True)
                      │
                      ├── [PDF tools]
                      │   parse_pdf(s3_key, session_id)
                      │     → download to /tmp
                      │     → parse via pdf_parser
                      │     → PUT {session_id}/mcp-cache/{doc_id}.json
                      │     → return {doc_id, page_count, table_count}
                      │
                      │   list_tables / get_table_headers /
                      │   get_table_rows / get_table_metadata /
                      │   search_tables (doc_id, session_id)
                      │     → GET {session_id}/mcp-cache/{doc_id}.json
                      │     → return requested slice
                      │
                      └── [Excel tools]
                          get_workbook_metadata /
                          read_data_from_excel /
                          get_merged_cells (s3_key)
                            → download to /tmp
                            → openpyxl.load_workbook
                            → return result

Backend:
  ingest.py calls parse_pdf(s3_key=state["s3_key"], session_id=state["thread_id"])
  plan.py / extract.py call list_tables(doc_id=state["doc_id"], session_id=state["thread_id"])
```

## Output Structure

```
lambda/
  server.py             ← combined FastMCP (PDF + Excel tools, S3 cache)
  handler.py            ← Mangum(server.streamable_http_app()) → lambda_handler
  layer-requirements.txt ← deps that go in the Layer
  build-layer.sh        ← pip install to python/lib/python3.14/site-packages/
  build-function.sh     ← zip server.py + handler.py + parser/ → function.zip
  deploy.sh             ← AWS CLI: create/update Layer + function + API Gateway
```

## Implementation Units

- [ ] **Unit 1: Combined FastMCP Lambda server**

**Goal:** Create `lambda/server.py` — one FastMCP instance with all 9 tools, S3-backed PDF cache, S3-key-based Excel tools.

**Requirements:** R1, R2, R3, R4, R5

**Dependencies:** None

**Files:**
- Create: `lambda/server.py`
- Create: `lambda/layer-requirements.txt`

**Approach:**

*S3 helpers (shared by both tool groups):*
- `_s3_download(s3_key) -> Path` — downloads `s3://{BUCKET_NAME}/{s3_key}` to `/tmp/{sha256(s3_key)}.{ext}`, skips if already present (warm container cache)
- `_s3_put_json(key, data)` — writes JSON to S3
- `_s3_get_json(key) -> dict` — reads JSON from S3; raises `ValueError` if not found (tool returns structured error)
- `BUCKET_NAME = os.environ["BUCKET_NAME"]`

*PDF tools — signature change:* all accept `doc_id: str, session_id: str`; cache key is `{session_id}/mcp-cache/{doc_id}.json`

- `parse_pdf(s3_key, session_id)`: download → call `_parse_pdf(local_path)` from `parser.pdf_parser` → build cache dict `{tables, metadata}` → `_s3_put_json(f"{session_id}/mcp-cache/{doc_id}.json", cache)` → return `{doc_id, page_count, table_count}`
- `list_tables(doc_id, session_id)`: `_s3_get_json(cache_key)["tables"]` → return summaries
- `get_table_headers(doc_id, table_index, session_id)`: fetch cache → return headers for table at index
- `get_table_rows(doc_id, table_index, session_id, page, page_size)`: fetch cache → return paginated rows
- `get_table_metadata(doc_id, table_index, session_id)`: fetch cache → return metadata
- `search_tables(doc_id, query, session_id)`: fetch cache → filter tables/rows by query string

*Excel tools — new implementation with openpyxl:*
- `get_workbook_metadata(s3_key)`: download → `openpyxl.load_workbook(path, read_only=True)` → return `{sheets: [{name, rows, cols}]}`
- `read_data_from_excel(s3_key, sheet_name, start_row, end_row)`: download → load sheet → return rows as list of dicts
- `get_merged_cells(s3_key, sheet_name)`: download → `ws.merged_cells.ranges` → return list of range strings

*Init:*
- `mcp = FastMCP("combined-mcp", stateless_http=True, json_response=True)`

`layer-requirements.txt`:
```
fastmcp>=2.0.0
opendataloader-pdf>=0.1.0
openpyxl>=3.1.0
mangum>=0.19.0
```

**Patterns to follow:**
- `pdf-reader-mcp/src/server.py` — existing tool function logic, `_flatten_tables`, `_infer_title`; replace `_cache[doc_id]` reads/writes with `_s3_put_json`/`_s3_get_json`

**Test scenarios:**
- Happy path: `parse_pdf(s3_key="{session_id}/input/test.pdf", session_id="{session_id}")` → S3 cache object created, returns `{doc_id, page_count, table_count}`
- Happy path: `list_tables(doc_id="{doc_id}", session_id="{session_id}")` → fetches from S3 cache → returns table list
- Warm container: calling `parse_pdf` twice with the same `s3_key` → second call skips S3 download (file in `/tmp`) but still writes cache (idempotent)
- Cross-container: parse in one invocation, query in another → S3 cache hit → returns data correctly
- Error path: `list_tables` with unknown `doc_id` → `_s3_get_json` returns `ValueError` → tool returns `{isError: true, content: "doc_id not found"}`
- Excel happy path: `get_workbook_metadata(s3_key="{session_id}/input/rates.xlsx")` → returns sheet names and dimensions
- Excel happy path: `read_data_from_excel(s3_key=..., sheet_name="Sheet1")` → returns list of row dicts
- Excel error path: `s3_key` points to a non-existent file → boto3 `NoSuchKey` caught → tool returns structured error

**Verification:**
- Run `python lambda/server.py` locally (set `BUCKET_NAME`, `AWS_DEFAULT_REGION`, temp AWS creds) → `POST localhost:8000/mcp` with `{"method":"tools/list"}` → 9 tools listed
- `parse_pdf` then `list_tables` in sequence → second call reads from S3 without error

---

- [ ] **Unit 2: Lambda entrypoint (Mangum wrapper)**

**Goal:** Create `lambda/handler.py` — wraps the FastMCP ASGI app with Mangum.

**Requirements:** R1, R6

**Dependencies:** Unit 1

**Files:**
- Create: `lambda/handler.py`

**Approach:**
- `from server import mcp`
- `app = mcp.streamable_http_app()`
- `lambda_handler = Mangum(app, lifespan="off")` — `lifespan="off"` prevents ASGI startup/shutdown errors in Lambda's stateless model
- No custom routing — Mangum + FastMCP handle all path/method dispatch

**Test scenarios:**
- Synthetic Lambda event `{rawPath: "/mcp", requestContext: {http: {method: "POST"}}, body: '{"method":"tools/list"}'}` → `lambda_handler(event, {})` → `200` with tools array
- GET `/mcp` → `200` (required for MCP SSE handshake even with `json_response=True`)

**Verification:**
- `python -c "from handler import lambda_handler; print('ok')"` exits without import errors

---

- [ ] **Unit 3: Packaging scripts**

**Goal:** Create `lambda/build-layer.sh` and `lambda/build-function.sh` to produce the Layer ZIP and function ZIP.

**Requirements:** R6

**Dependencies:** Unit 1, Unit 2

**Files:**
- Create: `lambda/build-layer.sh`
- Create: `lambda/build-function.sh`

**Approach:**

`build-layer.sh`:
```
mkdir -p python/lib/python3.14/site-packages
pip install -r layer-requirements.txt \
  --platform manylinux2014_x86_64 \
  --python-version 3.14 \
  --implementation cp \
  --only-binary=:all: \
  --target python/lib/python3.14/site-packages/
cd python && zip -r ../layer.zip . && cd ..
```

`build-function.sh`:
- Create a temp `package/` dir
- Copy `lambda/server.py`, `lambda/handler.py` into `package/`
- Copy `backend/src/parser/` into `package/parser/` — pdf_parser is imported as `from parser.pdf_parser import ...`
- `cd package && zip -r ../function.zip . && cd ..`
- Confirm `function.zip` < 10 MB (code only, no deps)

Key: the import in `server.py` must be `from parser.pdf_parser import ...` (not the `sys.path` hack from the original server.py which points to `../../backend/src`).

**Test scenarios:**
- Test expectation: none — packaging scripts; validated by size checks and import smoke test

**Verification:**
- `bash build-layer.sh` → `layer.zip` ~48 MB
- `bash build-function.sh` → `function.zip` < 10 MB
- `unzip -l function.zip | grep pdf_parser` confirms parser is included

---

- [ ] **Unit 4: AWS deployment script**

**Goal:** Create `lambda/deploy.sh` — idempotent AWS CLI commands for Layer, Lambda function, and API Gateway HTTP API.

**Requirements:** R6

**Dependencies:** Unit 3

**Files:**
- Create: `lambda/deploy.sh`

**Approach:**

*IAM role* (pre-requisite — manual or scripted once):
- Trust: `lambda.amazonaws.com`
- Policies: `AWSLambdaBasicExecutionRole` + inline S3 `GetObject`/`PutObject` on `arn:aws:s3:::gen-ai-dev-team/*`

*Layer:*
- `aws lambda publish-layer-version --layer-name combined-mcp-deps --zip-file fileb://layer.zip --compatible-runtimes python3.14`
- Capture `LayerVersionArn` from output

*Lambda function:*
- `aws lambda create-function` (or `update-function-code` if exists)
- Runtime: `python3.14`, architecture: `x86_64`
- Handler: `handler.lambda_handler`
- Memory: `1024` MB
- Timeout: `60` s
- Layers: `[LayerVersionArn]`
- Env vars: `BUCKET_NAME=gen-ai-dev-team`, `AWS_DEFAULT_REGION=us-east-1`

*API Gateway HTTP API:*
- `aws apigatewayv2 create-api --protocol-type HTTP --name combined-mcp-api`
- Lambda integration: payload format version `2.0`
- Routes: `POST /mcp` and `GET /mcp`
- Auto-deploy `$default` stage
- `aws lambda add-permission` for API Gateway invoke

*Output:* print `https://{api-id}.execute-api.us-east-1.amazonaws.com/mcp`

**Test scenarios:**
- Test expectation: none — infra script; validated in Unit 5 end-to-end test

**Verification:**
- `curl -X POST https://{api-id}.../mcp -H "Content-Type: application/json" -d '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' ` returns JSON with 9 tools listed

---

- [ ] **Unit 5: Backend config and ingest update**

**Goal:** Update backend to use the Lambda endpoint and pass `s3_key` + `session_id` to MCP tools instead of local file paths.

**Requirements:** R7

**Dependencies:** Unit 4 (Lambda URL must exist)

**Files:**
- Modify: `backend/src/config.py`
- Modify: `backend/src/agent/tools/mcp_config.py`
- Modify: `backend/src/agent/nodes/ingest.py`
- Modify: `backend/.env.example`

**Approach:**

`config.py`:
- Add `LAMBDA_MCP_URL: str = ""` — empty = use Docker URLs (local dev unchanged)

`mcp_config.py`:
- If `LAMBDA_MCP_URL` set → single-server config with combined allowlist (`PDF_TOOL_ALLOWLIST + EXCEL_TOOL_ALLOWLIST`)
- Else → existing dual-server config (local dev works as before)

`ingest.py` — two changes:
1. Replace `parse_pdf(file_path=local_path)` with `parse_pdf(s3_key=state["s3_key"], session_id=state["thread_id"])`
2. Replace Excel tool calls that use local paths with `s3_key=state["s3_key"]`
3. Remove the `download_from_s3` calls that currently precede MCP tool calls — Lambda handles download

`backend/src/agent/state.py` — verify `s3_key` and `thread_id` are already in the state schema; add if missing.

`.env.example`:
- Add `LAMBDA_MCP_URL=  # set to Lambda API GW URL to use cloud MCP; leave blank for Docker`

**Test scenarios:**
- `LAMBDA_MCP_URL` set → `mcp_config` returns single-server entry pointing at Lambda URL
- `LAMBDA_MCP_URL` not set → `mcp_config` returns dual-server entry (existing Docker URLs)
- Integration: upload PDF through UI → ingest calls `parse_pdf(s3_key=..., session_id=...)` → agent proceeds past ingest without "Unknown doc_id" error
- Integration: upload Excel → `get_workbook_metadata(s3_key=...)` returns sheet metadata → plan stage has real data
- Regression: `make test-backend` passes (no existing tests broken by config change)

**Verification:**
- Set `LAMBDA_MCP_URL=<deployed-url>` in `.env`, run `make backend`
- Upload a PDF + Excel together through the UI
- Confirm agent produces a real plan (not the fallback dummy plan) based on actual document content

## System-Wide Impact

- **Interaction graph**: `ingest.py` → `mcp_config.py` → `MultiServerMCPClient` → Lambda `/mcp` → S3 cache. No changes to LangGraph graph topology, HITL nodes, or export logic.
- **Error propagation**: Lambda cold starts add ~1-2 s on first invocation. FastMCP tool errors return `isError: true` in the MCP result (not HTTP 5xx). LangGraph error handling is unchanged.
- **State lifecycle**: S3 `mcp-cache/` objects persist until deleted. If a session is re-opened later and the cache object still exists, `list_tables` will work. Add an S3 lifecycle rule (deferred) to expire after 24 h.
- **Local dev unchanged**: `LAMBDA_MCP_URL` unset → Docker MCP servers used as before. Both paths must accept the same tool argument names after this change.
- **Unchanged invariants**: Tool names, allowlists, and LangGraph node names are unchanged.

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `FastMCP.streamable_http_app()` doesn't accept `json_response=True` as constructor arg in the installed version | Check fastmcp changelog when implementing; fallback is `mcp = FastMCP(...); mcp.settings.json_response = True` |
| API Gateway 29 s integration timeout for slow PDF parsing | Lambda timeout 60 s, but API GW hard limit is 29 s. For large PDFs: `parse_pdf` should return `doc_id` quickly and write cache asynchronously — or increase page chunk size. Flag during implementation. |
| `pdf_parser.py` uses relative imports that break when copied into `package/` | Adjust imports in `server.py` to `from parser.pdf_parser import ...` and ensure `package/parser/__init__.py` exists |
| `/tmp` fills up in a warm container with many different files | `/tmp` is 512 MB by default. Document as known limit; can be increased to 10 GB in Lambda config if needed |
| Excel re-implementation diverges from `excel-mcp-server` behavior | Test against the same sample Excel files in `sample-data/`; keep implementation minimal and matching current tool output schema |

## Documentation / Operational Notes

- Add `LAMBDA_MCP_URL` to project CLAUDE.md commands table
- Lambda logs: CloudWatch `/aws/lambda/combined-mcp`
- S3 cache cleanup: manual or S3 lifecycle rule `{session_id}/mcp-cache/*` → expire after 24 h (deferred)
- Bucket name is controlled entirely by `BUCKET_NAME` env var — no hardcoded bucket references in Lambda code

## Sources & References

- `pdf-reader-mcp/src/server.py` — PDF tool logic to port
- `backend/src/agent/tools/mcp_config.py` — MCP client config to extend
- `backend/src/agent/nodes/ingest.py` — call sites to update
- `backend/src/parser/pdf_parser.py` — must be bundled in function ZIP
- External: [Medium — Lambda Web Adapter + FastMCP](https://medium.com/@shahkintur/a-complete-guide-deploying-a-mcp-server-on-aws-lambda-and-connecting-it-to-agentcore-gateway-87179189ab9b)
- External: [Medium — FastAPI on Lambda via Mangum](https://medium.com/@kaliarch/deploying-python-fastapi-on-aws-lambda-a-practical-guide-66c9df217cdc)
