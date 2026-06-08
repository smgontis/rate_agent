# CFO A100 Rate Extraction — Transformation Script and Rules

## Format Identification

Your file matches the **CFO A100** format. The detection signal is the column headers:
`PLAN`, `AGE`, `MALE`, `FEMALE` (case insensitive).

This is the simplest of the four CFO sub-formats. Rates are given directly for
Male and Female — no discount columns, no band splits. The transformation is a
straightforward unpivot (melt) from wide to long format.

---

## Output Schema

The target format has these columns:

```
Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate
```

| Column    | What goes here                                                    |
|-----------|-------------------------------------------------------------------|
| Rate ID   | User-defined. Ask the user before assigning — never invent one.  |
| Rate Type | Segment code (e.g., PR, DB, DV). Ask the user — never hardcode. |
| Gender    | `M` (Male) or `F` (Female)                                       |
| Band      | `0` — A100 has no band dimension; default is 0                   |
| UW Class  | `S` — A100 has no discount columns; all rows are Standard        |
| Age       | Age from the AGE column                                          |
| Rate      | Numeric rate value, rounded to 4 decimal places                  |

> **Important:** Before running this script, you must supply two values:
> - **Rate ID** — the identifier for this rate set (e.g., an agent code + ratefile code)
> - **Rate Type** — the segment code that identifies what these rates are used for
>
> These cannot be derived from the file. If you don't have them yet, ask the
> person who owns the rate file.

---

## Transformation Rules

1. **Unpivot (melt) the gender columns.** Each input row becomes two output rows:
   one for MALE and one for FEMALE.

2. **Map gender to single-letter code.**
   - `MALE` column → Gender = `M`
   - `FEMALE` column → Gender = `F`

3. **Set Band = 0.** A100 does not segment by face amount band.

4. **Set UW Class = `S` (Standard).** A100 does not have discount columns for
   Non-smoker, Preferred, or Tobacco — all rates are Standard class.

5. **Drop invalid rows.** Remove any row where Rate is null, NaN, or <= 0.

6. **Round Rate to 4 decimal places.**

7. **Assign Rate ID and Rate Type** from the values the user provides (not from
   the file).

---

## Python Script

```python
import pandas as pd

# -----------------------------------------------------------------------
# USER-SUPPLIED VALUES — fill these in before running
# -----------------------------------------------------------------------
RATE_ID = "REPLACE_WITH_YOUR_RATE_ID"       # e.g., "B0805IB07B"
RATE_TYPE = "REPLACE_WITH_YOUR_RATE_TYPE"   # e.g., "PR"
INPUT_FILE = "your_a100_rates.xlsx"
OUTPUT_FILE = "a100_rates_standardized.csv"
# -----------------------------------------------------------------------


def transform_a100(input_file: str, rate_id: str, rate_type: str) -> pd.DataFrame:
    """
    Transform a CFO A100 rate file (PLAN / AGE / MALE / FEMALE columns)
    into the standard Rate ID / Rate Type / Gender / Band / UW Class / Age / Rate format.
    """
    # --- 1. Read the file ---
    df = pd.read_excel(input_file)

    # --- 2. Normalize column names (strip whitespace, uppercase) ---
    df.columns = df.columns.str.strip().str.upper()

    # Validate expected columns are present
    required = {"PLAN", "AGE", "MALE", "FEMALE"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(
            f"Expected columns not found: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    # --- 3. Keep only the columns we need ---
    df = df[["PLAN", "AGE", "MALE", "FEMALE"]].copy()

    # --- 4. Convert rate columns to numeric (coerce errors to NaN) ---
    df["MALE"] = pd.to_numeric(df["MALE"], errors="coerce")
    df["FEMALE"] = pd.to_numeric(df["FEMALE"], errors="coerce")
    df["AGE"] = pd.to_numeric(df["AGE"], errors="coerce")

    # --- 5. Melt (unpivot) MALE and FEMALE into separate rows ---
    melted = df.melt(
        id_vars=["PLAN", "AGE"],
        value_vars=["MALE", "FEMALE"],
        var_name="GENDER_RAW",
        value_name="RATE"
    )

    # --- 6. Map gender column names to single-letter codes ---
    melted["Gender"] = melted["GENDER_RAW"].map({"MALE": "M", "FEMALE": "F"})

    # --- 7. Drop rows where Rate is null or <= 0 ---
    melted = melted.dropna(subset=["RATE", "AGE"])
    melted = melted[melted["RATE"] > 0].copy()

    # --- 8. Round Rate to 4 decimal places ---
    melted["RATE"] = melted["RATE"].round(4)

    # --- 9. Build the standard output columns ---
    output = pd.DataFrame({
        "Rate ID":    rate_id,
        "Rate Type":  rate_type,
        "Gender":     melted["Gender"],
        "Band":       0,
        "UW Class":   "S",
        "Age":        melted["AGE"].astype(int),
        "Rate":       melted["RATE"],
    })

    # --- 10. Sort for readability ---
    output = output.sort_values(["Age", "Gender"]).reset_index(drop=True)

    return output


if __name__ == "__main__":
    result = transform_a100(INPUT_FILE, RATE_ID, RATE_TYPE)
    result.to_csv(OUTPUT_FILE, index=False)
    print(f"Done. {len(result)} rows written to {OUTPUT_FILE}")
    print("\nSample output (first 10 rows):")
    print(result.head(10).to_string(index=False))
```

---

## Example

Given this input:

| PLAN | AGE | MALE   | FEMALE |
|------|-----|--------|--------|
| A100 | 40  | 0.0010 | 0.0009 |
| A100 | 41  | 0.0011 | 0.0010 |

With `Rate ID = "A100"` and `Rate Type = "PR"`, the output is:

| Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate   |
|---------|-----------|--------|------|----------|-----|--------|
| A100    | PR        | F      | 0    | S        | 40  | 0.0009 |
| A100    | PR        | M      | 0    | S        | 40  | 0.0010 |
| A100    | PR        | F      | 0    | S        | 41  | 0.0010 |
| A100    | PR        | M      | 0    | S        | 41  | 0.0011 |

---

## Validation Checklist

After running the script, spot-check these things:

- [ ] Row count = (number of input rows with valid data) x 2 (one per gender)
- [ ] No Rate values <= 0 or null in output
- [ ] Gender column contains only `M` and `F`
- [ ] Band column is all `0`
- [ ] UW Class column is all `S`
- [ ] Age values are integers and fall in an expected range (e.g., 18–99)
- [ ] Rate values are in a plausible range (typically 0.0001 to 5.0 for mortality rates)
- [ ] Rate ID and Rate Type match what the user specified

---

## Why Band = 0 and UW Class = S?

The A100 format does not carry face amount band information or discount columns.
This means:

- **Band = 0** signals "no band segmentation" — the same rate applies regardless
  of policy face amount.
- **UW Class = S** (Standard) is the only available class because there are no
  `NS-DISC` or `PFD-DISC` columns to calculate Non-smoker, Preferred, or Tobacco
  rates. If you have a separate discount file for this plan, those discounts would
  be applied in a subsequent step, not in this transformation.

If your system requires a different Band default (e.g., Band 1 instead of 0),
change `"Band": 0` to `"Band": 1` in the script.
