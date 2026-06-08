# GLWB Rate Formats

GLWB (Guaranteed Lifetime Withdrawal Benefit) files contain payout factor tables
that map attained ages to withdrawal rates. There are two variants: GLWB210
(simpler, attained-age only) and GLWB320 (includes issue age, producing a full
age-duration grid).

Both formats organize data in **sections** — one section per life type (Single
Life, Joint Life) and effective date combination. Each section has a header row,
an age row, and then data rows below.

---

## GLWB210 — Payout Factors by Attained Age Only

### Detection
A row contains `"Payout Factors by Attained Age"` but the first 20 rows do NOT
contain `"Issue Age"`.

### Raw Layout
```
Row N:    [metadata cols] ... | Single Life Payout Factors by Attained Age
Row N+1:  [header/blank]  ... | 55  | 60  | 65  | 70  | 75  | 80  | 85 | 90+
Row N+2:  1/1/2023        ... | 4.5 | 5.0 | 5.5 | 6.0 | 6.5 | 7.0 | 7.5 | 8.0
Row N+3:  (blank)         ... | 4.5 | 5.0 | 5.5 | 6.1 | 6.6 | 7.1 | 7.6 | 8.1
Row N+4:  7/1/2023        ... | 4.6 | 5.1 | 5.6 | 6.1 | 6.6 | 7.1 | 7.6 | 8.1
...
```

### Section Detection
Scan every row. When any cell in the row contains `"Payout Factors by Attained Age"`,
that starts a new section. The section ends when the next section starts, or at EOF.

Determine the segment from the same text:
- Contains `"Single Life"` → segment = `"Single Life"`
- Contains `"Joint Life"` → segment = `"Joint Life"`
- Otherwise → `"Unknown Segment"`

### Extracting Attained Ages
Look at up to 3 rows starting from the section header. From column index 4 onward,
collect cell values that are integers between 18 and 100 (inclusive). Handle `"90+"`
by stripping the `+`. You need at least 5 age values to consider it a valid age row.
Remove duplicates and sort.

### Processing Data Rows
For each row in the section:

1. **Skip if** column 0 is NaN or contains `"Effective Date"` (header text)
2. **Effective Date**: If column 0 contains `/` (slash), it's a date — update the
   current effective date. Otherwise, forward-fill from the previous date.
3. **Rate extraction**: Starting at column index 4, read one rate per attained age
   (aligned with the ages extracted from the header row).
   - Strip `%` suffix, convert to float
   - If a rate cell is empty/NaN, forward-fill from the previous row's rate for
     that same attained age
4. **Gender**: Always `"Unisex"` (GLWB210 doesn't split by gender)

### Output Schema
```
Attained_Age | Rate | Gender | Segment | Effective_Date
```

No Issue_Age or Duration — this is a pure attained-age lookup table.

---

## GLWB320 — Payout Factors with Issue Age and Duration

GLWB320 is the richer variant. It includes issue age, so you can compute duration
and produce a full grid.

### Detection
A row contains both `"Single Life Payout Factors by Attained Age"` AND `"Issue Age"`
somewhere in the first 20 rows.

### Raw Layout
```
Row N:    Effective Date | Rollup 1-10 | Rollup 11+ | GLWB Charge | Issue Age | [attained ages header or segment label]
Row N+1:  (blank)        | (blank)      | (blank)     | (blank)     | (blank)   | 55 | 60 | 65 | 70 | 75 | ...
Row N+2:  1/1/2023       | 7.00         | 6.00        | 0.50        | 45        | 4.5| 5.0| 5.5| 6.0| 6.5| ...
Row N+3:  (blank)        | (blank)      | (blank)     | (blank)     | 46        | 4.5| 5.0| 5.5| 6.0| 6.5| ...
Row N+4:  (blank)        | (blank)      | (blank)     | (blank)     | 47        | 4.6| 5.1| 5.6| 6.1| 6.6| ...
...
```

### Section Detection
Sections start where column 0 exactly equals `"Effective Date"`.

### Column Positions
| Column Index | Content |
|-------------|---------|
| 0 | Effective Date |
| 1 | Rollup Rate Years 1-10 (%) |
| 2 | Rollup Rate Years 11+ (%) |
| 3 | GLWB Charge (%) |
| 4 | Issue Age |
| 5+ | Rate values aligned with attained ages |

### Extracting Attained Ages
From the row immediately after the section header (row N+1), starting at column 5,
collect integer values. Handle `"95+"` by stripping the `+`. Convert floats like
`60.0` to int.

### Segment Identification
Check column 5 of the header row for `"Single Life"` or `"Joint Life"`. If not
found there, scan all columns in the header row.

### Processing Data Rows
For each row from (section_start + 2) to section_end:

1. **Metadata forward-fill**: Columns 0-3 may have values or be blank.
   - Column 0: If it contains `/` or `-`, treat as a new effective date
   - Columns 1-3: If non-blank and not `"N/A"`, update the running value
   - Strip `%` suffix from all percentage values
2. **Issue Age**: Read from column 4. Skip rows where it's NaN. Convert to int.
3. **Rates**: Starting at column 5, one rate per attained age.
   - Strip `%`, convert to float
   - Skip `"N/A"` values
4. **Duration** = Attained_Age - Issue_Age. Only keep if Duration >= 0.

### Output Schema
```
Issue_Age | Attained_Age | Duration | Rate | Gender | Segment | Effective_Date | Rollup_Rate_Years_1_10 | Rollup_Rate_Years_11_Plus | GLWB_Charge
```

- Gender is always `"Unisex"` (not specified in source data)
- Default values if columns are missing: Rollup rates = 0.00, GLWB Charge = 0.50
