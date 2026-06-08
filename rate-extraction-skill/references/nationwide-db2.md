# Nationwide DB2 Premium Rate Format

Nationwide shares premium rate files as large DB2 extracts. The source Excel
workbook has two data sheets (`GROSS_PREM` and `C_GROSS_PRM`) plus a `Context`
sheet that documents plan code assignments, and a `Get Rate Record` sheet with
the business logic for applying discounts.

## Detection

Columns `GP_PLAN`, `GP_AGE`, `GP_BAND`, `GP_BASIC_PREM` are present **and**
the column `FULLPLAN` is absent. (If `FULLPLAN` is present it is the CFO DB2 old
format — see `cfo-formats.md`.)

## Which Sheet to Use

| Sheet | Plan codes (digits 5–7 of GP_PLAN) | Row count |
|-------|-------------------------------------|-----------|
| `GROSS_PREM` | 181, 188, 197, 198, 199, 981, 989, 997, 998, 999 | ~10,000 |
| `C_GROSS_PRM` | All others (074, 076, 170–180, 186–187, 307–320, 380–381, 970–975, …) | ~128,000 |

When extracting a specific plan code, check the `Context` sheet first to confirm
which sheet holds it, then filter accordingly.

## GP_PLAN Key Structure

`GP_PLAN` is an 8-digit integer. Decode it positionally:

| Digit(s) | Position | Meaning | Example value |
|----------|----------|---------|---------------|
| 1 | 1 | Mortality Code | `7` |
| 2 | 2 | Interest Code | `6` |
| 3 | 3 | EBS Code | `0` = basic plan, `1` = Employee Series 1, `3` = Employee Series 3 |
| 4 | 4 | Plan Qualification | `0` |
| 5–7 | 5–7 | Basic Plan Code | `170`, `975`, etc. |
| 8 | 8 | Gender | `7` = Male, `8` = Female, `4` = Unisex Male, `5` = Unisex Female |

**Example:** `GP_PLAN = 76001707`
- Mortality=7, Interest=6, EBS=0, PlanQual=0, BasicPlan=170, Gender=7 (Male)

To build a GP_PLAN filter for a given plan and gender:
```python
# plan_code = "170", gender_digit = "7" (Male) or "8" (Female)
gp_plan_prefix = f"7600{plan_code}"        # e.g. "7600170"
gp_plan_male   = int(gp_plan_prefix + "7") # 76001707
gp_plan_female = int(gp_plan_prefix + "8") # 76001708
```

Adjust the leading digits (Mortality, Interest, EBS, PlanQual) if a different
mortality table or interest code applies — the `Context` sheet documents this.

## Key Columns

| Column | Meaning |
|--------|---------|
| `GP_PLAN` | 8-digit composite plan key (see above) |
| `GP_AGE` | Age of insured (0–99) |
| `GP_BAND` | Face amount band — 1=$0–$100K, 2=$100K–$250K, 3=$250K–$999K, 4=$1M+. Band 0 may appear as a catch-all; default is Band 1. |
| `GP_BASIC_PREM` | Base premium rate — used directly for Standard (S) UW class |
| `GP_PFD_DISC` | Preferred discount (subtracted from base for Preferred) |
| `GP_NS_DISC` | Non-smoker discount |
| `GP_NS_STD_DISC` | Standard non-smoker discount (present in `C_GROSS_PRM` only) |

Rider columns (`GP_SPCL_A` through `GP_SPCL_K`, `GP_ADB`, `GP_GPO_NO_W`,
`GP_GPO_W`, `GP_WAIVER`) are supplemental benefit rates. Extract them only if
the user specifically requests rider rates.

## UW Class Calculation

```
S (Standard)           = GP_BASIC_PREM
N (Non-Smoker)         = GP_BASIC_PREM - GP_NS_DISC
P (Preferred Non-Smkr) = GP_BASIC_PREM - GP_PFD_DISC
T (Preferred Smoker)   = GP_BASIC_PREM  (same as Standard)
```

Clip all calculated rates to a minimum of 0 (no negative values).
Drop rows where `GP_BASIC_PREM <= 0`.

## Output Schema

```
Rate ID | Rate Type | Age | Band | Gender | UW Class | Rate
```

| Field | Value |
|-------|-------|
| `Rate ID` | User-defined — always ask the user what Rate ID to assign. Never construct it automatically. |
| `Rate Type` | `"issue_age"` |
| `Age` | `GP_AGE` |
| `Band` | `GP_BAND` (1=$0–$100K, 2=$100K–$250K, 3=$250K–$999K, 4=$1M+) |
| `Gender` | `"Male"` (digit 7 or 4) / `"Female"` (digit 8 or 5) |
| `UW Class` | `S`, `N`, `P`, or `T` |
| `Rate` | Calculated rate, rounded to 4 decimal places |

Source metadata to add:
- `source_file` — original filename
- `source_sheet` — `GROSS_PREM` or `C_GROSS_PRM`

## Extraction Steps

1. Open the workbook. Read the `Context` sheet to confirm which data sheet
   holds the plan code being extracted.
2. Load the relevant data sheet (`GROSS_PREM` or `C_GROSS_PRM`) with pandas.
3. Build the target `GP_PLAN` values for Male and Female using the key formula above.
4. Filter the DataFrame: `df = df[df['GP_PLAN'].isin([gp_plan_male, gp_plan_female])]`
5. If multiple bands are needed, no further filtering — all GP_BAND values are kept.
6. Decode gender from the last digit of `GP_PLAN` (7/4 → Male, 8/5 → Female).
7. For each row compute S, N, P, T rates using the formulas above.
8. Melt the 4 UW class rates into separate rows.
9. Set Rate ID, add metadata columns, round rates to 4 decimal places.
10. Drop rows where Rate <= 0.

## Sample Python Skeleton

```python
import pandas as pd

def extract_nw_db2(file_path, plan_code, rate_id, mort_code="7", int_code="6",
                   ebs_code="0", plan_qual="0", sheet=None):
    # rate_id must be supplied by the caller — never constructed automatically
    xl = pd.ExcelFile(file_path)
    if sheet is None:
        # default to C_GROSS_PRM; caller should specify after checking Context
        sheet = "C_GROSS_PRM"

    df = xl.parse(sheet)
    df.columns = df.columns.str.strip()

    # Build GP_PLAN keys
    prefix = f"{mort_code}{int_code}{ebs_code}{plan_qual}{plan_code}"
    gp_male   = int(prefix + "7")
    gp_female = int(prefix + "8")
    gp_uni_m  = int(prefix + "4")
    gp_uni_f  = int(prefix + "5")
    target_plans = {gp_male: "Male", gp_female: "Female",
                    gp_uni_m: "Male", gp_uni_f: "Female"}

    df = df[df["GP_PLAN"].isin(target_plans)].copy()
    df["Gender"] = df["GP_PLAN"].map(target_plans)

    # Ensure discount columns exist (GROSS_PREM may lack GP_NS_STD_DISC)
    for col in ["GP_PFD_DISC", "GP_NS_DISC"]:
        if col not in df.columns:
            df[col] = 0.0
    df[["GP_BASIC_PREM","GP_PFD_DISC","GP_NS_DISC"]] = \
        df[["GP_BASIC_PREM","GP_PFD_DISC","GP_NS_DISC"]].apply(pd.to_numeric, errors="coerce").fillna(0)

    rows = []
    for _, row in df.iterrows():
        base = row["GP_BASIC_PREM"]
        if base <= 0:
            continue
        rates = {
            "S": base,
            "N": max(base - row["GP_NS_DISC"], 0),
            "P": max(base - row["GP_PFD_DISC"], 0),
            "T": base,
        }
        for uw, rate in rates.items():
            rows.append({
                "Rate ID":   rate_id,
                "Rate Type": "issue_age",
                "Age":       int(row["GP_AGE"]),
                "Band":      int(row["GP_BAND"]),
                "Gender":    row["Gender"],
                "UW Class":  uw,
                "Rate":      round(rate, 4),
                "source_file":  file_path,
                "source_sheet": sheet,
            })

    return pd.DataFrame(rows)
```

## Edge Cases

- `GP_NS_STD_DISC` exists only in `C_GROSS_PRM`. If you need it, treat it as an
  additional discount tier — ask the user whether to apply it.
- `GP_VARIANT_1` can be `0` or `'G'` (group rates). If the user needs group vs.
  individual rates separated, filter on this column.
- `GP_SELECT_ULTIMATE_IND` = `'S'` means select-period rates. Most plans use
  ultimate rates (blank) — clarify with user if both are present.
- `GP_COMPANY` has two values in `C_GROSS_PRM`: `'PMLIC'` and `'PLACA'`. Filter
  by company if the user specifies one.
