# Requirements: Fix Excel Join Rule Tool Routing + Export Guard

**Date:** 2026-05-15
**Scope:** Standard — two bugs, one cross-cutting (extraction + prompt), one defensive guard
**Triggered by:** Real-data E2E test with `2024 Annuitization Mortality with Improvement.xlsx`

---

## Problem

Running the pipeline against a real Excel file exposed two bugs that block a successful export:

### Bug 1 — `extraction_node`: Join rule hardcoded to PDF-only tool

When the LLM plan includes a `join_rule`, `_apply_join_rule` in
`backend/src/agent/nodes/extract.py` (line ~288) always calls `get_table_rows`
(a PDF MCP tool). For Excel factor tables the correct tool is
`read_data_from_excel`. The two tools also return data in different formats:

| Tool | Return format |
|------|--------------|
| `get_table_rows` | `{"rows": [{"cells": [{"value": ...}]}]}` |
| `read_data_from_excel` | `list of dicts` or `{"data": [...]}` |

So the fix requires both routing the right tool call AND parsing the result
in the correct format.

### Bug 2 — `export_node` and `extraction_node`: crash on empty `cir_document`

When extraction fails, `cir_document` is written as `{}` or `None`.
Two code paths call `CIRDocument.model_validate(cir_document)` on this empty
value and raise Pydantic `ValidationError` instead of a clean error state:

- `extraction_node` → `_validate_cir(cir_document)` at `extract.py` line ~43
  (caught by outer try/except, so `phase=error` is returned — but confusing logs)
- `export_node` → `_build_csv(cir_document)` at `export.py` line ~99
  (NOT caught before Pydantic raises — visible as a crash in the stream)

---

## Goals

1. Join rules work correctly for both PDF and Excel factor tables
2. `extraction_node` and `export_node` degrade gracefully when `cir_document`
   is absent or invalid — always returns `phase=error` with a user-readable
   message, never a Pydantic `ValidationError`
3. No regression on existing PDF-based test cases
4. Sessions whose plan was generated before this fix (old join_rule format
   without `factor_doc_type`) still route correctly at extraction time

---

## Non-Goals

- Changing single-document extraction flows (no join rule)
- Redesigning the join rule schema beyond adding `factor_doc_type`
- Fixing the `sheet_names` gap in the Docker MCP path (out of scope — see note)

---

## Required Changes

### Fix 1a: Add `factor_doc_type` to join_rule prompt schema

**File:** `backend/src/agent/prompts/plan.py`

Add `"factor_doc_type"` to the `join_rules` JSON example. Do NOT add
`factor_s3_key` — the extraction code will look up `s3_key` from the
`documents` list using `factor_doc_id`, avoiding the risk of the LLM
fabricating an S3 key path.

```json
"join_rules": [
  {
    "source_doc_id": "doc_abc123",
    "source_table_id": 0,
    "factor_doc_id": "doc_def456",
    "factor_table_id": 1,
    "factor_doc_type": "excel",
    "join_key": "Age",
    "operation": "multiply"
  }
]
```

Add type rule: `- factor_doc_type: MUST match the document type of the factor
document ("pdf" or "excel")`

---

### Fix 1b: Rewrite `_apply_join_rule` with document-type routing

**File:** `backend/src/agent/nodes/extract.py`

**New signature** (add `documents` parameter):
```python
async def _apply_join_rule(
    rule: dict,
    atoms: list,
    tools_by_name: dict,
    session_id: str = "",
    documents: list | None = None,
) -> list:
```

**Updated call site** (in `_run_extraction`, line ~134-139):
```python
for rule in extraction_plan.get("join_rules", []):
    atoms = await _apply_join_rule(
        rule, atoms, tools_by_name, rule_session_id,
        documents=documents  # pass full documents list for doc_type lookup
    )
```

**Routing logic inside `_apply_join_rule`:**

1. Read `factor_doc_type = rule.get("factor_doc_type")`.
2. If absent, look up `factor_doc_id` in `documents` (keyed by `doc_id`) to
   get `doc_type`. This handles plans generated before this fix.
3. If still unknown, default to `"pdf"` (preserves current behaviour for
   PDF-only deployments).
4. If `"pdf"`: use existing `get_table_rows` path + existing rows/cells
   parsing (no change).
5. If `"excel"`:
   - Get `read_excel_tool = tools_by_name.get("read_data_from_excel")`;
     if absent, log warning and return atoms unchanged.
   - Resolve `factor_s3_key` from the documents list: find the doc whose
     `doc_id == factor_doc_id`, read its `s3_key`.
   - Resolve `factor_sheet_name`: use `doc_ref.get("sheet_names", [])` at
     index `factor_table_id`; if `sheet_names` is empty, use `rule.get
     ("factor_sheet_name", "")` as fallback.
   - Invoke: `read_excel_tool.ainvoke({"s3_key": factor_s3_key,
     "sheet_name": factor_sheet_name})`
   - Parse result as list or `{"data": [...]}` (same as
     `_extract_excel_table` lines 247-258).
   - Apply existing multiply/lookup logic using parsed rows.

**Note on Docker dev mode:** In Docker, `_parse_excel_docker` does not
populate `sheet_names`. If `sheet_names` is empty and `factor_sheet_name` is
not in the rule, the Excel join step logs a warning and returns atoms
unchanged (no crash). Full fix for Docker sheet_names is out of scope.

---

### Fix 2: Guard both crash paths against empty `cir_document`

**File:** `backend/src/agent/nodes/extract.py` — `extraction_node`

After `_run_extraction` returns, before calling `_validate_cir`:
```python
if not cir_document or not isinstance(cir_document, dict):
    return {"phase": "error", "error": "Extraction produced no data. Check MCP tool logs."}
```

**File:** `backend/src/agent/nodes/export.py` — `export_node`

Between `cir_document = state.get("cir_document") or {}` (line 98) and
`_build_csv(cir_document)` (line 99):
```python
if not cir_document or not cir_document.get("atoms"):
    return {
        "phase": "error",
        "error": "Export cannot proceed: no extracted data available. Please re-run extraction.",
    }
```

---

## Acceptance Criteria

1. `pytest tests/test_e2e_real.py -v -s` with the Excel file reaches
   `phase=exported` and writes a non-empty `backend/test_output/rate_file_real.csv`
2. `MOCK_LLM=true pytest tests/test_e2e_live.py -v -s` still passes (no PDF regression)
3. When `_run_extraction` is mocked to return `({}, {})`, `extraction_node`
   returns `phase=error` — no `ValidationError` in logs
4. When extraction writes `cir_document={}` into state and `export_node` runs,
   it returns `phase=error` — no `ValidationError` in logs
5. A session resumed with an old plan (no `factor_doc_type` in join_rule) still
   routes correctly — uses `docs_by_id` lookup, not a hardcoded `"pdf"` default
