# Mortality Improvement Format

## Extraction Strategy

**Extract from the `Qx Table` sheet, not from `Base_Mortality_Rate` or `Mortality_Improvement_Scale`.**

The `Qx Table` sheet contains the final improvement-applied rates produced by the workbook's own formulas.
The other sheets are inputs to the formula — they are reference only.

---

## How to Read the Qx Table (Discover, Don't Assume)

**Never hardcode column indices, age ranges, or duration counts. Read the sheet and discover them.**

### Step 1 — Read the Input sheet to get `issue_year`

```
read_data_from_excel(sheet_name="Input")
```

Find the row where a cell contains "Issue Year:" — the value in the adjacent cell is `issue_year`.
Example: `{"col_1": "Issue Year:", "col_2": 2027}` → `issue_year = 2027`

If the Input sheet is absent or the row is missing, ask the user via `ask_clarifying_questions`.

### Step 2 — Read the Qx Table header row to discover column structure

```
read_data_from_excel(sheet_name="Qx Table", start_row=1, end_row=6)
```

Scan the returned rows to find:

1. **Header row** — the row where `col_0` = "Projection Year" (or similar label) and the remaining cells contain numeric issue ages (40, 41, 42 …). This row defines the column-to-age mapping.
2. **First data row** — the row immediately after the header row, where `col_0` is a small integer (duration = 1).

From the header row:
- Record the **column index** and **age value** for every non-null numeric cell.
- Split into **Male group** (the first contiguous run of age columns) and **Female group** (the second contiguous run after any gap/separator columns).
- The gap between the two groups contains separator columns (null or non-numeric) — skip them.

Example discovery from this workbook:
```
Header row (index 4, 0-based):
  col_0 = "Projection Year"   ← row axis label, skip
  col_1 = 40 (Male, age 40)
  col_2 = 41
  …
  col_81 = 120 (Male, age 120)
  col_82 = null               ← separator, skip
  col_83 = "Projection Year"  ← duplicate row-axis, skip
  col_84 = 40 (Female, age 40)
  …
  col_164 = 120 (Female, age 120)

→ Male group:   col_start=1,  col_end=81,  age_start=40
→ Female group: col_start=84, col_end=164, age_start=40
→ header_rows_to_skip = 4  (rows 0-3 are title/metadata, row 4 is the age header)
→ data_start_row = 5       (first row of actual rate data, 0-based: start=4 in row_axis.start)
```

**These values will differ in other workbooks.** Always discover them from the data.

### Step 3 — Build the `matrix_config` from what you discovered

```json
{
  "extraction_mode": "matrix_pivot",
  "matrix_config": {
    "row_axis": {
      "field": "duration",
      "start": <index of first data row, 0-based>
    },
    "col_groups": [
      {
        "start": <male_col_start>,
        "end":   <male_col_end>,
        "field": "age",
        "age_start": <male_age_start>,
        "constants": {"gender": "Male"}
      },
      {
        "start": <female_col_start>,
        "end":   <female_col_end>,
        "field": "age",
        "age_start": <female_age_start>,
        "constants": {"gender": "Female"}
      }
    ],
    "cell_field": "rate",
    "constants": {
      "issue_year": <issue_year from Input sheet>,
      "band": 1,
      "uw_class": "S"
    },
    "header_rows_to_skip": <number of non-data rows before the age header row>
  }
}
```

**Do NOT read all data rows during plan generation.** The extraction node reads the full sheet mechanically once the plan is confirmed.

---

## Rate ID and Rate Type

Both are **always user-provided**. Never construct or assume them.

Ask the user with `ask_clarifying_questions` before finalising the plan:
- "What Rate ID should be assigned to these rates?"
- "What Rate Type code should be used (e.g. PM, AM)?"

---

## Source Workbook Layout

### Sheet: `Input`

Contains metadata about the workbook configuration.

```
Typical rows:
  "Issue Year:"   <year>        ← read this to get issue_year
  "Mortality Improvement"  "On" / "Off"
```

### Sheet: `Base_Mortality_Rate`

Contains the base (un-improved) mortality rates by age and gender.

Discover the column layout by scanning for a header row that has "Gender:" and "Male" / "Female" labels,
then finding the Age and rate columns beneath them.

Typical structure (verify from the data):
```
  Male side:   Age column, rate column (cols 0-1)
  Female side: Age column, rate column (cols 4-5)
```

Ages range from 0 to the maximum attained age in the workbook. Only rows where the age cell is a valid integer are used.

### Sheet: `Mortality_Improvement_Scale`

Contains the annual improvement percentage by age and gender.

Typical structure (verify from the data):
```
  Col 0: Attained Age
  Col 1: Male scale (decimal, e.g. 0.01 = 1%/year)
  Col 2: Female scale
```

If a scale value is missing for an age, default to **0.01** (1% per year).

---

## The Improvement Formula

The `Qx Table` already has this formula applied — you read the final rates directly.
This section documents the formula for reference and verification:

```
attained_age        = issue_age + duration - 1
years_of_improvement = (issue_year + duration - 1) - improvement_base_year
final_rate          = base_rate[attained_age] * (1 - scale[attained_age]) ^ years_of_improvement
```

Where:
- `improvement_base_year` is read from the workbook context (typically 2012 for IA-2012 tables).
  The `Base_Mortality_Rate` sheet name or header (e.g. "2012IAMF.fac") identifies this year.
- If `attained_age` has no entry in the base table, `final_rate = 0.0`.

---

## Output Schema

| Field    | Value |
|----------|-------|
| Rate ID  | User-provided |
| Rate Type | User-provided |
| Age      | issue_age (discovered from header row) |
| Gender   | `"Male"` or `"Female"` |
| Band     | `1` |
| UW Class | `"S"` |
| Duration | 1 to N (discovered from data row count) |
| Rate     | final_rate (full-precision float) |

## Scale of Output

Output row count = (number of age columns per gender) × (number of duration rows) × 2 genders.

For this workbook: 81 ages × 80 durations × 2 = **12,960 rows** — the full matrix.

Null cells in the Excel sheet (upper triangle, where `attained_age = issue_age + duration - 1` exceeds
the base table's maximum age) are emitted as `rate=0.0`, not skipped.
The extractor always produces the complete age × duration × gender matrix.
