---
title: "fix: Excel join rule tool routing + empty cir_document export guard"
type: fix
status: done
date: 2026-05-15
origin: docs/brainstorms/2026-05-15-excel-join-rule-fix-requirements.md
---

# fix: Excel join rule tool routing + empty cir_document export guard

## Overview

Two bugs block a successful export when the pipeline processes an Excel rate
file that includes join rules (factor multiplication across sheets). This plan
fixes both:

1. `_apply_join_rule` is hardcoded to call `get_table_rows` (PDF-only MCP
   tool) — routing to `read_data_from_excel` for Excel factor tables, with
   correct result-format parsing.
2. `export_node` crashes with a Pydantic `ValidationError` when
   `cir_document` is absent from state — replace with a clean error state.

---

## Problem Frame

The real-data E2E test (`2024 Annuitization Mortality with Improvement.xlsx`)
ran the full pipeline and failed at `extraction_node` with:

```
ToolException: Error calling tool 'get_table_rows': 'tables'
```

Followed by a cascade failure at `export_node`:

```
ValidationError: CIRDocument missing source_file, extraction_timestamp
```

Root causes: (see origin doc)
- `_apply_join_rule` always calls the PDF tool regardless of factor document
  type.
- `export_node` passes an empty dict directly to `CIRDocument.model_validate`
  with no guard, causing a Pydantic crash instead of a clean error state.

---

## Requirements Trace

- R1. Join rules work correctly for both PDF and Excel factor tables
- R2. `export_node` degrades gracefully when `cir_document` is absent or
  structurally invalid
- R3. No regression on existing PDF extraction paths
- R4. Sessions with old join_rule plans (missing `factor_doc_type`) still
  route correctly via `docs_by_id` fallback
- R5. Skipped join rules (missing factor doc or missing sheet name) surface
  as WARNING-level validation flags, not silent passes

---

## Scope Boundaries

- Only changes join rule routing and empty-state guards
- Does not change single-document extraction flows
- Does not fix `sheet_names` missing from Docker MCP path (`_parse_excel_docker`)
- Does not implement `operation="lookup"` (existing gap, out of scope)
- Prompt change is minimal: add `factor_doc_type` to `join_rules` example only

---

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/nodes/extract.py` — `_apply_join_rule` (lines 288-341),
  `_run_extraction` join rule loop (lines 133-138), `_extract_excel_table`
  result-parse pattern (lines 247-258), `extraction_node` (lines 29-63)
- `backend/src/agent/nodes/export.py` — `export_node` (lines 91-126),
  `_build_csv` (lines 134-158)
- `backend/src/agent/prompts/plan.py` — `join_rules` JSON schema (lines 45-54)
- `backend/src/cir/schema.py` — `CIRDocument` required fields
  (`source_file`, `extraction_timestamp`)
- `backend/tests/test_agent_graph.py` — extraction unit test patterns
  (lines 388-474), `_make_cir_document()` helper (lines 47-69)

### Institutional Learnings

- Always call `unwrap_mcp_result` on raw `ainvoke` returns before parsing —
  `langchain-mcp-adapters` wraps results in `[{"type":"text","text":"..."}]`
- `_extract_excel_table` lines 247-258 is the canonical Excel parse pattern;
  copy verbatim rather than inventing a new approach
- `read_data_from_excel` requires `sheet_name` as a required argument —
  calls without it error silently on the Lambda endpoint
- `sheet_names` was added to `DocumentRef` in plan 2026-05-14-004; the
  Docker path (`_parse_excel_docker`) does not populate it — this is a known
  limitation, not a bug to fix here
- The team convention for empty-but-truthy state fields: check for
  meaningful content, not just presence (per BUG-009 pattern)

---

## Key Technical Decisions

- **Use `docs_by_id` lookup for `s3_key`** — do not add `factor_s3_key` to
  the join_rule prompt schema. Deriving it from state prevents LLM S3 key
  hallucination. (see origin: docs/brainstorms/2026-05-15-excel-join-rule-fix-requirements.md)

- **Three-level `factor_doc_type` resolution chain** —
  `rule.get("factor_doc_type")` → `docs_by_id` lookup → default `"pdf"`.
  This makes the prompt field useful while keeping old plans working.

- **Guard placement in `extraction_node` wraps `_run_extraction` output** —
  not a node-entry resume guard. The guard fires between the
  `_run_extraction` return and the `_validate_cir` call.

- **Export guard checks structural validity, not empty atoms** —
  `if not cir_document or not cir_document.get("source_file")` fires only
  when the dict is missing required CIRDocument fields. An empty `atoms`
  list is a valid degenerate case (actuary already approved it at HITL);
  `_build_csv` already handles it by emitting a header-only CSV.

- **Join rule skips surface as WARNING validation flags** — consistent with
  the team's convention of surfacing unexpected skips rather than silently
  passing. This ensures the actuary sees the flag in the review HITL.

- **Update plan prompt with `factor_doc_type`** — without the prompt update,
  `rule.get("factor_doc_type")` is always `None` and the rule-level branch
  is dead code in production. Both the prompt example and the `JoinRule`
  Pydantic model need the new field.

---

## Open Questions

### Resolved During Planning

- **Guard location in `extraction_node`:** Between `_run_extraction` return
  and `_validate_cir` call — guards against a structurally invalid
  `cir_document` produced by a failed extraction, not against stale
  checkpoint state.

- **Empty atoms guard scope:** Only block on missing required CIRDocument
  fields (`source_file`). `atoms = []` is valid; let export write a
  header-only CSV.

- **`factor_doc_id` not in `docs_by_id`:** Append a WARNING-level
  validation flag `"join rule skipped: factor doc {factor_doc_id} not found"`
  and return atoms unchanged. Do not set `phase=error`.

### Deferred to Implementation

- **`operation="lookup"` unimplemented:** Add `logger.warning(...)` to
  signal the skip; full implementation is out of scope for this fix.
- **Column-assignment override for join factor tables:** Both PDF and Excel
  join paths hardcode cells[0]/col[0] as key and cells[1]/col[1] as value.
  Future work if factor tables with non-standard column ordering emerge.

---

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for
> review, not implementation specification.*

```
_apply_join_rule(rule, atoms, tools_by_name, session_id, documents)
    │
    ├─ factor_doc_type = rule.get("factor_doc_type")
    │   └─ if None → docs_by_id.get(factor_doc_id, {}).get("type")
    │       └─ if still None → "pdf"
    │
    ├─ [PDF path — unchanged]
    │   get_rows = tools_by_name.get("get_table_rows")
    │   if not get_rows → return atoms
    │   call get_rows.ainvoke({doc_id, table_id, session_id, offset, limit})
    │   parse {"rows": [{"cells": [{value}]}]}
    │   build factor_lookup {key → float(value)}
    │   apply multiply to atoms
    │
    └─ [Excel path — new]
        read_excel_tool = tools_by_name.get("read_data_from_excel")
        if not read_excel_tool → WARNING flag, return atoms
        factor_doc_ref = docs_by_id.get(factor_doc_id)
        if not factor_doc_ref → WARNING flag, return atoms
        s3_key = factor_doc_ref.get("s3_key")
        sheet_names = factor_doc_ref.get("sheet_names", [])
        if sheet_names and factor_table_id < len(sheet_names):
            sheet_name = sheet_names[factor_table_id]
        else if rule.get("factor_sheet_name"):
            sheet_name = rule.get("factor_sheet_name")
        else:
            WARNING flag, return atoms
        raw = await read_excel_tool.ainvoke({s3_key, sheet_name})
        result = unwrap_mcp_result(raw)   # REQUIRED — langchain-mcp wraps
        data_rows = result if list else result.get("data", [])
        build factor_lookup from row col[0] → float(col[1])
        apply multiply to atoms
```

---

## Implementation Units

- [x] **Unit 1: Extend `_apply_join_rule` with Excel routing and validation flags**

**Goal:** Route the join rule tool call to `read_data_from_excel` for Excel
factor documents; parse its different result format; surface skips as
validation flags.

**Requirements:** R1, R3, R4, R5

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- Change signature: add `documents: list | None = None` parameter
- Build `docs_by_id` from the documents list inside the function (or accept
  it pre-built — either is fine; the call site already has it)
- Three-level `factor_doc_type` resolution: rule field → `docs_by_id` lookup
  → `"pdf"` default
- PDF branch: existing `get_table_rows` logic unchanged
- Excel branch:
  - `read_excel_tool = tools_by_name.get("read_data_from_excel")` — if
    absent, append WARNING to a new `join_warnings` list, return atoms
  - Resolve `factor_doc_ref` from `docs_by_id`; if absent, WARNING + return
  - Resolve `sheet_name` using `sheet_names[factor_table_id]` with fallback
    to `rule.get("factor_sheet_name", "")`; if empty, WARNING + return
  - Call `read_excel_tool.ainvoke({s3_key, sheet_name})`
  - Call `unwrap_mcp_result` on raw return
  - Parse using same pattern as `_extract_excel_table` lines 247-258 —
    treat `data_rows[n][col_names[0]]` as key, `[col_names[1]]` as value
    (first two columns of the result)
  - Build `factor_lookup` and apply multiply exactly as existing PDF branch
- Return `(updated_atoms, join_warnings)` tuple so caller can merge warnings
  into `validation_result`

**Note:** The updated call site in `_run_extraction` (lines 133-138) must
pass `documents` and collect `join_warnings`. Merge warnings into the
`sidecar` or a separate accumulator — Unit 2 (guard clause) covers how
they're surfaced in `validation_result`.

**Patterns to follow:**
- `_extract_excel_table` lines 247-258 for result parsing
- `_apply_join_rule` lines 317-327 for factor_lookup construction and atom apply
- `unwrap_mcp_result` pattern from `_extract_excel_table` line 241

**Test scenarios:**
- Happy path (PDF): rule with `factor_doc_type="pdf"` → `get_table_rows`
  called, atoms multiplied correctly
- Happy path (Excel): rule with `factor_doc_type="excel"` → `read_data_from_excel`
  called, atoms multiplied correctly
- Backward compat: rule with no `factor_doc_type`, factor doc in documents
  list has `type="excel"` → falls back to docs_by_id lookup, Excel path taken
- Backward compat: rule with no `factor_doc_type`, no doc in documents list
  → defaults to `"pdf"`, PDF path taken
- Missing factor doc: `factor_doc_id` not in `docs_by_id` → WARNING flag
  added, atoms returned unchanged, no exception
- Empty `sheet_names` and no `factor_sheet_name`: → WARNING flag, atoms
  unchanged
- `sheet_names` populated, `factor_table_id` in range → correct sheet used
- `sheet_names` populated, `factor_table_id` out of range → WARNING flag,
  atoms unchanged (not fallback to sheet 0 — see Key Technical Decisions)
- `read_data_from_excel` returns MCP error dict → WARNING flag, atoms unchanged
- `read_data_from_excel` returns empty list → factor_lookup is empty,
  atoms pass through with rates unchanged (no modification)
- `unwrap_mcp_result` called on raw Excel return before parsing

**Verification:**
- All test scenarios pass
- `test_e2e_live.py` (MOCK_LLM=true) still passes — no PDF regression

---

- [x] **Unit 2: Guard `extraction_node` against structurally invalid `cir_document`**

**Goal:** Prevent `_validate_cir` from receiving an empty or invalid dict
and raising a Pydantic `ValidationError`. Surface join_warnings from Unit 1
in `validation_result`.

**Requirements:** R2, R5

**Dependencies:** Unit 1 (defines `join_warnings` return from `_apply_join_rule`)

**Files:**
- Modify: `backend/src/agent/nodes/extract.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- After `cir_document, sidecar = await _run_extraction(...)` returns, check:
  `if not cir_document or not isinstance(cir_document, dict) or not cir_document.get("source_file")`
  → return `{"phase": "error", "error": "Extraction produced no data. Check MCP tool logs."}`
- Collect `join_warnings` from `_run_extraction` return (adjust return
  signature to a 3-tuple or attach warnings to sidecar metadata)
- Merge `join_warnings` into `validation_result` after `_validate_cir` returns:
  append each warning as `{"severity": "WARNING", "message": <text>}` to
  `validation_result["flags"]`

**Patterns to follow:**
- `extraction_node` existing try/except pattern at lines 61-63
- `_validate_cir` return structure (must have `"flags"` list key)

**Test scenarios:**
- `_run_extraction` returns `({}, {})` → node returns `phase=error`, no
  ValidationError in logs
- `_run_extraction` returns `(None, {})` → same
- `_run_extraction` returns valid `cir_document` → guard does not fire,
  normal flow continues
- `_run_extraction` returns valid doc + non-empty `join_warnings` → warnings
  merged into `validation_result["flags"]` with severity=WARNING
- `_run_extraction` raises RuntimeError → caught by existing except clause,
  returns `phase=error`

**Verification:**
- `pytest tests/test_agent_graph.py -k extraction -v` passes
- No `ValidationError` appears in logs when extraction fails

---

- [x] **Unit 3: Guard `export_node` against empty `cir_document` in state**

**Goal:** Replace Pydantic crash with a clean `phase=error` return when
`cir_document` is absent from state.

**Requirements:** R2

**Dependencies:** None (can land independently of Unit 1 and 2)

**Files:**
- Modify: `backend/src/agent/nodes/export.py`
- Test: `backend/tests/test_agent_graph.py`

**Approach:**
- After `cir_document = state.get("cir_document") or {}` (line 98) and
  before `_build_csv(cir_document)` (line 99), add:
  `if not cir_document or not cir_document.get("source_file")`
  → return `{"phase": "error", "error": "Export cannot proceed: no extraction data available."}`
- Intentionally does NOT block on `atoms = []` — header-only CSV is
  valid degenerate output when actuary has already approved

**Patterns to follow:**
- Existing `export_node` error return at lines 122-126
- `extraction_node` guard pattern from Unit 2 for consistency

**Test scenarios:**
- State has `cir_document={}` → `phase=error`, no ValidationError
- State has `cir_document=None` → same
- State has `cir_document` with `source_file` but `atoms=[]` → export
  proceeds, `_build_csv` produces header-only CSV, `phase=exported`
- State has a valid `cir_document` with atoms → normal export flow unchanged

**Verification:**
- `pytest tests/test_agent_graph.py -k export -v` passes
- `MOCK_LLM=true pytest tests/test_e2e_live.py -v -s` passes

---

- [x] **Unit 4: Update plan prompt with `factor_doc_type` in `join_rules` schema**

**Goal:** Ensure the LLM emits `factor_doc_type` in join rules so the
rule-level resolution branch in Unit 1 fires in practice.

**Requirements:** R1

**Dependencies:** None (can land before or alongside Unit 1)

**Files:**
- Modify: `backend/src/agent/prompts/plan.py`
- Modify: `backend/src/agent/nodes/plan.py` (JoinRule model, lines ~72-78)

**Approach:**
- In `plan.py` prompt, add `"factor_doc_type": "excel"` to the `join_rules`
  JSON example (line ~47)
- Add type rule: `- factor_doc_type: MUST be "pdf" or "excel", matching the
  type of the factor document`
- In `plan.py` node, extend the `JoinRule` Pydantic model with:
  `factor_doc_type: Optional[str] = None` and
  `factor_sheet_name: Optional[str] = None`
  (Optional so old plans without these fields remain valid)

**Patterns to follow:**
- Existing `join_rules` schema block at `prompts/plan.py` lines 45-54
- Existing `JoinRule` Pydantic model at `nodes/plan.py` lines ~72-78

**Test scenarios:**
- Test expectation: none — prompt text change has no unit-testable behavior.
  Coverage is provided by the E2E test in Unit 5.

**Verification:**
- `prompts/plan.py` join_rules example includes `factor_doc_type`
- `JoinRule` model accepts old plans without `factor_doc_type` (field is Optional)

---

- [x] **Unit 5: Verify fix end-to-end with real Excel file**

**Goal:** Confirm all four units work together with the real Excel file and
that existing PDF mock tests still pass.

**Requirements:** All (R1-R5)

**Dependencies:** Units 1, 2, 3, 4

**Files:**
- Run: `backend/tests/test_e2e_real.py`
- Run: `backend/tests/test_e2e_live.py`
- Output: `backend/test_output/rate_file_real.csv`

**Approach:**
- Run `MOCK_LLM=true pytest tests/test_e2e_live.py -v -s` — confirms no PDF
  regression
- Run `pytest tests/test_e2e_real.py -v -s` — confirms real Excel pipeline
  reaches `phase=exported` and produces a non-empty CSV

**Test scenarios:**
- `test_e2e_live.py` (MOCK_LLM=true): passes — PDF pipeline not regressed
- `test_e2e_real.py`: reaches `phase=exported`, `rate_file_real.csv` written
  with at least 1 data row and correct column headers

**Verification:**
- Both test files pass
- `backend/test_output/rate_file_real.csv` exists and has content

---

## System-Wide Impact

- **Interaction graph:** Only `_apply_join_rule` and `export_node` change.
  No callbacks or middleware affected.
- **Error propagation:** Join rule failures now surface as WARNING flags in
  `validation_result["flags"]` rather than silently returning unmodified atoms.
  Export failures now return `phase=error` cleanly instead of raising.
- **State lifecycle risks:** The `export_node` guard protects against
  sessions that resume after a crashed extraction. `cir_document={}` in a
  checkpoint will no longer cause a Pydantic crash.
- **API surface parity:** No API changes.
- **Integration coverage:** The `test_e2e_real.py` test provides full
  cross-layer coverage: real Excel → real MCP → real Bedrock → export.
- **Unchanged invariants:** Single-document PDF extraction path is
  unchanged. All existing `test_agent_graph.py` tests must continue to pass.

---

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| `read_data_from_excel` column order differs from `get_table_rows` — factor_lookup built from wrong columns | Factor lookup uses first two columns in both paths; this matches existing `_apply_join_rule` behavior for PDF. Flag as known limitation in code comment. |
| Old-plan backward compat breaks if `docs_by_id` keying differs from `factor_doc_id` in stored plan | Confirmed: `docs_by_id` keys on `doc_id`; Excel `doc_id` is `"excel:<filename>"` — must match what LLM writes in `factor_doc_id` during plan generation. Verified from learnings. |
| Docker MCP path (`_parse_excel_docker`) leaves `sheet_names=[]` — Excel join rule always hits WARNING path | Accepted — Docker path is dev-only. Lambda path (production) populates `sheet_names`. Log makes the skip visible. |

---

## Sources & References

- **Origin document:** [docs/brainstorms/2026-05-15-excel-join-rule-fix-requirements.md](docs/brainstorms/2026-05-15-excel-join-rule-fix-requirements.md)
- Related plan: `docs/plans/2026-05-14-004-fix-pdf-excel-mcp-cache-and-extraction-gaps-plan.md` (established Excel/PDF routing split)
- Related plan: `docs/plans/2026-05-14-003-fix-langgraph-node-bugs-plan.md` (node error handling patterns)
- Real-data test: `backend/tests/test_e2e_real.py`
- Mock test: `backend/tests/test_e2e_live.py`
