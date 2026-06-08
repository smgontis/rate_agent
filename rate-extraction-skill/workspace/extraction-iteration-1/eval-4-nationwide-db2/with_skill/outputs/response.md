# Nationwide DB2 Plan 170 Rate Extraction — Approach and Script

## Format Identification

This is a **Nationwide DB2 premium file**. The detection signal is clear:

- Sheets named `GROSS_PREM` and `C_GROSS_PRM` match the Nationwide DB2 pattern exactly.
- The key column `GP_PLAN` is an 8-digit composite integer — that is the primary
  indicator for this format family.
- The column `FULLPLAN` is absent (if it were present, this would be the older CFO
  DB2 format instead).

Reference: `rate-extraction-skill/references/nationwide-db2.md`

---

## Which Sheet Holds Plan 170?

According to the Nationwide DB2 reference:

- `GROSS_PREM` holds only plan codes 181, 188, 197, 198, 199, 981, 989, 997, 998, 999.
- `C_GROSS_PRM` holds all others, including plan codes 170–180.

**Plan 170 is in `C_GROSS_PRM`.**

Before running the script, verify this by checking the `Context` sheet in the
workbook. That sheet documents plan code assignments and may also tell you if a
different mortality code or interest code applies for this plan.

---

## GP_PLAN Key Decoding

`GP_PLAN` is an 8-digit integer decoded positionally:

| Position | Meaning           | Value for plan 170 Male | Value for plan 170 Female |
|----------|-------------------|-------------------------|---------------------------|
| 1        | Mortality Code    | 7                       | 7                         |
| 2        | Interest Code     | 6                       | 6                         |
| 3        | EBS Code          | 0                       | 0                         |
| 4        | Plan Qualification| 0                       | 0                         |
| 5–7      | Basic Plan Code   | 170                     | 170                       |
| 8        | Gender            | 7 (Male)                | 8 (Female)                |

- **Male GP_PLAN = 76001707** — matches your input exactly.
- **Female GP_PLAN = 76001708** — matches your input exactly.

The script will filter `C_GROSS_PRM` to rows where `GP_PLAN` is in
`{76001707, 76001708}`. All `GP_BAND` values (bands 1–4) are retained without
further filtering.

---

## UW Class Calculation

Four underwriting classes are derived from three source columns:

| UW Class              | Formula                              |
|-----------------------|--------------------------------------|
| S (Standard)          | `GP_BASIC_PREM`                      |
| N (Non-Smoker)        | `GP_BASIC_PREM - GP_NS_DISC`         |
| P (Preferred Non-Smkr)| `GP_BASIC_PREM - GP_PFD_DISC`        |
| T (Preferred Smoker)  | `GP_BASIC_PREM` (same as Standard)   |

All values are clipped to a minimum of 0. Rows where `GP_BASIC_PREM <= 0` are
dropped.

Note: `C_GROSS_PRM` also contains `GP_NS_STD_DISC`. This column is not used in
the standard UW class calculation above. If you need it as a fifth tier, let me
know and I will add it.

---

## Output Schema

```
Rate ID | Rate Type | Age | Band | Gender | UW Class | Rate | source_file | source_sheet
```

- `Rate ID` — you will supply this value.
- `Rate Type` — you will supply this value (the script accepts it as a parameter;
  the reference default is `"issue_age"` but we will use whatever you specify).
- `Age` — from `GP_AGE`.
- `Band` — from `GP_BAND` (1 = $0–$100K, 2 = $100K–$250K, 3 = $250K–$999K,
  4 = $1M+).
- `Gender` — decoded from last digit of `GP_PLAN` (7 or 4 → Male, 8 or 5 →
  Female).
- `UW Class` — S, N, P, or T.
- `Rate` — calculated rate, rounded to 4 decimal places.

---

## Extraction Steps (Manual Walkthrough)

1. Open the workbook and read the `Context` sheet. Confirm that plan 170 is
   assigned to `C_GROSS_PRM` and note the mortality/interest codes in use.
2. Load `C_GROSS_PRM` into a DataFrame.
3. Strip whitespace from all column names.
4. Filter rows: keep only `GP_PLAN` values `76001707` (Male) and `76001708`
   (Female). All bands are kept.
5. Decode gender: last digit 7 → "Male", last digit 8 → "Female".
6. Coerce `GP_BASIC_PREM`, `GP_PFD_DISC`, `GP_NS_DISC` to numeric; fill NaN
   with 0.
7. Drop rows where `GP_BASIC_PREM <= 0`.
8. For each surviving row, compute four rates (S, N, P, T) using the formulas
   above.
9. Explode (melt) the four UW classes into separate rows.
10. Assign your `Rate ID` and `Rate Type` to every row.
11. Round `Rate` to 4 decimal places.
12. Write output to CSV.

---

## Extraction Script

Save as `extract_nw_plan170.py`. Supply `RATE_ID`, `RATE_TYPE`, and
`INPUT_FILE` before running.

```python
import pandas as pd
import os

# ── User-supplied values ────────────────────────────────────────────────────
INPUT_FILE = r"path\to\your\nationwide_rate_file.xlsx"  # update this
RATE_ID    = "PLACEHOLDER"   # replace with the Rate ID you provide
RATE_TYPE  = "PLACEHOLDER"   # replace with the Rate Type you provide
OUTPUT_CSV = "plan170_rates.csv"
# ───────────────────────────────────────────────────────────────────────────

PLAN_CODE  = "170"
MORT_CODE  = "7"
INT_CODE   = "6"
EBS_CODE   = "0"
PLAN_QUAL  = "0"
DATA_SHEET = "C_GROSS_PRM"   # plan 170 lives here per the reference

# Build GP_PLAN keys
prefix    = f"{MORT_CODE}{INT_CODE}{EBS_CODE}{PLAN_QUAL}{PLAN_CODE}"
gp_male   = int(prefix + "7")   # 76001707
gp_female = int(prefix + "8")   # 76001708
gp_uni_m  = int(prefix + "4")   # 76001704 (unisex male, if present)
gp_uni_f  = int(prefix + "5")   # 76001705 (unisex female, if present)

gender_map = {
    gp_male:   "Male",
    gp_female: "Female",
    gp_uni_m:  "Male",
    gp_uni_f:  "Female",
}

print(f"Loading sheet '{DATA_SHEET}' from: {INPUT_FILE}")
xl = pd.ExcelFile(INPUT_FILE)

# ── Optional: check Context sheet ──────────────────────────────────────────
if "Context" in xl.sheet_names:
    ctx = xl.parse("Context")
    print("Context sheet loaded — verify plan 170 assignment manually if needed.")
    print(ctx.head(20))
# ───────────────────────────────────────────────────────────────────────────

df = xl.parse(DATA_SHEET)
df.columns = df.columns.str.strip()

print(f"Total rows in {DATA_SHEET}: {len(df)}")
print(f"Filtering for GP_PLAN in {list(gender_map.keys())}")

df = df[df["GP_PLAN"].isin(gender_map)].copy()
print(f"Rows matching plan 170: {len(df)}")

if df.empty:
    raise ValueError(
        f"No rows found for GP_PLAN in {list(gender_map.keys())}. "
        "Check the Context sheet and confirm the correct data sheet."
    )

df["Gender"] = df["GP_PLAN"].map(gender_map)

# Coerce rate columns to numeric
for col in ["GP_BASIC_PREM", "GP_PFD_DISC", "GP_NS_DISC"]:
    if col not in df.columns:
        print(f"WARNING: column '{col}' not found — defaulting to 0.")
        df[col] = 0.0
    else:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

# Drop rows with no base premium
df = df[df["GP_BASIC_PREM"] > 0].copy()
print(f"Rows after dropping GP_BASIC_PREM <= 0: {len(df)}")

# Build output rows — one row per UW class
output_rows = []
for _, row in df.iterrows():
    base    = row["GP_BASIC_PREM"]
    pfd     = row["GP_PFD_DISC"]
    ns      = row["GP_NS_DISC"]
    age     = int(row["GP_AGE"])
    band    = int(row["GP_BAND"])
    gender  = row["Gender"]

    uw_rates = {
        "S": base,
        "N": max(base - ns,  0.0),
        "P": max(base - pfd, 0.0),
        "T": base,
    }

    for uw_class, rate in uw_rates.items():
        if rate <= 0:
            continue
        output_rows.append({
            "Rate ID":      RATE_ID,
            "Rate Type":    RATE_TYPE,
            "Age":          age,
            "Band":         band,
            "Gender":       gender,
            "UW Class":     uw_class,
            "Rate":         round(rate, 4),
            "source_file":  os.path.basename(INPUT_FILE),
            "source_sheet": DATA_SHEET,
        })

result = pd.DataFrame(output_rows)
print(f"\nOutput rows: {len(result)}")
print(result.head(10).to_string(index=False))

result.to_csv(OUTPUT_CSV, index=False)
print(f"\nSaved to: {OUTPUT_CSV}")
```

---

## What I Need From You Before Running

1. **Rate ID** — the identifier to stamp on every output row.
2. **Rate Type** — the segment code (e.g., `PR`, `issue_age`, or whatever applies
   to this product).
3. **File path** — the full path to the Nationwide Excel workbook.

Once you provide those three values, update the three `PLACEHOLDER` / path
constants at the top of the script and run it. The output CSV will have one row
per (Age, Band, Gender, UW Class) combination for plan 170.

---

## Potential Edge Cases to Verify

- **`GP_NS_STD_DISC`** — this column exists in `C_GROSS_PRM` but is not used
  above. If you need a fifth UW class derived from it, let me know.
- **`GP_VARIANT_1`** — can be `0` (individual) or `'G'` (group). If only
  individual rates are needed, add a filter:
  `df = df[df["GP_VARIANT_1"] != "G"]`
- **`GP_SELECT_ULTIMATE_IND`** — `'S'` rows are select-period rates; blank rows
  are ultimate rates. Add a filter if one type is required.
- **`GP_COMPANY`** — `C_GROSS_PRM` may contain both `'PMLIC'` and `'PLACA'`
  rows. If you need only one company, add:
  `df = df[df["GP_COMPANY"] == "PMLIC"]` (or whichever applies).
- **Band 0** — may appear as a catch-all row. The script keeps it; drop it with
  `df = df[df["GP_BAND"] > 0]` if unwanted.
