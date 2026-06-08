# Generating 2029 Mortality Rates from Base Mortality and Improvement Scale

## File Detection

The source file `2024 Annuitization Mortality with Improvement.xlsx` contains
two sheets — `Base_Mortality_Rate` and `Mortality_Improvement_Scale` — which
matches the **Mortality Improvement** format exactly. This is a multi-sheet
workbook where a base rate table is combined with an annual improvement scale
to produce projected mortality rates for a target issue year.

---

## Source Sheet Layouts

### Sheet: `Base_Mortality_Rate`

Rows 7 through 127 (ages 0–120). Two gender blocks side-by-side:

| Columns | Content |
|---------|---------|
| Column 1 | Age (Male) |
| Column 2 | Base Rate (Male) |
| Column 5 | Age (Female) |
| Column 6 | Base Rate (Female) |

Only rows where the age cell is not null are used.

### Sheet: `Mortality_Improvement_Scale`

Rows 6 through 126 (ages 0–120). One age column, two gender scale columns:

| Column | Content |
|--------|---------|
| Column 1 | Age |
| Column 2 | Male annual improvement (decimal, e.g., 0.01 = 1%) |
| Column 3 | Female annual improvement |

If a scale value is missing, default to 0.01 (1% per year).

---

## The Improvement Formula

For each combination of issue age, duration, and gender:

```
attained_age        = issue_age + duration - 1
years_of_improvement = (issue_year + duration - 1) - improvement_base_year
final_rate          = base_rate[attained_age] * (1 - improvement_scale[attained_age]) ^ years_of_improvement
```

### Key Constants

| Constant | Value | Meaning |
|----------|-------|---------|
| `improvement_base_year` | 2012 | Fixed — the base mortality table is calibrated to calendar year 2012 |
| `issue_year` | 2029 | The year for which rates are being projected |
| Issue ages | 40–120 | Rows in the output |
| Durations | 1–80 | Columns / policy years |

If an attained age has no entry in the base rate table, `final_rate = 0.0`.

### Worked Example for 2029

Issue year = 2029, issue age = 65, duration = 5:

```
attained_age        = 65 + 5 - 1 = 69
years_of_improvement = (2029 + 5 - 1) - 2012 = 21
final_rate          = base_rate[69] * (1 - scale[69]) ^ 21
```

If base_rate[69] = 0.018 and scale[69] = 0.012:

```
final_rate = 0.018 * (1 - 0.012) ^ 21
           = 0.018 * 0.988 ^ 21
           = 0.018 * 0.7757   (approx)
           = 0.013963
```

The improvement factor grows with duration because the policy is projected
further into the future, and mortality continues to improve each year.

---

## Output Schema

Each row in the output represents one (issue_age, gender, duration) combination:

| Column   | Value / Description |
|----------|---------------------|
| Rate ID  | `"2029IA"` |
| Rate Type | `"PM"` (per-mille mortality) |
| Age      | Issue age, 40–120 |
| Gender   | `"Male"` or `"Female"` |
| Band     | `1` |
| UW Class | `"S"` (Standard) |
| Duration | 1–80 |
| Rate     | Calculated `final_rate` (full precision float) |

Scale: 81 issue ages × 80 durations × 2 genders = **12,960 rows**.

Output file: `2029_Age Duration.xlsx`, sheet name: `2029_Age Duration`.

---

## Python Code

```python
import pandas as pd
import numpy as np
from itertools import product

# ── Constants ────────────────────────────────────────────────────────────────
SOURCE_FILE         = "2024 Annuitization Mortality with Improvement.xlsx"
ISSUE_YEAR          = 2029
IMPROVEMENT_BASE_YEAR = 2012
ISSUE_AGES          = range(40, 121)   # 40 to 120 inclusive
DURATIONS           = range(1, 81)     # 1 to 80 inclusive
DEFAULT_SCALE       = 0.01             # fallback if improvement scale is missing
OUTPUT_FILE         = f"{ISSUE_YEAR}_Age Duration.xlsx"
OUTPUT_SHEET        = f"{ISSUE_YEAR}_Age Duration"

# ── Step 1: Read Base Mortality Rates ─────────────────────────────────────────
# Rows 7-127 in the sheet = pandas rows 6-126 (0-indexed) after skipping header rows.
# Use header=None so we control column references directly.
base_raw = pd.read_excel(
    SOURCE_FILE,
    sheet_name="Base_Mortality_Rate",
    header=None,
    skiprows=6       # skip the first 6 rows (rows 1-6); data starts at row 7
)

# Column indices (0-based): col 0 = Male Age, col 1 = Male Rate,
#                            col 4 = Female Age, col 5 = Female Rate
male_base_df   = base_raw[[0, 1]].dropna(subset=[0])
female_base_df = base_raw[[4, 5]].dropna(subset=[4])

male_base_df.columns   = ["Age", "Rate"]
female_base_df.columns = ["Age", "Rate"]

# Build lookup dictionaries: age (int) -> base rate (float)
male_base   = dict(zip(male_base_df["Age"].astype(int), male_base_df["Rate"].astype(float)))
female_base = dict(zip(female_base_df["Age"].astype(int), female_base_df["Rate"].astype(float)))

# ── Step 2: Read Improvement Scale ────────────────────────────────────────────
# Rows 6-126 in the sheet = pandas rows 5-125 after skiprows=5.
# Col 0 = Age, Col 1 = Male Scale, Col 2 = Female Scale
scale_raw = pd.read_excel(
    SOURCE_FILE,
    sheet_name="Mortality_Improvement_Scale",
    header=None,
    skiprows=5       # skip the first 5 rows; data starts at row 6
)

scale_raw.columns = ["Age", "Male_Scale", "Female_Scale"]
scale_raw = scale_raw.dropna(subset=["Age"])
scale_raw["Age"] = scale_raw["Age"].astype(int)

# Fill missing scale values with the default
scale_raw["Male_Scale"]   = scale_raw["Male_Scale"].fillna(DEFAULT_SCALE).astype(float)
scale_raw["Female_Scale"] = scale_raw["Female_Scale"].fillna(DEFAULT_SCALE).astype(float)

male_scale   = dict(zip(scale_raw["Age"], scale_raw["Male_Scale"]))
female_scale = dict(zip(scale_raw["Age"], scale_raw["Female_Scale"]))

# ── Step 3: Generate Improved Rates ──────────────────────────────────────────
def compute_improved_rate(base_dict, scale_dict, issue_age, duration, issue_year):
    """
    Apply the mortality improvement formula for one (age, duration) cell.

    attained_age        = issue_age + duration - 1
    years_of_improvement = (issue_year + duration - 1) - improvement_base_year
    final_rate          = base_rate * (1 - scale) ^ years_of_improvement
    """
    attained_age        = issue_age + duration - 1
    years_of_improvement = (issue_year + duration - 1) - IMPROVEMENT_BASE_YEAR

    base_rate = base_dict.get(attained_age, 0.0)
    if base_rate == 0.0:
        return 0.0

    scale = scale_dict.get(attained_age, DEFAULT_SCALE)
    return base_rate * ((1 - scale) ** years_of_improvement)


records = []

for gender, base_dict, scale_dict in [
    ("Male",   male_base,   male_scale),
    ("Female", female_base, female_scale),
]:
    for issue_age, duration in product(ISSUE_AGES, DURATIONS):
        rate = compute_improved_rate(base_dict, scale_dict, issue_age, duration, ISSUE_YEAR)
        records.append({
            "Rate ID":   f"{ISSUE_YEAR}IA",
            "Rate Type": "PM",
            "Age":       issue_age,
            "Gender":    gender,
            "Band":      1,
            "UW Class":  "S",
            "Duration":  duration,
            "Rate":      rate,
        })

output_df = pd.DataFrame(records)

# ── Step 4: Write Output ──────────────────────────────────────────────────────
with pd.ExcelWriter(OUTPUT_FILE, engine="openpyxl") as writer:
    output_df.to_excel(writer, sheet_name=OUTPUT_SHEET, index=False)

print(f"Done. {len(output_df):,} rows written to {OUTPUT_FILE} (sheet: {OUTPUT_SHEET})")
```

---

## Validation Spot-Checks

After running the script, verify a few cells manually:

1. **Direction check**: For a fixed issue age, rates should generally decrease as
   duration increases, because more years of improvement are applied. (Higher
   duration → larger `years_of_improvement` → more compounding → lower rate.)

2. **Magnitude check**: Rates for ages 40–60 should be in the range 0.001–0.010;
   rates for ages 80–100 should be noticeably higher (0.05–0.30 range is typical
   for annuity mortality tables).

3. **Year-2029 sanity**: `years_of_improvement` at duration 1 equals
   `(2029 + 1 - 1) - 2012 = 17`. For a 1% scale, the factor is
   `0.99 ^ 17 ≈ 0.843`. So 2029 rates should be roughly 84% of the 2012
   base for ages with a 1% improvement scale — that is a meaningful but
   plausible reduction.

4. **Attained-age boundary**: At issue age 120, duration 1, attained age = 120.
   Check that the base table has an entry for age 120; if not, the rate will be
   0.0 as expected.
