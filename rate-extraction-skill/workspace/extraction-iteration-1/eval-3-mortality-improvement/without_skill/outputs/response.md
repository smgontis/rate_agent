# Generating 2029 Mortality Rates from Base Mortality and Improvement Scale

## Overview

To project mortality rates to a future year (2029), actuaries apply cumulative mortality improvement factors to a base year's mortality rates. This is standard practice in life insurance and annuity pricing, following frameworks like the Society of Actuaries (SOA) Scale MP or Scale G2.

---

## The Formula

### Core Concept

The improvement scale provides an annual percentage by which mortality rates are expected to *decrease* each year. To get the mortality rate in a future year, you compound these improvements over the number of years between the base year and the target year.

### Standard Projection Formula

```
q(x, t) = q(x, base_year) * PRODUCT[ (1 - AI(x, y)) for y in range(base_year + 1, target_year + 1) ]
```

Where:
- `q(x, t)`          = Projected mortality rate for age x in target year t
- `q(x, base_year)`  = Base mortality rate for age x
- `AI(x, y)`         = Annual improvement factor for age x in calendar year y (expressed as a decimal, e.g., 0.01 = 1%)
- `target_year`      = 2029
- `base_year`        = The base year of the mortality table (commonly 2012 for SOA tables, or as labeled in your workbook)

### Simplified Form (if improvement rate is constant across years)

If the improvement scale does not vary by calendar year (only by age), the formula collapses to:

```
q(x, 2029) = q(x, base_year) * (1 - AI(x))^(2029 - base_year)
```

### Important Notes on Sign Convention

- Improvement factors *reduce* mortality: multiplying by `(1 - AI)` moves rates downward.
- If your workbook stores improvement factors as negative values (e.g., -0.01 meaning a 1% improvement), adjust accordingly: multiply by `(1 + AI)` instead.
- Verify the sign convention in the `Mortality_Improvement_Scale` sheet before applying.

---

## Assumptions About Your Workbook

Based on the sheet names:

| Sheet                    | Expected Content                                                                 |
|--------------------------|----------------------------------------------------------------------------------|
| `Base_Mortality_Rate`    | Table of q(x) values by age (and possibly gender), at a specific base year       |
| `Mortality_Improvement_Scale` | Table of annual improvement percentages by age (and possibly calendar year) |

You will need to confirm:
1. What is the **base year** of the mortality table? (e.g., 2012, 2017, 2022)
2. Does the improvement scale vary by **calendar year**, or is it a single rate per age?
3. Are rates broken out by **gender** (Male / Female)?
4. What **age range** is covered?

---

## Python Code

```python
import pandas as pd

# ──────────────────────────────────────────────
# CONFIGURATION — adjust these to match your workbook
# ──────────────────────────────────────────────
SOURCE_FILE   = "2024 Annuitization Mortality with Improvement.xlsx"
BASE_YEAR     = 2012      # Change to the actual base year of the mortality table
TARGET_YEAR   = 2029
N_YEARS       = TARGET_YEAR - BASE_YEAR   # Number of improvement periods to apply

# Sheet and column name assumptions — update if your layout differs
BASE_SHEET        = "Base_Mortality_Rate"
IMPROVEMENT_SHEET = "Mortality_Improvement_Scale"

AGE_COL_BASE      = "Age"     # Column name for age in Base_Mortality_Rate
AGE_COL_IMP       = "Age"     # Column name for age in Mortality_Improvement_Scale

# If rates are split by gender, set GENDER_COLS accordingly, e.g. ["Male", "Female"]
# If there is no gender split, set GENDER_COLS = ["Rate"]
GENDER_COLS = ["Male", "Female"]   # Columns holding the actual rate values


# ──────────────────────────────────────────────
# STEP 1: Load data
# ──────────────────────────────────────────────
print("Loading workbook...")
xl = pd.ExcelFile(SOURCE_FILE)
print(f"  Sheets found: {xl.sheet_names}")

df_base = pd.read_excel(SOURCE_FILE, sheet_name=BASE_SHEET)
df_imp  = pd.read_excel(SOURCE_FILE, sheet_name=IMPROVEMENT_SHEET)

print(f"\nBase Mortality shape: {df_base.shape}")
print(df_base.head())

print(f"\nImprovement Scale shape: {df_imp.shape}")
print(df_imp.head())


# ──────────────────────────────────────────────
# STEP 2: Align on Age
# ──────────────────────────────────────────────
# Merge base rates and improvement factors on Age
df = pd.merge(
    df_base[[AGE_COL_BASE] + GENDER_COLS].rename(columns={AGE_COL_BASE: "Age"}),
    df_imp[[AGE_COL_IMP]   + GENDER_COLS].rename(
        columns={AGE_COL_IMP: "Age", **{g: f"{g}_Improvement" for g in GENDER_COLS}}
    ),
    on="Age",
    how="inner"
)

print(f"\nMerged dataframe shape: {df.shape}")
print(df.head())


# ──────────────────────────────────────────────
# STEP 3: Apply the improvement formula
#
#   q(x, 2029) = q(x, base_year) * (1 - AI(x))^N_YEARS
#
# Assumption: improvement scale is constant across calendar years (single rate per age).
# If your scale varies by calendar year, replace this block with the loop version below.
# ──────────────────────────────────────────────
for gender in GENDER_COLS:
    imp_col     = f"{gender}_Improvement"
    result_col  = f"{gender}_2029"

    # Validate: improvement factors should be small positives (e.g., 0.005 to 0.03)
    # If stored as percentages (e.g., 0.5 to 3.0), divide by 100 first.
    max_imp = df[imp_col].max()
    if max_imp > 1.0:
        print(f"  WARNING: {imp_col} max value is {max_imp:.2f}. "
              f"Values appear to be percentages — dividing by 100.")
        df[imp_col] = df[imp_col] / 100.0

    # Apply compound improvement
    df[result_col] = df[gender] * (1.0 - df[imp_col]) ** N_YEARS
    print(f"\nSample {result_col}:\n{df[['Age', gender, imp_col, result_col]].head(10)}")


# ──────────────────────────────────────────────
# STEP 3 (ALTERNATE): Year-by-year improvement loop
# Use this if your improvement scale has separate columns per calendar year
# e.g., columns: Age, 2013, 2014, ..., 2029
# ──────────────────────────────────────────────
# for gender in GENDER_COLS:
#     q = df_base.set_index(AGE_COL_BASE)[gender].copy()
#     for year in range(BASE_YEAR + 1, TARGET_YEAR + 1):
#         year_col = str(year)
#         if year_col in df_imp.columns:
#             ai = df_imp.set_index(AGE_COL_IMP)[year_col]
#             q = q * (1.0 - ai)
#         else:
#             print(f"  WARNING: Year {year} not found in improvement scale — skipping.")
#     df[f"{gender}_2029"] = q.values


# ──────────────────────────────────────────────
# STEP 4: Export results
# ──────────────────────────────────────────────
output_cols = ["Age"] + [f"{g}_2029" for g in GENDER_COLS]
df_output = df[output_cols].copy()

output_file = "Mortality_Rates_2029.xlsx"
df_output.to_excel(output_file, index=False, sheet_name="Mortality_Rates_2029")
print(f"\nOutput written to: {output_file}")
print(df_output.head(20).to_string(index=False))
```

---

## Step-by-Step Walkthrough

### Step 1 — Load Both Sheets
Read `Base_Mortality_Rate` and `Mortality_Improvement_Scale` from the workbook using `pd.read_excel`.

### Step 2 — Align by Age
Merge the two tables on the `Age` column so that each age has both its base rate and its improvement factor in the same row.

### Step 3 — Apply Compound Improvement
For each gender column, apply:

```
q(2029) = q(base) * (1 - AI)^N
```

where `N = 2029 - base_year`. The `(1 - AI)^N` term is the **cumulative improvement factor** — it represents the compound reduction in mortality over N years.

### Step 4 — Export
Write the projected 2029 rates to a new Excel file with age and projected rates per gender.

---

## Checklist Before Running

| Item | What to Verify |
|---|---|
| Base year | Check the workbook header or documentation tab — what year do the base rates represent? |
| Improvement sign | Are factors stored as positive decimals (0.01), positive percentages (1.0), or negative values? |
| Gender columns | What are the exact column names for male/female rates in each sheet? |
| Age column name | Is it "Age", "Attained Age", "Age Last Birthday", etc.? |
| Year-varying scale | Does the improvement scale have one column per calendar year, or one rate per age? |
| Units of base rates | Are q(x) values stored as decimals (0.001) or per-thousand (1.0)? Output units will match input. |

---

## Dependencies

Install required packages if not already present:

```bash
pip install pandas openpyxl
```

---

## Example Numeric Illustration

| Age | Base q(x) | Annual Improvement | Years | 2029 q(x) |
|-----|-----------|--------------------|-------|-----------|
| 65  | 0.01200   | 1.00% (0.0100)     | 17    | 0.01200 * (0.99)^17 = 0.01200 * 0.8429 = **0.01011** |
| 70  | 0.02000   | 1.20% (0.0120)     | 17    | 0.02000 * (0.988)^17 = 0.02000 * 0.8145 = **0.01629** |
| 75  | 0.03500   | 0.80% (0.0080)     | 17    | 0.03500 * (0.992)^17 = 0.03500 * 0.8726 = **0.03054** |

---

## Summary

The projection formula is straightforward: multiply each base mortality rate by the compound survival factor `(1 - AI)^N` for each age. The main practical challenge is confirming the base year, understanding the sign convention for improvements, and mapping the exact column names from your specific workbook layout. The code above includes automatic detection for percentage-scaled improvement factors and a commented-out alternate path for year-varying improvement scales.
