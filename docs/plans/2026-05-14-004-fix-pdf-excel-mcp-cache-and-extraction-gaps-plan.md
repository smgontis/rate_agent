---
title: "fix: PDF and Excel MCP cache gaps break plan generation and extraction"
type: fix
status: active
date: 2026-05-14
---

# fix: PDF and Excel MCP cache gaps break plan generation and extraction

## Overview

Five bugs were found by tracing the complete upload → ingest → plan → extract flow
end-to-end against the live Lambda MCP. All bugs share a single root theme:
**the inline PDF parser and the Excel ingest path produce doc references that the
Lambda MCP cannot resolve**, causing every LLM tool call during plan generation
and every MCP call during extraction to silently fail or return errors. The
frontend shows "Generating plan…" indefinitely — the LLM has no data to work with.

---

## Problem Frame

Setup: `LAMBDA_MCP_URL` set, `USE_INLINE_PDF=true`, no Docker.

- **PDF ingest:** `_parse_pdf_inline_from_s3()` downloads the PDF from S3, runs
  `opendataloader_pdf` locally, and saves parsed JSON to `/tmp/{stem}_parsed.json`.
  `doc_id` is set to `"inline:{filename}"`. The parsed JSON is never uploaded to S3.
  Lambda tools (`list_tables`, `get_table_rows`) look for
  `{session_id}/mcp-cache/inline:{filename}.json` in S3 — not found.

- **Excel ingest:** `_parse_excel_lambda()` calls `get_workbook_metadata(s3_key)`
  successfully and gets back sheet names, but discards them — only `sheet_count`
  is stored in `DocumentRef`. During plan generation the LLM is told to call
  `list_tables(doc_id="excel:...")` — Lambda looks for an S3 cache entry that
  does not exist. During extraction, `read_data_from_excel` is called without
  `sheet_name`, which is a required argument — every call errors.

- **System prompt:** Step 1 treats PDF and Excel identically, instructing the LLM
  to use `list_tables` / `get_table_rows` for all doc types. Excel has no cache;
  the correct tools are `get_workbook_metadata` and `read_data_from_excel` with
  the original `s3_key`.

- **Missing import:** `ingest.py` calls `copilotkit_emit_message` on line 62 but
  only imports `copilotkit_emit_state` on line 20. The `NameError` is swallowed
  by a surrounding `try/except`, so parse confirmation never reaches the frontend.

---

## Requirements Trace

- R1. PDF plan generation: LLM can call `list_tables` / `get_table_rows` and get real data
- R2. PDF extraction: `get_table_rows` returns rows from the cache
- R3. Excel plan generation: LLM uses `get_workbook_metadata` + `read_data_from_excel` with the original `s3_key`
- R4. Excel extraction: `read_data_from_excel` called with correct `s3_key` + `sheet_name`
- R5. Ingest parse confirmation message reaches the frontend chat panel

---

## Scope Boundaries

- No changes to Lambda MCP server code
- No changes to frontend
- No changes to LangGraph graph topology
- No schema changes to `AgentState` beyond adding `sheet_names` to `DocumentRef`

---

## Key Technical Decisions

- **Upload parsed PDF JSON to S3 after inline parse** rather than changing the Lambda
  to read from local paths. Lambda already knows how to serve from
  `{session_id}/mcp-cache/{doc_id}.json` — we upload to exactly that key.
  This is the minimal change: one S3 put in `ingest.py`.

- **Store sheet names in `DocumentRef`** so extraction has them without another
  MCP round-trip. `get_workbook_metadata` already returns them during ingest —
  we just need to keep them.

- **Fix the system prompt to branch on doc type** (`type=pdf` vs `type=excel`).
  The `documents_context` already includes `type=` for each file — the LLM can
  see it. We add explicit per-type instructions so the LLM calls the right tools.

- **`doc_id` for PDF stays `"inline:{filename}"`** — it matches the S3 cache key
  we upload. No state schema changes needed for PDF.

---

## Open Questions

### Resolved During Planning

- *Does Lambda's `parse_pdf` need to run before `list_tables`?*
  No — Lambda's `parse_pdf` uses Java (not available). We upload the locally-parsed
  JSON directly to the cache path. `list_tables` reads from cache, so it works
  without `parse_pdf` having run on Lambda.

- *Where does Lambda store its cache?*
  Confirmed by live test: `{session_id}/mcp-cache/{doc_id}.json` in S3 bucket
  `gen-ai-dev-team`. We upload to that exact key.

- *Does `read_data_from_excel` require `sheet_name`?*
  Yes — confirmed from Lambda tool schema: `sheet_name` is a required field.

### Deferred to Implementation

- Whether the parsed JSON format written by `opendataloader_pdf` exactly matches
  what Lambda's `list_tables` / `get_table_rows` expect from cache. If not, a
  small format adapter may be needed — defer to runtime testing.

---

## Implementation Units

- [ ] **Unit 1: Upload inline-parsed PDF JSON to S3 cache after parse**

**Goal:** After `_parse_pdf_inline_from_s3()` saves JSON to `/tmp`, upload it to
`{session_id}/mcp-cache/inline:{filename}.json` in S3 so Lambda tools can find it.

**Requirements:** R1, R2

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`

**Approach:**
- In `_parse_pdf_inline_from_s3()`, after `_parse_pdf_inline(local_path, filename)`
  returns the `doc_id`, read the saved `/tmp/{stem}_parsed.json` file.
- Upload its contents to S3 key: `{session_id}/mcp-cache/{doc_id}.json`
  using `boto3.client("s3").put_object(Bucket=config.bucket_name, Key=..., Body=...)`
- Use `ContentType="application/json"`
- If the upload fails, log a warning but do not raise — ingest should still
  complete; plan generation will surface the MCP error gracefully

**Patterns to follow:**
- `backend/src/agent/tools/s3.py` — existing boto3 client usage pattern

**Test scenarios:**
- Happy path: after `_parse_pdf_inline_from_s3()` runs, S3 contains
  `{session_id}/mcp-cache/inline:{filename}.json` with valid JSON content
- Edge case: if `/tmp` JSON file is missing (parse failed), log warning, do not crash
- Error path: if S3 put_object fails (permissions, network), log warning, continue

**Verification:**
- Run the inline parser on the test PDF, check S3 for the cache key
- Call Lambda `list_tables(doc_id="inline:Navigator 1 2 3 Rate Card 5.3.25.pdf", session_id=...)` — should return tables, not "S3 key not found"

---

- [ ] **Unit 2: Store sheet names in DocumentRef and pass to extraction**

**Goal:** `_parse_excel_lambda()` already receives sheet names from
`get_workbook_metadata` — store them in `DocumentRef` so extraction can pass
the correct `sheet_name` to `read_data_from_excel`.

**Requirements:** R3, R4

**Dependencies:** None (can run in parallel with Unit 1)

**Files:**
- Modify: `backend/src/agent/state.py` — add `sheet_names: list[str] = []` to `DocumentRef`
- Modify: `backend/src/agent/nodes/ingest.py` — populate `sheet_names` in `_parse_excel_lambda()`
- Modify: `backend/src/agent/nodes/extract.py` — read `sheet_names` from `doc_ref` and pass first sheet to `read_data_from_excel`

**Approach:**
- `DocumentRef`: add `sheet_names: list[str] = []` field
- `_parse_excel_lambda()`: `metadata.get("sheets", [])` returns a list — extract
  sheet names (each sheet entry has a `"name"` key based on Lambda tool schema)
  and store as `sheet_names`
- `_extract_excel_table()`: read `sheet_names = doc_ref.get("sheet_names", [])`,
  use `sheet_names[0]` as `sheet_name` if available, else fall back to empty
  string with a warning. The extraction plan's `table_id` (0-indexed int) can be
  used to select `sheet_names[table_id]` when multiple sheets are present.

**Test scenarios:**
- Happy path: Excel doc with 2 sheets — `sheet_names` has 2 entries, extraction
  calls `read_data_from_excel(s3_key=..., sheet_name="Sheet1")`
- Edge case: `sheet_names` empty (metadata call returned no sheets) — log warning,
  skip table
- Edge case: `table_id` >= len(sheet_names) — fall back to first sheet with warning

**Verification:**
- After ingest of an Excel file, `state.documents[0]["sheet_names"]` is populated
- Call Lambda `read_data_from_excel(s3_key=..., sheet_name=<first sheet>)` directly
  and confirm rows are returned

---

- [ ] **Unit 3: Fix system prompt to use correct tools per document type**

**Goal:** The plan generation system prompt currently tells the LLM to use
`list_tables` / `get_table_rows` for all documents. Excel has no cache — the LLM
must use `get_workbook_metadata(s3_key)` and `read_data_from_excel(s3_key, sheet_name)`.

**Requirements:** R3

**Dependencies:** Unit 2 (sheet_names now available in documents context)

**Files:**
- Modify: `backend/src/agent/prompts/plan.py`

**Approach:**
- In Step 1 of the EXECUTION SEQUENCE, split the document-reading instruction
  into two explicit branches based on the `type=` field visible in the
  `Documents Available` section:
  - `type=pdf`: call `parse_pdf(s3_key, session_id)` first (loads cache from
    S3 — after Unit 1, this cache exists), then `list_tables`, `get_table_headers`,
    `get_table_rows` using `doc_id` and `session_id`
  - `type=excel`: call `get_workbook_metadata(s3_key)` to confirm sheets, then
    `read_data_from_excel(s3_key, sheet_name)` for each sheet — use the `s3_key`
    from the Documents Available section directly; do NOT use `doc_id` for Excel
- Keep the existing guardrail: "If any MCP tool returns an error: log in unknowns
  and continue"
- Remove the ambiguous "For each document: call list_tables..." instruction that
  applies to all types

**Test scenarios:**
- Integration: with a PDF session, LLM calls `parse_pdf` then `list_tables` —
  both succeed and return data
- Integration: with an Excel session, LLM calls `get_workbook_metadata` then
  `read_data_from_excel` — both succeed and return rows
- Edge case: LLM receives an error from `parse_pdf` (Lambda cache upload failed) —
  logs in unknowns, continues to produce a partial plan

**Verification:**
- Run an end-to-end session with a PDF — backend logs show LLM calling `list_tables`
  successfully
- Run an end-to-end session with an Excel — backend logs show LLM calling
  `read_data_from_excel` successfully

---

- [ ] **Unit 4: Fix missing `copilotkit_emit_message` import in ingest.py**

**Goal:** `ingest.py` line 20 imports only `copilotkit_emit_state`. Line 62 calls
`copilotkit_emit_message` which raises `NameError` silently swallowed — parse
confirmation never reaches the frontend.

**Requirements:** R5

**Dependencies:** None (one-line fix)

**Files:**
- Modify: `backend/src/agent/nodes/ingest.py`

**Approach:**
- Add `copilotkit_emit_message` to the existing import on line 20:
  `from copilotkit.langgraph import copilotkit_emit_message, copilotkit_emit_state`

**Test scenarios:**
- After ingest of any file, a chat message appears in the UI:
  "Parsed {filename} — N pages, N tables found."

**Verification:**
- Upload a file, observe that the parse confirmation message appears in the
  CopilotKit chat panel before "Generating plan…" appears

---

## System-Wide Impact

- **No Lambda changes:** All fixes are in backend Python code only
- **`DocumentRef` schema change:** `sheet_names` field added with default `[]` —
  backward compatible; existing checkpoints without the field will deserialize
  with an empty list
- **S3 side effect:** Ingest now writes one additional S3 object per PDF session.
  This is intentional and matches the existing Lambda cache contract.
- **Unchanged:** Graph topology, frontend, CopilotKit hooks, export path

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| Lambda cache JSON format may not match what `list_tables` expects | Test Unit 1 in isolation by calling `list_tables` after upload before implementing further units |
| Excel workbook metadata `sheets` key structure may differ from assumption | Print raw metadata in a test call to Lambda before writing Unit 2 code |
| Sheet name selection by `table_id` index may be wrong for multi-sheet files | Use `table_id` as index only when it is within bounds; otherwise use sheet 0 |

## Implementation Order

1. Unit 4 first — one-line fix, zero risk, unblocks frontend feedback immediately
2. Unit 1 — PDF cache upload (test against Lambda before proceeding)
3. Unit 2 — Excel sheet_names (test `read_data_from_excel` with sheet name)
4. Unit 3 — prompt fix last (depends on Units 1 and 2 being verified)
