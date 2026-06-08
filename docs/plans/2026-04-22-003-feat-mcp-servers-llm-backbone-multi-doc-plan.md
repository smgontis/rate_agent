---
title: "feat: MCP Document Servers, LLM Backbone, and Multi-Document Extraction"
type: feat
status: active
date: 2026-04-22
origin: docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md
supersedes: docs/plans/2026-04-21-002-feat-agent-llm-and-skills-layer-plan.md
---

# feat: MCP Document Servers, LLM Backbone, and Multi-Document Extraction

## Overview

This plan supersedes `2026-04-21-002-feat-agent-llm-and-skills-layer-plan.md` and
addresses the three foundational gaps identified during architecture review:

1. **No document reading capability** — the agent has no eyes. `ingest_node` dumps a
   parsed dict into state and the LLM never sees document content directly.
2. **No LLM** — `plan_generation_node` is a YAML lookup, not reasoning. The LLM that
   produces the Extraction Plan was never built.
3. **Single-document only** — `AgentState.parsed_doc` is a single dict. Real carrier
   submissions contain 2–3 related files (PDF base rates + Excel modal factors, multiple
   independent product rate cards, cross-referenced exhibits within one PDF).

The solution is three interconnected pieces:
- A **`pdf-reader-mcp`** server that wraps `opendataloader_pdf` and exposes
  table-navigation tools the LLM calls actively.
- **`excel-mcp-server`** (existing, published package) wired into the agent via
  `langchain-mcp-adapters`.
- A **rewritten `plan_generation_node`** with `ChatBedrockConverse`, a domain system
  prompt, agent tools, and a multi-document context model.

## Problem Frame

The rate extraction agent as built is a config-driven ETL pipeline, not an agent.
It can only handle carriers with pre-written YAML files. It has no ability to reason
about an unfamiliar rate card format, read across multiple documents, or follow an
in-document cross-reference. The LLM — the core of the system — was never introduced.

Three root causes:

- **Context starvation**: `ingest_node` converts the document to a flat dict and stores
  it in state. The LLM (when it exists) would receive a serialised blob, not the ability
  to navigate the document. A 100-page PDF becomes an unusable wall of text.
- **YAML as the decision engine**: carrier YAML files were designed as LLM hints but
  were implemented as the sole decision path. Unknown carrier = system fails.
- **Single-document assumption**: `AgentState.s3_key` (one key) and `parsed_doc` (one
  dict) cannot represent a multi-document session. All three real-world scenarios
  (supplementary docs, independent docs, intra-document cross-references) are blocked.

## Requirements Trace

Carried forward from parent plan:
- R2. Files saved to S3; parsed via appropriate parser.
- R6. Extraction Plan: per-table rate type, carrier config used, column-to-field mapping.
- R7. Agent does not extract until actuary confirms plan.
- R9. Unknown rate type or column mapping → agent asks clarifying questions.
- R13–R15. Per-cell source tracing (requires bbox from MCP, not flat dict).
- R20. Unknown format mid-extraction → agent stops and asks.
- R21. Actuary answers written back to carrier YAML.

New requirements for this plan:
- R-MCP-1. LLM navigates PDF content via MCP tools: list tables, preview headers,
  read rows, search by keyword. Never receives the full document as a blob.
- R-MCP-2. LLM reads Excel content via `excel-mcp-server` tools: workbook metadata,
  cell range reads, merged cell detection.
- R-MCP-3. MCP servers run as always-on infrastructure. Connection is opened per-node,
  not per-session.
- R-MULTI-1. Session accepts 1–N uploaded files (PDF and/or Excel, any mix).
- R-MULTI-2. Scenario B (independent documents): LLM plans and extracts each
  independently; produces one CIRDocument per logical rate table group.
- R-MULTI-3. Scenario A (supplementary documents): LLM identifies join relationships
  between documents (e.g. base rates × modal factors); ExtractionPlanData encodes the
  join rule; extraction_node applies it.
- R-MULTI-4. Scenario C (intra-document cross-reference): LLM follows "See Exhibit B,
  page 47" by calling `search_tables(doc_id, "Exhibit B")` without human intervention.
- R-LLM-1. `plan_generation_node` calls `ChatBedrockConverse` with structured output.
- R-LLM-2. Domain system prompt encodes insurance rate card terminology, column role
  identification heuristics, and output discipline.
- R-LLM-3. Agent tools: `lookup_carrier_hint`, `ask_clarifying_questions`,
  `save_carrier_learning`. MCP tools added automatically via `langchain-mcp-adapters`.
- R-LLM-4. LLM handles unknown carriers from document content alone; YAML is a hint,
  not a requirement.

## Scope Boundaries

- MCP servers are read-only for documents. No write operations on source files.
- The pdf-reader-mcp wraps `opendataloader_pdf`. Docling is explicitly not used for PDF
  — it converts to flat markdown, losing per-cell bbox needed for source preview (R13).
- Excel write tools from `excel-mcp-server` (create, format, chart) are not exposed to
  the agent. Read tools only: `get_workbook_metadata`, `read_data_from_excel`,
  `get_merged_cells`.
- Join rule execution (Scenario A) applies only `multiply` and `lookup` operations in
  v1. Complex joins (weighted average, conditional logic) are deferred.
- Multi-document upload UI (allowing the user to add N files) is a frontend change
  deferred to a separate plan. In v1, the actuary uploads a ZIP or multiple files via
  the existing FileUpload component.

### Deferred to Separate Tasks

- Frontend multi-file upload UI: separate frontend plan.
- Persistent MCP session cache (Redis): v1 uses in-process dict cache per server
  process; Redis upgrade when horizontal scaling is needed.
- Docling integration for non-rate-card PDFs (contracts, policy docs): future use case.

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/state.py` — `AgentState.parsed_doc: Optional[dict]` and
  `AgentState.s3_key: Optional[str]` must change to `documents: list[DocumentRef]`.
- `backend/src/agent/nodes/ingest.py` — currently downloads + parses synchronously.
  Must change to: download → call MCP `parse_pdf`/`parse_excel` → store `doc_id` list.
- `backend/src/agent/nodes/plan.py` — `_build_extraction_plan` is purely rule-based.
  Replace with `ChatBedrockConverse` call.
- `backend/src/parser/pdf_parser.py` — existing parser with bbox capture (Unit 2).
  This becomes the core of `pdf-reader-mcp`. Not replaced.
- `backend/src/config/engine.py` — `CarrierConfig.load()`, `CarrierConfig.write_back()`.
  These become the implementation behind `lookup_carrier_hint` and
  `save_carrier_learning` tools.
- `ref projects/excel-mcp-server.md` — published package `excel-mcp-server`.
  Key read tools: `get_workbook_metadata`, `read_data_from_excel`, `get_merged_cells`.
  Run with: `EXCEL_FILES_PATH=/path uvx excel-mcp-server streamable-http`
- `ref projects/agent file serch .md` — architectural pattern only. Docling → markdown
  approach is NOT used. Pattern of preview→parse→navigate is the right model.
- `backend/pyproject.toml` — `langchain-mcp-adapters` and `opendataloader-pdf` must be
  added. `langchain-aws>=0.2.0` is already present.

### Institutional Learnings

- LAI-866: `ChatBedrockConverse.with_structured_output(PydanticModel, include_raw=True)`
  + `safe_json_parse()` trailing-comma fix. Must be used.
- LAI-866: AWS credentials via IAM role profile. `BEDROCK_MODEL_ID` env var.
- MCP servers are infrastructure, not session components. Open connection per node
  invocation, not per user session. Matches the FastAPI + async pattern already in place.

### External References

- `langchain-mcp-adapters`: `MultiServerMCPClient` — connects LangGraph to MCP servers
  via Streamable HTTP. `client.get_tools()` returns LangChain-compatible tool list.
- `excel-mcp-server`: `pip install excel-mcp-server`. Streamable HTTP transport on
  port 8017. `EXCEL_FILES_PATH` env var sets the working directory.
- `fastmcp` (Python): recommended library for building the `pdf-reader-mcp` server.
  `@mcp.tool()` decorator, `fastmcp.Server` class, Streamable HTTP built-in.

## Key Technical Decisions

- **`opendataloader_pdf` not Docling for PDF**: Docling exports flat markdown; per-cell
  bbox is lost. `opendataloader_pdf` produces structured JSON with per-cell coordinates.
  Bbox is required for source preview (R13/R14). No change to the parser.

- **`pdf-reader-mcp` as a thin FastMCP wrapper**: ~150 lines. The parsing logic is
  already in `backend/src/parser/pdf_parser.py`. The MCP server adds an HTTP interface
  and in-process document cache (`doc_id → parsed result dict`).

- **Excel read-only tools only**: `excel-mcp-server` exposes 27 tools. Only 3 are
  exposed to the agent: `get_workbook_metadata`, `read_data_from_excel`,
  `get_merged_cells`. The `MultiServerMCPClient` `tools` filter list controls this.

- **`AgentState.documents: list[DocumentRef]`** replaces `s3_key` and `parsed_doc`.
  `DocumentRef` carries `doc_id`, `filename`, `type` ("pdf"|"excel"), `s3_key`,
  `local_path` (path the MCP server can access). This is the single state change
  that unlocks all three multi-document scenarios.

- **MCP connection opened inside each node, not at graph level**: `async with
  MultiServerMCPClient(...)` inside `plan_generation_node` and `extraction_node`.
  Graph compilation is unaffected. Each node gets a fresh connection pool.

- **LLM tool dispatch loop capped at 10 rounds**: plan generation may require multiple
  MCP calls (list tables → preview headers → check cross-reference). Cap prevents
  runaway loops. If cap is hit, partial plan is returned with unresolved tables marked
  `needs_clarification: True`.

- **Join rules in ExtractionPlanData** for Scenario A: a `join_rules` list on
  `ExtractionPlanData` carries `{source_doc_id, source_table_id, factor_doc_id,
  factor_table_id, join_key, operation}`. `extraction_node` executes the join after
  reading both tables. LLM decides if a join exists; it is not hardcoded.

- **Scenario C handled by `search_tables` tool**: the pdf-reader-mcp exposes a
  `search_tables(doc_id, query)` tool that does keyword search over table inferred
  titles and page headers. LLM calls this when it detects a cross-reference string.

- **`safe_json_parse` for structured output recovery**: carry LAI-866 pattern.
  `include_raw=True` on `.with_structured_output()`, fallback parse if Bedrock returns
  malformed JSON.

- **System prompt as module-level constant in `plan.py`**: not a separate file.
  Domain knowledge is tightly coupled to plan generation logic. One location to edit
  when prompt needs tuning.

## Open Questions

### Resolved During Planning

- **Q1 — Which PDF parser?** `opendataloader_pdf`. Docling ruled out — loses bbox.
- **Q2 — MCP session lifecycle?** Infrastructure (always-on). Connection opened per
  node, not per session. `doc_id` cache survives between node invocations.
- **Q3 — Multi-doc state field?** `documents: list[DocumentRef]` replaces `s3_key` +
  `parsed_doc`. Single field change unifies all three scenarios.
- **Q4 — Join rule representation?** `join_rules` list on `ExtractionPlanData`.
  LLM populates it; extraction node executes it. v1: multiply and lookup only.
- **Q5 — Which Excel tools to expose?** Three read tools only. Write tools not exposed.
- **Q6 — Cross-reference navigation (Scenario C)?** `search_tables(doc_id, query)` tool
  on the pdf-reader-mcp. LLM calls it when it detects a cross-reference.

### Deferred to Implementation

- Exact `BEDROCK_MODEL_ID` value. Use `BEDROCK_MODEL_ID` env var, default
  `"us.anthropic.claude-sonnet-4-6"`.
- `fastmcp` version pin. Use latest stable at implementation time.
- `langchain-mcp-adapters` version pin. Use latest stable at implementation time.
- Whether `pdf-reader-mcp` runs in the same Docker container as the FastAPI agent or as
  a separate service. Separate service is recommended for process isolation but not
  required for v1.
- `EXCEL_FILES_PATH` mounting strategy for S3-hosted files (download to tmp dir vs
  S3-FUSE mount). Download to tmp dir in v1; S3-FUSE is a future optimisation.

## Output Structure

New files and changes to existing structure:

```
LAI-1393/
├── backend/
│   ├── pyproject.toml               (add langchain-mcp-adapters, fastmcp,
│   │                                 opendataloader-pdf)
│   └── src/
│       └── agent/
│           ├── state.py             (replace s3_key+parsed_doc with documents list)
│           ├── nodes/
│           │   ├── ingest.py        (MCP-based: download → parse via MCP → doc_id)
│           │   └── plan.py          (LLM call, system prompt, tool dispatch loop)
│           └── tools/
│               └── agent_tools.py  (NEW: lookup_carrier_hint, ask_clarifying_questions,
│                                    save_carrier_learning @tool functions)
├── pdf-reader-mcp/                  (NEW: standalone FastMCP server)
│   ├── pyproject.toml
│   └── src/
│       └── server.py               (FastMCP server wrapping opendataloader_pdf)
└── docker-compose.yml               (add pdf-reader-mcp and excel-mcp-server services)
```

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not
> implementation specification. The implementing agent should treat it as context, not
> code to reproduce.*

```mermaid
sequenceDiagram
    participant U as Actuary
    participant FE as Frontend
    participant AG as LangGraph Agent
    participant PDF as pdf-reader-mcp
    participant XLS as excel-mcp-server
    participant LLM as ChatBedrockConverse
    participant S3 as AWS S3

    U->>FE: Upload file(s) (1..N)
    FE->>S3: PUT each file (presigned URL)
    FE->>AG: upload-complete {s3_keys: [...]}

    Note over AG: ingest_node
    AG->>S3: get_object for each file
    AG->>PDF: parse_pdf(local_path) → doc_id_A
    AG->>XLS: get_workbook_metadata(local_path) → doc_id_B
    AG-->>FE: phase=plan_ready, documents=[{doc_id_A,...},{doc_id_B,...}]

    Note over AG: plan_generation_node
    AG->>LLM: [SystemMessage(SYSTEM_PROMPT), HumanMessage(doc list)]
    LLM->>PDF: list_tables(doc_id_A)
    PDF-->>LLM: [{table_id, page, row_count, inferred_title}, ...]
    LLM->>PDF: get_table_headers(doc_id_A, table_id)
    PDF-->>LLM: [{col_index, value, bbox}, ...]
    LLM->>PDF: get_table_rows(doc_id_A, table_id, limit=5)
    PDF-->>LLM: sample rows with per-cell bbox
    LLM->>XLS: read_data_from_excel(doc_id_B, "ModalFactors", "A1:C10")
    XLS-->>LLM: cell grid
    LLM->>AG: agent_tool: lookup_carrier_hint("Navigator")
    AG-->>LLM: carrier YAML config (or null)
    LLM-->>AG: ExtractionPlanData (structured output)
    AG-->>FE: phase=plan_ready, extraction_plan={...}

    Note over AG: HITL confirm
    AG-->>FE: useHumanInTheLoop confirmExtractionPlan
    U->>FE: Confirm
    FE-->>AG: respond("confirmed")

    Note over AG: extraction_node
    AG->>PDF: get_table_rows(doc_id_A, table_id, offset, limit)
    AG->>XLS: read_data_from_excel(doc_id_B, ...)
    AG->>AG: apply join_rules from plan
    AG->>AG: build CIRDocument + ProvenanceSidecar
    AG-->>FE: phase=review_ready
```

**LLM tool dispatch loop (plan_generation_node internals):**

```
messages = [SystemMessage(SYSTEM_PROMPT), HumanMessage(document_context)]
rounds = 0

loop:
  response = await llm.ainvoke(messages)          # LLM reasons, may call tools
  if response has no tool_calls OR rounds >= 10:
      break
  for each tool_call in response.tool_calls:
      result = dispatch(tool_call)                # MCP tool or agent tool
      messages.append(AIMessage(tool_call))
      messages.append(ToolMessage(result))
  rounds += 1

plan = safe_json_parse(response) → ExtractionPlanData
```

## Implementation Units

---

- [ ] **Unit 1: `pdf-reader-mcp` — FastMCP Server Wrapping `opendataloader_pdf`**

**Goal:** Build a standalone MCP server that gives the LLM table-navigation tools for
PDF rate cards. Per-cell bbox is preserved through every tool. This is the LLM's eyes
for PDF documents.

**Requirements:** R-MCP-1, R-MCP-3, R13, R14, R-MULTI-4

**Dependencies:** Existing `backend/src/parser/pdf_parser.py` (Unit 2 of parent plan,
already built with bbox capture).

**Files:**
- Create: `pdf-reader-mcp/pyproject.toml`
- Create: `pdf-reader-mcp/src/server.py`
- Test: `pdf-reader-mcp/tests/test_server.py`

**Approach:**
- Use `fastmcp` library. `fastmcp.Server` instance with Streamable HTTP transport on
  `PDF_MCP_PORT` env var (default 5001).
- In-process document cache: `dict[str, dict]` keyed by `doc_id` (UUID). Populated by
  `parse_pdf`, read by all other tools. No external storage in v1.
- Tools to expose (all take `doc_id` as first arg after parse_pdf):
  - `parse_pdf(local_path: str) -> {doc_id, page_count, table_count, source_file}` —
    runs `parse_pdf(local_path, bbox_mode=True)` from the existing parser, stores
    result in cache, returns metadata only.
  - `list_tables(doc_id: str) -> list[{table_id, page, row_count, col_count,
    inferred_title, prev_table_id, next_table_id}]` — returns table inventory without
    cell data.
  - `get_table_headers(doc_id: str, table_id: str) -> list[{col_index, value, bbox}]`
    — returns header row with per-cell bbox.
  - `get_table_rows(doc_id: str, table_id: str, offset: int, limit: int) ->
    list[list[{value, bbox, page}]]` — paginated rows. Default limit 20.
  - `get_table_metadata(doc_id: str, table_id: str) -> {page, bbox, prev_table_id,
    next_table_id, page_header_text, confidence}` — for multi-page stitching context.
  - `search_tables(doc_id: str, query: str) -> list[{table_id, page,
    inferred_title, match_reason}]` — keyword search over inferred titles and page
    header text. Powers Scenario C cross-reference following.
- `inferred_title` is derived from: the text immediately above the table in the
  opendataloader_pdf output, or the page header if no caption exists.
- The server imports `parse_pdf` directly from `backend/src/parser/pdf_parser.py` via
  a relative or installed path. In Docker Compose, the backend src is mounted into
  the pdf-reader-mcp container.

**Patterns to follow:**
- `ref projects/agent file serch .md` — preview → parse → navigate pattern. Tools
  mirror `preview_file` (→ `get_table_headers`), `parse_file` (→ `get_table_rows`),
  `grep` (→ `search_tables`).
- `backend/src/parser/pdf_parser.py` — existing `parse_pdf(path, bbox_mode=True)`.

**Test scenarios:**
- Happy path: `parse_pdf(navigator_pdf_path)` returns `{doc_id, table_count > 0}` and
  populates cache.
- Happy path: `list_tables(doc_id)` returns a list where every entry has non-null
  `table_id`, `page`, `row_count`.
- Happy path: `get_table_headers(doc_id, table_id)` returns header cells each with
  `bbox` as a list of 4 floats.
- Happy path: `get_table_rows(doc_id, table_id, offset=0, limit=5)` returns exactly 5
  rows; each cell has `value` and `bbox`.
- Happy path: `search_tables(doc_id, "Exhibit B")` returns the table whose page header
  contains "Exhibit B".
- Edge case: `get_table_rows` with `offset` beyond last row returns empty list, no
  error.
- Edge case: `parse_pdf` called twice with same path returns different `doc_id` values
  (each call is a fresh parse session).
- Error path: `get_table_rows` with unknown `doc_id` returns `{"error": "doc_id not
  found"}`, not an unhandled exception.

**Verification:**
- MCP server starts and responds to `GET /health` on port 5001.
- `list_tools` response from the MCP endpoint lists all 6 tools.
- LLM can call `list_tables` then `get_table_rows` for the Navigator PDF and receive
  structured cell data with bbox fields.

---

- [ ] **Unit 2: `excel-mcp-server` Wiring and Read-Tool Subset**

**Goal:** Wire the published `excel-mcp-server` package into the agent infrastructure.
Expose only the three read tools needed for rate extraction. Add to Docker Compose.

**Requirements:** R-MCP-2, R-MCP-3

**Dependencies:** None (published package, no custom code).

**Files:**
- Modify: `docker-compose.yml` (add `excel-mcp-server` service)
- Modify: `backend/.env.example` (add `EXCEL_FILES_PATH`, `EXCEL_MCP_PORT`)
- Create: `backend/src/agent/tools/mcp_config.py` (tool allowlist constant)

**Approach:**
- Docker Compose service:
  ```yaml
  excel-mcp:
    image: python:3.12-slim
    command: uvx excel-mcp-server streamable-http
    environment:
      EXCEL_FILES_PATH: /excel_files
    volumes:
      - excel_tmp:/excel_files
    ports:
      - "8017:8017"
  ```
- The `ingest_node` downloads Excel files from S3 to `/excel_files` (the shared
  Docker volume). The `excel-mcp-server` reads them from there.
- `mcp_config.py` defines the `EXCEL_TOOL_ALLOWLIST` constant:
  `["get_workbook_metadata", "read_data_from_excel", "get_merged_cells"]`. This list is
  passed to `MultiServerMCPClient` as a tool filter so the agent cannot call create,
  format, or write tools.
- The pdf-reader-mcp service is also added to `docker-compose.yml` here.

**Test scenarios:**
- Happy path: `docker-compose up excel-mcp` starts without error; `GET
  http://localhost:8017/mcp` returns MCP capabilities.
- Happy path: placing a test `.xlsx` file in the shared volume and calling
  `get_workbook_metadata` returns sheet names.
- Edge case: calling a disallowed tool (`create_workbook`) raises a tool-not-found
  error from the MCP client, not a server-side error.

**Verification:**
- `docker-compose up` starts both MCP services and the FastAPI agent.
- `get_workbook_metadata` returns sheet names for the Navigator Excel rate card.
- Agent cannot call write tools (allowlist blocks them).

---

- [ ] **Unit 3: `AgentState` Multi-Document Schema and `DocumentRef` Model**

**Goal:** Replace `s3_key: Optional[str]` and `parsed_doc: Optional[dict]` in
`AgentState` with `documents: list[DocumentRef]`. This is the single state change
that enables all three multi-document scenarios.

**Requirements:** R-MULTI-1, R-MULTI-2, R-MULTI-3, R-MULTI-4

**Dependencies:** None (pure data model change).

**Files:**
- Modify: `backend/src/agent/state.py`
- Test: `backend/tests/test_agent_graph.py` (update state construction tests)

**Approach:**
- Define `DocumentRef` as a Pydantic model (or TypedDict) with fields:
  `doc_id: str`, `filename: str`, `type: Literal["pdf", "excel"]`,
  `s3_key: str`, `local_path: str`.
- `AgentState` changes:
  - Remove: `s3_key: Optional[str]`, `parsed_doc: Optional[dict]`
  - Add: `documents: list[DocumentRef] = []`
  - `s3_keys: list[str] = []` — the raw upload notification from the frontend. Ingest
    node reads this and populates `documents` after MCP parse calls.
- All other nodes that read `state.parsed_doc` must be updated to read
  `state.documents` instead. Only `ingest_node` and `plan_generation_node` are
  affected in this plan.

**Test scenarios:**
- Happy path: `AgentState` with two `DocumentRef` entries (one PDF, one Excel)
  serialises to JSON and back without field loss.
- Happy path: `AgentState` with empty `documents` list is valid (upload not yet
  completed).
- Edge case: `DocumentRef` with `type="pdf"` but `local_path` pointing to a
  non-existent file is a valid model (path validity is runtime concern, not schema).

**Verification:**
- Existing tests that construct `AgentState` pass after field rename.
- `state.documents` is the single source of truth for all uploaded files.

---

- [ ] **Unit 4: `ingest_node` Rewrite — Multi-File Download and MCP Parse**

**Goal:** Rewrite `ingest_node` to handle N uploaded files, download each from S3
to the appropriate local path, call the correct MCP server to parse/register each
document, and store the resulting `DocumentRef` list in state.

**Requirements:** R2, R-MCP-3, R-MULTI-1

**Dependencies:** Unit 1 (pdf-reader-mcp running), Unit 2 (excel-mcp running),
Unit 3 (DocumentRef in state).

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`
- Test: `backend/tests/test_agent_graph.py` (extend)

**Approach:**
- `ingest_node` reads `state.s3_keys` (list of S3 keys from the upload-complete
  notification).
- For each S3 key: download file bytes from S3, write to the appropriate local
  directory (`/tmp/pdf_uploads/` for PDF, `/excel_files/` shared volume for Excel).
- Open `MultiServerMCPClient` connection. For each file:
  - PDF: call `parse_pdf(local_path)` → returns `{doc_id, page_count, table_count}`.
  - Excel: call `get_workbook_metadata(filename)` → returns `{sheet_count,
    sheet_names}`. The `doc_id` for Excel is the filename (excel-mcp-server uses
    filename as identifier, not a UUID).
- Build a `DocumentRef` for each file and append to `documents` list.
- Emit `copilotkit_emit_state({"phase": "plan_ready"})`.
- Return `{"phase": "plan_ready", "documents": [doc_ref.model_dump() for ...]}`.
- `RetryPolicy(max_attempts=3)` on the node handles transient S3 and MCP failures.

**Patterns to follow:**
- Existing S3 download pattern in `ingest.py` (`boto3.client("s3").get_object`).
- `langchain-mcp-adapters` `MultiServerMCPClient` async context manager.

**Test scenarios:**
- Happy path: single PDF S3 key → `documents` list has one entry with `type="pdf"`,
  non-null `doc_id`, `local_path` pointing to the downloaded file.
- Happy path: one PDF + one Excel S3 key → `documents` list has two entries with
  correct types.
- Edge case: S3 key with `.xlsx` extension routes to Excel MCP; `.pdf` routes to
  pdf-reader-mcp.
- Error path: MCP `parse_pdf` returns `{"error": "..."}` → `ingest_node` sets
  `state.error` and `state.phase = "error"` without raising.
- Integration: after ingest, `plan_generation_node` can call `list_tables(doc_id)` and
  get a non-empty result.

**Verification:**
- `state.documents` is populated with correct `doc_id` values after ingest.
- `state.s3_keys` is unchanged (ingest reads it, does not modify it).
- MCP connection is closed after ingest (async context manager exit).

---

- [ ] **Unit 5: Agent Tools — `lookup_carrier_hint`, `ask_clarifying_questions`,
  `save_carrier_learning`**

**Goal:** Define the three LangChain `@tool` functions the LLM calls during plan
generation. These are the agent's domain-specific skills, separate from the
document-reading MCP tools.

**Requirements:** R-LLM-3, R9, R20, R21

**Dependencies:** `backend/src/config/engine.py` (CarrierConfig already built).

**Files:**
- Create: `backend/src/agent/tools/agent_tools.py`
- Test: `backend/tests/test_agent_tools.py`

**Approach:**
- `lookup_carrier_hint(carrier_name: str) -> dict`:
  Calls `CarrierConfig.load(carrier_name)`. Returns `{carrier_name, rate_type,
  column_roles, select_and_ultimate, duration_rule}` on success. Returns
  `{"found": False, "carrier_name": carrier_name}` (not raises) when carrier is
  unknown so the LLM can continue reasoning from raw content.
- `ask_clarifying_questions(questions: list[str]) -> str`:
  A signal tool. Returns the string `"__CLARIFY__"`. The plan generation dispatch
  loop detects this return value and calls `copilotkit_interrupt` with the questions
  list before continuing. The LLM calls this when it has genuine ambiguity it cannot
  resolve from document content alone.
- `save_carrier_learning(carrier_name: str, rate_type: str,
  column_roles: dict[int, str]) -> dict`:
  Calls `CarrierConfig.write_back(carrier_name, rate_type, column_roles)` using the
  advisory file lock from `backend/src/config/lock.py`. Returns `{"status": "saved"}`
  or `{"status": "error", "reason": "..."}`. Called after actuary confirms a plan for
  a previously unknown carrier so the same carrier is faster next time.
- All three are decorated with `@tool` from `langchain_core.tools`.

**Patterns to follow:**
- `backend/src/config/engine.py` — `CarrierConfig.load()`, `CarrierConfig.write_back()`.
- `backend/src/config/lock.py` — advisory file lock for write-back.

**Test scenarios:**
- Happy path: `lookup_carrier_hint("cfo")` returns dict with `column_roles` matching
  `backend/src/config/carriers/cfo.yaml`.
- Happy path: `lookup_carrier_hint("unknown_xyz")` returns `{"found": False}` without
  raising.
- Happy path: `ask_clarifying_questions(["What is column 3?"])` returns `"__CLARIFY__"`.
- Happy path: `save_carrier_learning("new_carrier", "age_duration", {0: "age", 1:
  "rate"})` creates a new YAML file in `carriers/` and returns `{"status": "saved"}`.
- Edge case: `save_carrier_learning` called twice with same carrier name — second call
  overwrites first without error.
- Integration: `lookup_carrier_hint("new_carrier")` immediately after
  `save_carrier_learning` returns the saved column_roles.

**Verification:**
- All three functions are decorated with `@tool` and importable from `agent_tools.py`.
- `ask_clarifying_questions` never calls `copilotkit_interrupt` directly — that is the
  dispatch loop's responsibility.

---

- [ ] **Unit 6: `ExtractionPlanData` Models, System Prompt, and LLM Call**

**Goal:** Define the typed output contract for the LLM (`ExtractionPlanData` with
join rules), write the domain system prompt, and replace `_build_extraction_plan` with
a `ChatBedrockConverse` call bound to MCP tools + agent tools.

**Requirements:** R-LLM-1, R-LLM-2, R-LLM-4, R6, R9, R-MULTI-2, R-MULTI-3

**Dependencies:** Unit 3 (documents in state), Unit 4 (doc_ids available), Unit 5
(agent tools), Unit 1 + 2 (MCP servers running).

**Files:**
- Modify: `backend/src/agent/nodes/plan.py`
- Test: `backend/tests/test_agent_graph.py` (extend with LLM mock tests)

**Approach:**

**Models** (defined at top of `plan.py` or in `plan_models.py`):
- `TablePlanEntry`: `table_id, doc_id, rate_type, carrier_config_name,
  column_assignments: dict[int, str], confidence: float, needs_clarification: bool`
- `JoinRule`: `source_doc_id, source_table_id, factor_doc_id, factor_table_id,
  join_key: str, operation: Literal["multiply", "lookup"]`
- `UnknownEntry`: `doc_id, table_id, question: str`
- `SummaryCardData`: `filenames: list[str], table_count: int, rate_types: list[str],
  confidence_score: float`
- `ExtractionPlanData`: `tables: list[TablePlanEntry], join_rules: list[JoinRule],
  unknowns: list[UnknownEntry], summary_card: SummaryCardData,
  pending_correction: str | None`

**System prompt** (`SYSTEM_PROMPT` constant, ~30 lines):
```
# Insurance Rate Extraction Specialist

You are an expert at reading insurance rate cards and identifying the
exact column-to-field mapping needed for LifePRO import.

## Rate Table Patterns
Age-Duration: first col = age (int 0-99), remaining cols = combinations of
  gender (M/F), UW class (NT/PT/RT/SM or Preferred/Standard/Smoker),
  and band (face amount range). Duration appears as section header or
  implied by first-duration-zero pattern.
Attained/Issue Age: no duration axis. Gender and UW class as col groups.
Declared Interest: no age/duration. Rows = rate rules or date ranges.
  Cols = investment codes and multipliers.

## Column Role Identification
Values 0.0001-0.05 → mortality rates
Values 0.5-3.0 → factors or multipliers
Integer 0-99 in first col → age
M/F/Male/Female → gender  NT/PT/RT/SM/Preferred/Standard/Smoker → UW class
Band 1/Face Amount/$50k-$100k → band

## Multi-Document Rules
When multiple documents are present, check if they are:
- Independent: each has its own complete rate table → plan them separately
- Supplementary: one has base rates, another has factors → create a join_rule

## Output Discipline
Never invent rate values. If a column role is ambiguous, mark
needs_clarification: true and include the question in unknowns.
A plan with honest unknowns is better than a confident wrong plan.
Batch all questions — never ask sequentially.
```

**LLM call in `plan_generation_node`**:
- Build `document_context` string: for each `DocumentRef` in `state.documents`,
  include `{filename, type, doc_id}`. The LLM uses these doc_ids to call MCP tools.
- Open `MultiServerMCPClient` connection.
- `mcp_tools = client.get_tools(allowed=["list_tables", "get_table_headers",
  "get_table_rows", "get_table_metadata", "search_tables",
  "get_workbook_metadata", "read_data_from_excel", "get_merged_cells"])`
- `all_tools = mcp_tools + [lookup_carrier_hint, ask_clarifying_questions,
  save_carrier_learning]`
- `llm = ChatBedrockConverse(model_id=BEDROCK_MODEL_ID).bind_tools(all_tools)
       .with_structured_output(ExtractionPlanData, include_raw=True)`
- Run tool dispatch loop (max 10 rounds). Detect `"__CLARIFY__"` signal from
  `ask_clarifying_questions`, call `copilotkit_interrupt`, incorporate answer,
  continue loop.
- Apply `safe_json_parse` on raw output if structured parse fails.
- Return `{"phase": "plan_ready", "extraction_plan": plan.model_dump()}`.

**Execution note:** Test with `FakeListChatModel` mock returning valid
`ExtractionPlanData` JSON before running against real Bedrock. Mark real Bedrock
tests as `@pytest.mark.integration`.

**Patterns to follow:**
- LAI-866: `ChatBedrockConverse.with_structured_output(Model, include_raw=True)`.
- Existing `plan_confirmation_hitl_node` — unchanged; reads `state.extraction_plan`
  as dict; shape is preserved by `ExtractionPlanData.model_dump()`.

**Test scenarios:**
- Happy path: mock LLM returns valid `ExtractionPlanData` JSON for a single PDF doc;
  node returns `{"phase": "plan_ready", "extraction_plan": {...}}`.
- Happy path: mock LLM makes one `list_tables` MCP call then returns plan; dispatch
  loop runs exactly 2 rounds (one tool call + one final response).
- Happy path: two documents (PDF + Excel); mock LLM returns `ExtractionPlanData` with
  one `join_rule` entry; plan includes both `doc_id` references.
- Edge case: mock LLM returns JSON with trailing comma; `safe_json_parse` corrects it;
  `ExtractionPlanData` recovered without raising.
- Edge case: dispatch loop hits 10 rounds; node returns partial plan with all
  unresolved tables as `needs_clarification: True`; no exception raised.
- Edge case: `ask_clarifying_questions` signal detected in loop; `copilotkit_interrupt`
  called with question list; mock `respond("band column is face amount band")` resumes
  loop; final plan has no unknowns.
- Error path: `BEDROCK_MODEL_ID` env var unset; node raises
  `RuntimeError("BEDROCK_MODEL_ID environment variable is required")`.
- Error path: `ChatBedrockConverse` raises `botocore.ClientError` (throttling);
  node sets `state.error` and returns `{"phase": "error", ...}`.

**Verification:**
- `plan_generation_node` no longer calls `_build_extraction_plan`.
- `state.extraction_plan` contains `tables`, `join_rules`, `unknowns`, `summary_card`.
- HITL gate (`plan_confirmation_hitl_node`) works unchanged.
- With real Bedrock call on Navigator PDF: `ExtractionPlanData` returned with
  non-empty `tables` and recognisable column assignments.

---

- [ ] **Unit 7: `extraction_node` Join Rule Execution**

**Goal:** Update `extraction_node` to read documents via MCP (instead of from
`state.parsed_doc`) and to execute `join_rules` from the extraction plan when present.

**Requirements:** R-MULTI-2, R-MULTI-3, R10, R11

**Dependencies:** Unit 1 (pdf-reader-mcp), Unit 2 (excel-mcp-server), Unit 6
(join_rules in extraction_plan).

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Test: `backend/tests/test_agent_graph.py` (extend)

**Approach:**
- `extraction_node` opens `MultiServerMCPClient` connection (same servers as
  plan_generation_node; no state needed between the two node invocations since
  pdf-reader-mcp cache is keyed by `doc_id` which is in `state.documents`).
- For each `TablePlanEntry` in `state.extraction_plan.tables`:
  - Call `get_table_rows(doc_id, table_id, offset, limit)` paginated until all rows
    are retrieved.
  - Apply carrier YAML column assignments from the plan (deterministic, no LLM
    needed here).
  - Build `RateAtom` instances and `ProvenanceRecord` entries from bbox data.
- After all tables are extracted, execute `join_rules`:
  - `multiply`: for each `RateAtom` in source table, look up the matching factor row
    from the factor table using `join_key`; multiply `atom.rate × factor`.
  - `lookup`: replace a field value in source atom with the looked-up value from
    the factor table.
- Build `CIRDocument` and `ProvenanceSidecar`. Store in state.
- Unknown column mid-extraction (R20): call `copilotkit_interrupt` with the question,
  get answer, call `save_carrier_learning`, restart extraction from beginning.

**Test scenarios:**
- Happy path: extraction with single PDF doc, no join rules → CIRDocument with all
  RateAtoms and matching ProvenanceRecords.
- Happy path: extraction with join rule (multiply) → RateAtom.rate is product of base
  × factor; provenance records for both source cells are stored.
- Edge case: join_key not found in factor table for a given atom → atom flagged with
  `ValidationFlag(reason="join key not found in factor table", severity="warning")`.
- Integration: full extraction on Navigator PDF via MCP tools; every RateAtom has
  non-null `provenance_id` with matching ProvenanceRecord in sidecar.

**Verification:**
- `state.cir_document` populated after extraction.
- `state.sidecar` has one record per RateAtom.
- join_rules from plan are applied; joined rates differ from base rates.

---

- [ ] **Unit 8: `pyproject.toml` and `docker-compose.yml` Updates**

**Goal:** Add all new dependencies and wire all three services (FastAPI agent,
pdf-reader-mcp, excel-mcp-server) into Docker Compose.

**Requirements:** R-MCP-3

**Dependencies:** Unit 1 (pdf-reader-mcp exists), Unit 2 (excel-mcp wired).

**Files:**
- Modify: `backend/pyproject.toml`
- Modify: `docker-compose.yml`
- Modify: `backend/.env.example`

**Approach:**
- `pyproject.toml` additions:
  `langchain-mcp-adapters>=0.1.0`, `fastmcp>=2.0.0`.
- `docker-compose.yml` services:
  - `agent`: FastAPI on port 8123. Mounts `./backend/src` so pdf-reader-mcp can
    import `src.parser.pdf_parser`.
  - `pdf-reader-mcp`: runs `server.py` on port 5001. Mounts `./backend/src` for
    parser import. Shares `pdf_tmp` volume with `agent` service.
  - `excel-mcp`: `uvx excel-mcp-server streamable-http` on port 8017. Shares
    `excel_tmp` volume with `agent` service.
- `.env.example` additions:
  `PDF_MCP_URL=http://pdf-reader-mcp:5001/mcp`,
  `EXCEL_MCP_URL=http://excel-mcp:8017/mcp`,
  `EXCEL_FILES_PATH=/excel_files`,
  `BEDROCK_MODEL_ID=us.anthropic.claude-sonnet-4-6`.

**Test expectation: none** — infrastructure config; verified by `docker-compose up`
completing without errors and all three health checks passing.

**Verification:**
- `docker-compose up` starts all three services.
- `GET http://localhost:5001/health` → 200 (pdf-reader-mcp).
- `GET http://localhost:8017/mcp` → MCP capabilities (excel-mcp-server).
- `GET http://localhost:8123/health` → 200 (FastAPI agent).

---

## System-Wide Impact

- **Interaction graph:** `ingest_node` now calls MCP servers (external I/O). If MCP
  servers are down, ingest fails. Health checks on both MCP services on agent startup
  are strongly recommended.
- **Error propagation:** MCP connection failures inside nodes set `state.error` and
  `state.phase = "error"`. `RetryPolicy(max_attempts=3)` on `ingest_node` handles
  transient MCP failures. Plan generation LLM errors are caught and surface as
  `state.phase = "error"` with a plain-text message.
- **State lifecycle risks:** `pdf-reader-mcp` in-process cache is lost on server
  restart. If the MCP server restarts mid-session, `extraction_node` will fail to find
  `doc_id`. Mitigation: restart pdf-reader-mcp causes FastAPI agent to return an error
  with "Please re-upload your document." In v2, persistent cache (Redis or S3 re-parse)
  addresses this.
- **`parsed_doc` removal:** all code reading `state.parsed_doc` must be updated to
  read `state.documents`. Grep for `parsed_doc` after state.py is changed.
- **API surface parity:** `POST /upload-complete` currently accepts `{s3_key: str}`.
  It must change to `{s3_keys: list[str]}` to support multi-file sessions. Frontend
  FileUpload component must be updated accordingly (separate frontend plan).
- **Unchanged invariants:** CIR schema, ProvenanceSidecar, validation rules,
  export node, HITL gates — all unchanged. MCP is a document-reading layer only.

## Risks & Dependencies

| Risk | Mitigation |
|---|---|
| `pdf-reader-mcp` in-process cache lost on server restart mid-session | Surface error "Document session lost; please re-upload." In v2: persist cache to S3 or Redis. |
| `opendataloader_pdf` Java sidecar must be running for pdf-reader-mcp to parse | Health-check the Java service on pdf-reader-mcp startup. Fail fast with a clear error. |
| Excel MCP `EXCEL_FILES_PATH` mounting: files must be present before MCP call | `ingest_node` downloads to the shared volume before calling `get_workbook_metadata`. Volume is shared between agent and excel-mcp containers. |
| `langchain-mcp-adapters` version stability | Pin to a specific version in `pyproject.toml`. Test on version upgrade before deploying. |
| LLM tool dispatch loop latency: 10 rounds × 2s/call = up to 20s plan generation | Emit `copilotkit_emit_state({"phase": "planning"})` before the loop so the actuary sees progress. Most documents resolve in 2–3 rounds. |
| Scenario A join logic: LLM may mis-identify a join relationship | Join rules are shown in the ExtractionPlanCard during HITL confirmation. Actuary explicitly confirms join before extraction. |
| Multi-file upload: current `POST /upload-complete` accepts single `s3_key` | Change to `s3_keys: list[str]` in this plan (backend only). Frontend multi-file UI is a separate plan. |

## Documentation / Operational Notes

- MCP servers are infrastructure. Add to startup runbook: start pdf-reader-mcp and
  excel-mcp-server before starting the FastAPI agent.
- `EXCEL_FILES_PATH` must be writable by the `ingest_node` process (agent container)
  and readable by the excel-mcp container. Use a shared Docker volume.
- System prompt (`SYSTEM_PROMPT` in `plan.py`) is the first place to edit when the LLM
  produces wrong column assignments for a new carrier. Add a specific example for the
  failing carrier format and redeploy (no code change needed).
- New carrier learning: after actuary confirms a plan for a carrier not in `carriers/`,
  `save_carrier_learning` creates a new YAML. Check this file into source control so
  the learning persists across container rebuilds.

## Sources & References

- **Parent plan:** [docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md](docs/plans/2026-04-21-001-feat-generative-ui-chat-interface-plan.md)
- **Superseded plan:** [docs/plans/2026-04-21-002-feat-agent-llm-and-skills-layer-plan.md](docs/plans/2026-04-21-002-feat-agent-llm-and-skills-layer-plan.md)
- **Excel MCP reference:** [ref projects/excel-mcp-server.md](ref%20projects/excel-mcp-server.md)
- **Agentic file search (pattern reference):** [ref projects/agent file serch .md](ref%20projects/agent%20file%20serch%20.md)
- **PDF parser:** `backend/src/parser/pdf_parser.py`
- **Carrier config engine:** `backend/src/config/engine.py`
- **Agent state:** `backend/src/agent/state.py`
- **Ingest node:** `backend/src/agent/nodes/ingest.py`
- **Plan node:** `backend/src/agent/nodes/plan.py`
- **LAI-866 pattern:** memory — `ChatBedrockConverse.with_structured_output(Model, include_raw=True)`
