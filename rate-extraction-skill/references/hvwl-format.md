# HVWL CV Codes Format

HVWL (High Value Whole Life) CV (Cash Value) files contain rider rates organized
in repeating section blocks. Each block is for one issue age and one product code.
The transformation unpacks duration range columns into individual duration rows.

## Detection
The first column contains the string `CLASS-BASE-SUB` somewhere in the first 50
rows. There should also be a `DURATIONS` row nearby.

## Raw Layout

Each section block looks like this:

```
Row A:  CLASS-BASE-SUB | (column headers for the class info)
Row B:  2-14-1         | 45     | (other metadata...)        ← product code + issue age
Row C:  DURATIONS      | 1 - 10 | 11 X 20 | 21 - 30 | ... | NFO DUR | NFO AMT
Row D:  (label)        | 0.0012 | 0.0089  | 0.0145  | ... | 5       | 1000
Row E:  (label)        | 0.0013 | 0.0091  | 0.0148  | ... |         |
Row F:  (label)        | 0.0014 | 0.0093  | 0.0151  | ... |         |
... (up to 10 data rows per section)
```

Then the pattern repeats: another CLASS-BASE-SUB row, another product code row,
another DURATIONS header, more data rows.

## Section Extraction

### Finding Section Boundaries
1. Convert the first column to strings. Find all rows where value = `"CLASS-BASE-SUB"`.
   Also find all rows where value = `"DURATIONS"`.
2. Each CLASS-BASE-SUB row starts a new section.

### Reading Section Metadata
For each CLASS-BASE-SUB row at index `N`:
1. **Product code row** is at `N + 1`
   - Column 0 = product code (must match regex `\d+-\d+-\d+`, e.g., `"2-14-1"`)
   - Column 1 = Issue Age (integer)
   - If column 0 doesn't match the product code pattern, skip this section
2. **CLASS-BASE-SUB value** = the full content of the CLASS-BASE-SUB row
3. **DURATIONS row** = the next `DURATIONS` row after index `N`

### Reading Duration Columns
Parse the DURATIONS row (starting from column 1) to get the duration range labels:
- `"1 - 10"` → starting duration = 1
- `"11 X 20"` → starting duration = 11
- `"21 - 30"` → starting duration = 21
- General pattern: extract the first number from the string

Parsing rules:
- Split on ` - ` (space-dash-space) → take first part
- Split on ` X ` (space-X-space, case insensitive) → take first part
- Split on `-` (bare dash) → take first part
- Fallback: extract first number via regex `\d+`

### Reading NFO Values
From the **first data row** after DURATIONS:
- Column 11 = NFO DUR
- Column 12 = NFO AMT

These values are the same for all rows in the section.

## Transformation

For each data row in the section (up to 10 rows after the DURATIONS header):

1. `row_number` = 1-based index within the data block (first data row = 1)
2. For each duration range column:
   - `duration = range_start + (row_number - 1)`
   - `attained_age = issue_age + duration`
   - `rate` = the cell value at this row and column (clean: strip commas, convert to float)
3. Skip cells that are NaN or empty

### Output Record
```python
{
    'Issue_Age': issue_age,           # from the product code row
    'Attained_Age': attained_age,     # calculated
    'Duration': duration,             # calculated
    'Rate': rate,                     # from the cell
    'Gender': 'M',                    # always Male (hardcoded)
    'Segment': 'S',                   # always Standard
    'Product_Code': product_code,     # e.g., "2-14-1"
    'CLASS-BASE-SUB': class_base_sub, # full row value
    'NFO DUR': nfo_dur,              # from first data row, col 11
    'NFO AMT': nfo_amt               # from first data row, col 12
}
```

## Output Schema
```
Issue_Age | Attained_Age | Duration | Rate | Gender | Segment | Product_Code | CLASS-BASE-SUB | NFO DUR | NFO AMT
```

## Example Calculation

Given:
- Issue Age = 45
- Duration ranges: `1 - 10`, `11 X 20`, `21 - 30`
- Data row 3 (row_number = 3), with rates: 0.0014, 0.0093, 0.0151

Produces:
```
Issue_Age=45, Duration=3,  Attained_Age=48, Rate=0.0014  (range "1-10", start=1, +2)
Issue_Age=45, Duration=13, Attained_Age=58, Rate=0.0093  (range "11 X 20", start=11, +2)
Issue_Age=45, Duration=23, Attained_Age=68, Rate=0.0151  (range "21-30", start=21, +2)
```
