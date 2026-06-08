---
title: "feat: Matrix pivot extraction mode for age-duration rate tables"
type: feat
status: active
date: 2026-05-18
origin: backend/test_output/pipeline_analysis_20260518_080501.md
---

# Matrix Pivot Extraction Mode for Age-Duration Rate Tables

## Overview

The extraction pipeline currently handles only flat tables (one atom per row). Matrix-shaped data like the Qx Table (80 rows x 165 columns = 12,960 rate values) cannot be extracted correctly. The LLM also wastes tokens by reading the full matrix and producing 163+ column_assignments.

This plan introduces a **generalized matrix pivot extraction mode** where:
1. The LLM reads only 5 sample rows to identify the matrix pattern
2. The LLM outputs a compact "recipe" describing axes and groupings (~200 tokens)
3. The extraction node reads the full matrix from MCP (code-only, no LLM) and mechanically pivots it into atoms

This handles mortality-improvement tables today and any future matrix format (surrender charge grids, premium matrices, etc.) generically.

## Problem Frame

E2E test results (2026-05-18) show the agent:
- Read `Base_Mortality_Rate` instead of `Qx Table` (wrong source sheet)
- Produced 246 rows instead of 12,960 (wrong dimensionality)
- Lost gender, duration, rate_id fields (couldn't represent matrix structure)
- Consumed ~50K tokens for plan generation reading full sheets

Root cause: no extraction mode exists for matrix-shaped data. The plan schema only supports flat `column_assignments`, and the extraction node only produces one atom per source row.

## Requirements Trace

- R1. LLM reads only sample rows (<=5) from matrix sheets to recognize the pattern
- R2. Plan schema supports a compact matrix recipe (axes, column groups, constants)
- R3. Extraction node pivots a matrix into (Age x Gender x Duration) atoms without LLM involvement
- R4. Skill file guides the LLM to identify Qx Table as the extraction source
- R5. Header/label rows are filtered out (no null-rate atoms in output)
- R6. User is shown a 3-row preview for confirmation, not the full 12,960 rows
- R7. Clarification questions for Rate ID and Rate Type reach the user in the test harness

## Scope Boundaries

- This plan covers the extraction pipeline (plan schema, extraction node, skill, prompt, test)
- Does NOT change the frontend confirmation UI card rendering (existing `renderExtractionPlan` suffices)
- Does NOT change the export node or S3 upload logic
- Does NOT implement new MCP tools — uses existing `read_data_from_excel`

### Deferred to Separate Tasks

- Frontend showing a richer matrix preview card: future iteration
- Support for multi-year extraction (looping over issue years): separate feature

## Context & Research

### Relevant Code and Patterns

- `backend/src/agent/nodes/extract.py` — `_extract_excel_table()` is the pivot target (line 239)
- `backend/src/agent/nodes/plan.py` — `TablePlanEntry` pydantic model (line 62)
- `backend/src/agent/prompts/plan.py` — system prompt `SYSTEM_PROMPT` (line 3)
- `backend/src/skills/references/mortality-improvement.md` — skill file
- `backend/src/cir/schema.py` — `RateAtom` with age, gender, duration, rate fields
- `backend/tests/test_e2e_analysis.py` — E2E test with `_CLARIFICATION_ANSWERS` (already fixed)

### Institutional Learnings

- MCP `read_data_from_excel` returns all rows as JSON when no `start_row`/`end_row` given — ~290KB for Qx Table, handled fine by the extraction node
- The LLM calling `read_data_from_excel` with `start_row=1, end_row=5` is already proven to work for sampling

### External References

- Target output format confirmed from `backend/test_output/2030_Age Duration.xlsx`: Rate ID, Rate Type (PM), Age (40-120), Gender (Male/Female), Band (1), UW Class (S), Duration (1-80), Rate

## Key Technical Decisions

- **Generic, not mortality-specific**: The `matrix_config` schema works for any matrix-shaped table (surrender charges, premium grids, etc.) by parameterizing axes and groups
- **LLM produces recipe, code pivots**: The LLM never sees 12,960 cells — it reads 5 rows, recognizes the pattern, and outputs a ~10-line config. The extraction node does mechanical work
- **One full MCP read during extraction**: The extraction node reads the full sheet in one call (80 rows, ~290KB JSON). This never touches the LLM — it's code-to-code. No pagination needed
- **Header filtering as generic guard**: Skip any row where required fields resolve to null after column mapping — applies to all extraction modes, not just matrix
- **Rate ID and Rate Type always user-provided**: Per user decision — the skill and prompt must never auto-assign these. They flow from clarification answers into the plan's `constants` field

## Open Questions

### Resolved During Planning

- **Should matrix_config coexist with column_assignments?** Yes — `extraction_mode` field selects which path the extraction node takes. `column_assignments` remains for flat tables. Both live on `TablePlanEntry`
- **Should the extraction node read with row limits?** No — one full read is fine. The data stays in the extraction node (code) and never goes back to the LLM

### Deferred to Implementation

- Exact header row count detection — the extraction node will skip rows where `duration` parses as non-integer (header rows have text labels)
- Whether `age_start` should be validated against the actual column headers or trusted from the LLM

## High-Level Technical Design

> *This illustrates the intended approach and is directional guidance for review, not implementation specification. The implementing agent should treat it as context, not code to reproduce.*

```
LLM Plan Generation (5 sample rows → compact recipe):
┌──────────────────────────────────────────────────────────┐
│  read_data_from_excel(sheet="Qx Table", end_row=5)       │
│  → LLM sees: header structure, col layout, sample values │
│  → LLM outputs:                                          │
│    {                                                     │
│      "extraction_mode": "matrix_pivot",                  │
│      "matrix_config": {                                  │
│        "row_axis": {"field": "duration", "start": 5},    │
│        "col_groups": [                                   │
│          {"start": 1, "end": 81, "field": "age",         │
│           "age_start": 40, "constants": {"gender":"Male"}},
│          {"start": 83, "end": 163, "field": "age",       │
│           "age_start": 40, "constants": {"gender":"Female"}}
│        ],                                                │
│        "cell_field": "rate",                             │
│        "constants": {"band": 1, "uw_class": "S"},        │
│        "header_rows_to_skip": 4                          │
│      }                                                   │
│    }                                                     │
└──────────────────────────────────────────────────────────┘

Extraction Node (full read → mechanical pivot):
┌──────────────────────────────────────────────────────────┐
│  read_data_from_excel(sheet="Qx Table")  // all rows     │
│  for row in data_rows[header_skip:]:                     │
│    duration = row[0]  // row axis                        │
│    for group in col_groups:                              │
│      for col_idx in range(group.start, group.end+1):    │
│        age = group.age_start + (col_idx - group.start)  │
│        rate = row[col_idx]                               │
│        emit RateAtom(                                    │
│          rate_id=plan.rate_id,                           │
│          rate_type=plan.rate_type,                       │
│          age=age, gender=group.constants.gender,         │
│          duration=duration, rate=rate,                   │
│          band=constants.band, uw_class=constants.uw_class│
│        )                                                 │
└──────────────────────────────────────────────────────────┘
```

## Implementation Units

- [ ] **Unit 1: Extend plan schema with matrix_config**

**Goal:** Add `extraction_mode` and `matrix_config` fields to `TablePlanEntry` so the LLM can output compact matrix recipes.

**Requirements:** R2

**Dependencies:** None

**Files:**
- Modify: `backend/src/agent/nodes/plan.py` (TablePlanEntry model, lines 62-70)

**Approach:**
- Add `extraction_mode: Optional[Literal["flat", "matrix_pivot"]] = "flat"` to `TablePlanEntry`
- Add `matrix_config: Optional[MatrixConfig] = None` — new Pydantic model with `row_axis`, `col_groups`, `cell_field`, `constants`, `header_rows_to_skip`
- Keep `column_assignments` for backward compat — used when `extraction_mode == "flat"`

**Patterns to follow:**
- Existing `JoinRule` model in same file — same Pydantic BaseModel pattern

**Test scenarios:**
- Happy path: `TablePlanEntry` with `extraction_mode="matrix_pivot"` and valid `matrix_config` validates successfully
- Happy path: `TablePlanEntry` with no `extraction_mode` defaults to `"flat"` and works as before
- Edge case: `extraction_mode="matrix_pivot"` with `matrix_config=None` raises validation error

**Verification:**
- Existing tests still pass (backward compat)
- New model can be serialized to/from JSON matching the recipe format above

---

- [ ] **Unit 2: Add matrix pivot extraction logic**

**Goal:** Implement `_extract_matrix_pivot()` in the extraction node that reads the full sheet and mechanically emits atoms.

**Requirements:** R3, R5

**Dependencies:** Unit 1

**Files:**
- Modify: `backend/src/agent/nodes/extract.py` (add `_extract_matrix_pivot` function, modify `_run_extraction` to dispatch on `extraction_mode`)
- Test: `backend/tests/test_extraction_pivot.py`

**Approach:**
- In `_run_extraction`, check `table_plan.get("extraction_mode")` — if `"matrix_pivot"`, call `_extract_matrix_pivot()` instead of `_extract_excel_table()`
- `_extract_matrix_pivot()` does one `read_data_from_excel` call (no row limits), then:
  - Skips `header_rows_to_skip` rows
  - For each remaining row: reads the row_axis field (duration) from col 0
  - For each col_group: iterates cols, computes age from `age_start + offset`, reads rate from cell, emits one `RateAtom` with all constants applied
  - Skips any row where `duration` is not a valid integer (header/label filtering)
  - Skips any cell where `rate` is not a valid float (null cells)

**Patterns to follow:**
- `_extract_excel_table()` in same file for MCP call pattern and atom construction

**Test scenarios:**
- Happy path: 3x4 mock matrix (3 durations, 2 male cols + 2 female cols) → produces 12 atoms with correct age/gender/duration/rate
- Edge case: header rows with text in duration column are skipped
- Edge case: null rate cells are skipped (no atom emitted)
- Edge case: `matrix_config` with single col_group (male only) produces half the atoms
- Integration: full MCP call with mocked `read_data_from_excel` returning realistic Qx Table shape

**Verification:**
- Unit test produces exact expected atom count from known input dimensions
- No null-rate or null-duration atoms in output

---

- [ ] **Unit 3: Update skill file to guide pattern recognition**

**Goal:** Improve the mortality-improvement skill so the LLM recognizes the Qx Table as the extraction source and outputs a `matrix_pivot` recipe.

**Requirements:** R1, R4

**Dependencies:** Unit 1 (needs to know the schema)

**Files:**
- Modify: `backend/src/skills/references/mortality-improvement.md`

**Approach:**
- Add an `## Extraction Strategy` section that says:
  - "The `Qx Table` sheet contains the final improvement-applied rates. Extract from this sheet."
  - "Structure: rows = duration (1-80), columns = issue ages (40-120), two gender groups side by side"
  - "Male columns: 1-81, Female columns: 83-163"
  - "Use `extraction_mode: matrix_pivot` — read 5 sample rows to confirm structure, then describe the matrix_config"
- Keep existing formula documentation (useful for validation/understanding) but mark it as reference, not extraction logic

**Patterns to follow:**
- Existing skill structure (sections for Source Workbook Layout, Output Schema, etc.)

**Test scenarios:**
Test expectation: none -- skill file is documentation, not executable code

**Verification:**
- Skill content clearly distinguishes "computation inputs" from "extraction source"
- `Qx Table` is named as the extraction target

---

- [ ] **Unit 4: Update system prompt for matrix_pivot output**

**Goal:** Tell the LLM about the `matrix_pivot` extraction mode so it knows to use compact recipes for matrix data.

**Requirements:** R1, R6

**Dependencies:** Unit 1

**Files:**
- Modify: `backend/src/agent/prompts/plan.py`

**Approach:**
- In the OUTPUT FORMAT section, add a second example showing `extraction_mode: "matrix_pivot"` with `matrix_config`
- In EXECUTION SEQUENCE Step 1, add: "For matrix-shaped sheets (many columns per issue age), read only 5 sample rows to identify the axis structure"
- In Step 2, add: "If the skill indicates a matrix layout, produce a `matrix_config` recipe instead of per-column assignments. Read only enough rows to confirm the pattern."
- Add a `preview_sample` field requirement: "Include 3 sample atoms in the extraction plan for user confirmation"

**Patterns to follow:**
- Existing prompt structure (Step 1 / Step 2 / Step 3 / Step 4 pattern)

**Test scenarios:**
Test expectation: none -- prompt is natural language, validated by E2E test

**Verification:**
- Prompt mentions `matrix_pivot` and `matrix_config` as valid output
- Prompt instructs "read only 5 sample rows" for matrix detection

---

- [ ] **Unit 5: Add header-row guard to flat extraction**

**Goal:** Prevent null-rate/null-age atoms from leaking through in flat extraction mode (existing `_extract_excel_table`).

**Requirements:** R5

**Dependencies:** None (can be done in parallel)

**Files:**
- Modify: `backend/src/agent/nodes/extract.py` (inside `_extract_excel_table`, after `_normalize_field_map`)
- Test: `backend/tests/test_extraction_pivot.py` (add cases to same file)

**Approach:**
- After `_normalize_field_map(field_map)` produces the normalized dict, check: if `schema_type` requires `rate` (AGE_DURATION, ATTAINED_AGE) and `rate` is None or non-numeric, skip the row
- Similarly skip if `age` is None for age-based schemas
- This is a 3-line guard, not a rewrite

**Patterns to follow:**
- The existing `except Exception: continue` pattern already skips malformed rows — this extends it to semantic validation

**Test scenarios:**
- Happy path: row with age=40, rate=0.001 → atom created
- Edge case: row with age=None, rate=None → skipped (header row)
- Edge case: row with age=40, rate=None → skipped (missing rate)
- Edge case: row with age="Age[x]", rate="q x+0" → skipped (text in numeric fields)

**Verification:**
- No atoms with null rate or null age in output for age-based schemas

---

- [ ] **Unit 6: Wire up E2E test with clarification answers**

**Goal:** Pre-fill the test with realistic clarification answers and validate the full pipeline produces correct output.

**Requirements:** R7

**Dependencies:** Units 1-5

**Files:**
- Modify: `backend/tests/test_e2e_analysis.py` (`_CLARIFICATION_ANSWERS` dict)

**Approach:**
- Fill in: `{"0": "2027IA", "1": "PM", "2": "2027", "3": "Use Qx Table"}`
- Add assertions: output CSV has 12,960 data rows, rate_id = "2027IA", gender in ("Male", "Female"), duration 1-80, age 40-120
- Add a spot-check assertion: age=40, gender=Male, duration=1 rate matches the Qx Table cell value

**Patterns to follow:**
- Existing assertion pattern at bottom of test (line 711-714)

**Test scenarios:**
- Happy path: full pipeline with answers → 12,960 rows, all fields populated, rate values match source
- Edge case: pipeline with empty answers (existing behavior) → still produces output (best-guess mode), but with empty rate_id

**Verification:**
- `pytest tests/test_e2e_analysis.py -v -s --timeout=600` passes
- Output CSV matches target format from `2027_Age Duration.xlsx` reference file

## System-Wide Impact

- **Plan schema change**: `TablePlanEntry` grows two optional fields. Existing plans with `extraction_mode=None` default to `"flat"` — no migration needed
- **Extraction node**: New code path only activates when `extraction_mode == "matrix_pivot"` — flat extraction unchanged
- **Prompt change**: Additive — new example and guidance, existing instructions preserved
- **Token savings**: Plan generation drops from ~50K input tokens to ~3K for matrix documents
- **Latency**: Plan generation goes from 6 LLM rounds (90s) to 3-4 rounds (~40s) for matrix files

## Risks & Dependencies

| Risk | Mitigation |
|------|------------|
| LLM may still read full Qx Table despite prompt guidance | Skill explicitly says "read 5 rows only"; prompt says "do NOT read full matrix sheets" |
| Column indices may shift across different workbook versions | Agent confirms structure from sample rows each time — not hardcoded |
| MCP returns 290KB JSON for full Qx Table read | Already proven to work in current E2E test — no change needed |
| Clarification answers format may not match question indices | Test prints questions with indices; frontend already uses indexed dict |

## Sources & References

- E2E test output: `backend/test_output/pipeline_analysis_20260518_080501.md`
- Target format: `backend/test_output/2030_Age Duration.xlsx` (12,960 rows, Male+Female, ages 40-120, durations 1-80)
- Current extraction node: `backend/src/agent/nodes/extract.py`
- Current skill: `backend/src/skills/references/mortality-improvement.md`
