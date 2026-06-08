# Converting A100 Plan Rates to Standard Rate Format

## Overview

The source XLSX file has a wide/columnar layout with one row per age and separate columns for male and female rates. The target format is a normalized, long-format table where each row represents one unique combination of rate attributes.

---

## Source Format (Input)

| PLAN | AGE | MALE | FEMALE |
|------|-----|------|--------|
| A100 | 18  | 12.50 | 14.30 |
| A100 | 19  | 12.75 | 14.60 |
| ...  | ... | ...  | ...   |

- One row per age band
- Gender is encoded as column headers (MALE / FEMALE)
- PLAN column holds the plan identifier (A100)

---

## Target Format (Output)

| Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate |
|---------|-----------|--------|------|----------|-----|------|
| ...     | ...       | Male   | ...  | Standard | 18  | 12.50 |
| ...     | ...       | Female | ...  | Standard | 18  | 14.30 |
| ...     | ...       | Male   | ...  | Standard | 19  | 12.75 |
| ...     | ...       | Female | ...  | Standard | 19  | 14.60 |

- One row per (Gender, Age) combination
- Gender is a value in its own column, not a column header
- Rate ID is a generated unique identifier per row

---

## Transformation Rules

| Target Column | Rule |
|---------------|------|
| **Rate ID**   | Generated as a sequential integer (1, 2, 3, ...) or a composite key such as `A100-M-18`, `A100-F-18`. Choose whichever convention your downstream system expects. |
| **Rate Type** | Derived from the PLAN column. For A100 plans this is typically `"Age Banded"` (rates vary by individual age, not by age band ranges). Use `"Age Banded"` unless a lookup table maps plan codes to different rate types. |
| **Gender**    | Unpivot / melt the MALE column to `"Male"` and the FEMALE column to `"Female"`. |
| **Band**      | For true age-banded plans, Band is typically left blank or set to `"N/A"`, or set to the age itself (e.g., `"18"`). If the carrier groups ages into bands (e.g., 18-24), this column would hold the band label. For A100 with individual ages, use the age value or `"N/A"`. |
| **UW Class**  | A100 is a standard/non-tobacco plan. Default to `"Standard"` unless the source data distinguishes tobacco/non-tobacco or other underwriting classes. |
| **Age**       | Taken directly from the AGE column. |
| **Rate**      | The numeric rate value from the MALE or FEMALE column depending on the gender row being generated. |

---

## Python Script

```python
"""
convert_a100_rates.py

Converts an A100 plan rate XLSX file from wide format (PLAN, AGE, MALE, FEMALE)
to the standard long format (Rate ID, Rate Type, Gender, Band, UW Class, Age, Rate).

Requirements:
    pip install pandas openpyxl
"""

import pandas as pd


def convert_a100_rates(
    input_path: str,
    output_path: str,
    rate_type: str = "Age Banded",
    uw_class: str = "Standard",
    sheet_name: int | str = 0,
) -> pd.DataFrame:
    """
    Parameters
    ----------
    input_path  : Path to the source XLSX file.
    output_path : Path where the converted CSV will be saved.
    rate_type   : Value to populate the Rate Type column (default: "Age Banded").
    uw_class    : Value to populate the UW Class column (default: "Standard").
    sheet_name  : Sheet name or index to read from the XLSX (default: first sheet).

    Returns
    -------
    DataFrame in the target format (also saved to output_path as CSV).
    """

    # ------------------------------------------------------------------
    # 1. Read source data
    # ------------------------------------------------------------------
    df = pd.read_excel(input_path, sheet_name=sheet_name)

    # Normalize column names: strip whitespace, uppercase
    df.columns = df.columns.str.strip().str.upper()

    # Validate required columns exist
    required_cols = {"PLAN", "AGE", "MALE", "FEMALE"}
    missing = required_cols - set(df.columns)
    if missing:
        raise ValueError(f"Source file is missing required columns: {missing}")

    # ------------------------------------------------------------------
    # 2. Unpivot (melt) MALE and FEMALE into a single Gender + Rate pair
    # ------------------------------------------------------------------
    df_melted = df.melt(
        id_vars=["PLAN", "AGE"],
        value_vars=["MALE", "FEMALE"],
        var_name="GENDER_RAW",
        value_name="RATE",
    )

    # ------------------------------------------------------------------
    # 3. Map source values to target column values
    # ------------------------------------------------------------------
    gender_map = {"MALE": "Male", "FEMALE": "Female"}
    df_melted["Gender"] = df_melted["GENDER_RAW"].map(gender_map)

    # Rate Type: fixed value for A100 (age-banded individual rates)
    df_melted["Rate Type"] = rate_type

    # Band: for age-banded plans with individual ages, Band = Age
    # (change this to a range lookup if the plan uses band ranges instead)
    df_melted["Band"] = df_melted["AGE"].astype(str)

    # UW Class: standard non-tobacco for A100
    df_melted["UW Class"] = uw_class

    # ------------------------------------------------------------------
    # 4. Sort by Age, then Gender (Male before Female)
    # ------------------------------------------------------------------
    gender_order = {"Male": 0, "Female": 1}
    df_melted["_gender_sort"] = df_melted["Gender"].map(gender_order)
    df_melted.sort_values(["AGE", "_gender_sort"], inplace=True)
    df_melted.drop(columns=["_gender_sort"], inplace=True)
    df_melted.reset_index(drop=True, inplace=True)

    # ------------------------------------------------------------------
    # 5. Generate Rate ID
    # ------------------------------------------------------------------
    # Option A: Sequential integer
    df_melted["Rate ID"] = df_melted.index + 1

    # Option B (uncomment to use composite key instead):
    # plan_code = df_melted["PLAN"].str.upper()
    # gender_code = df_melted["Gender"].str[0].str.upper()  # M or F
    # df_melted["Rate ID"] = (
    #     plan_code + "-" + gender_code + "-" + df_melted["AGE"].astype(str)
    # )

    # ------------------------------------------------------------------
    # 6. Select and rename final columns in target order
    # ------------------------------------------------------------------
    result = df_melted.rename(columns={"AGE": "Age", "RATE": "Rate"})[
        ["Rate ID", "Rate Type", "Gender", "Band", "UW Class", "Age", "Rate"]
    ]

    # ------------------------------------------------------------------
    # 7. Save to CSV
    # ------------------------------------------------------------------
    result.to_csv(output_path, index=False)
    print(f"Saved {len(result)} rows to: {output_path}")

    return result


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------
if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Convert A100 plan rates from wide XLSX to standard long-format CSV."
    )
    parser.add_argument("input", help="Path to the source XLSX file")
    parser.add_argument("output", help="Path for the output CSV file")
    parser.add_argument(
        "--rate-type",
        default="Age Banded",
        help='Value for the Rate Type column (default: "Age Banded")',
    )
    parser.add_argument(
        "--uw-class",
        default="Standard",
        help='Value for the UW Class column (default: "Standard")',
    )
    parser.add_argument(
        "--sheet",
        default=0,
        help="Sheet name or index to read (default: 0 = first sheet)",
    )
    args = parser.parse_args()

    convert_a100_rates(
        input_path=args.input,
        output_path=args.output,
        rate_type=args.rate_type,
        uw_class=args.uw_class,
        sheet_name=args.sheet,
    )
```

---

## How to Run

### Install dependencies (once)
```bash
pip install pandas openpyxl
```

### Basic usage
```bash
python convert_a100_rates.py a100_rates.xlsx a100_rates_converted.csv
```

### Override Rate Type or UW Class
```bash
python convert_a100_rates.py a100_rates.xlsx out.csv \
  --rate-type "Age Banded" \
  --uw-class "Non-Tobacco"
```

### Read from a specific sheet by name
```bash
python convert_a100_rates.py a100_rates.xlsx out.csv --sheet "Rates"
```

---

## Step-by-Step Walkthrough of the Script

1. **Read the XLSX** — `pd.read_excel` loads the file. Column names are normalized to uppercase to handle any casing inconsistencies in the source file.

2. **Validate columns** — The script checks that PLAN, AGE, MALE, and FEMALE all exist and raises a clear error if any are missing.

3. **Melt (unpivot)** — `pd.DataFrame.melt` is the core transformation. It converts the two gender columns into two rows per age. The `id_vars` (PLAN, AGE) stay fixed on each row, and the `value_vars` (MALE, FEMALE) become a new `GENDER_RAW` column with the corresponding rate in a `RATE` column.

4. **Map gender labels** — `"MALE"` becomes `"Male"` and `"FEMALE"` becomes `"Female"` to match the target format's capitalization convention.

5. **Populate fixed columns** — `Rate Type`, `Band`, and `UW Class` are assigned constant or derived values using the rules in the table above.

6. **Sort** — Rows are sorted by Age ascending, with Male before Female within each age. This makes the output predictable and easy to inspect.

7. **Generate Rate ID** — A simple sequential integer starting at 1. An alternative composite key option (`A100-M-18`, etc.) is included as a commented-out block for cases where a human-readable or stable key is preferred.

8. **Reorder columns** — The final DataFrame is sliced to exactly the seven target columns in the required order.

9. **Save to CSV** — The result is written as a CSV file ready for import into the rating system.

---

## Expected Output Sample

Given this input:

| PLAN | AGE | MALE  | FEMALE |
|------|-----|-------|--------|
| A100 | 18  | 12.50 | 14.30  |
| A100 | 19  | 12.75 | 14.60  |

The script produces:

| Rate ID | Rate Type  | Gender | Band | UW Class | Age | Rate  |
|---------|------------|--------|------|----------|-----|-------|
| 1       | Age Banded | Male   | 18   | Standard | 18  | 12.50 |
| 2       | Age Banded | Female | 18   | Standard | 18  | 14.30 |
| 3       | Age Banded | Male   | 19   | Standard | 19  | 12.75 |
| 4       | Age Banded | Female | 19   | Standard | 19  | 14.60 |

---

## Key Decisions to Confirm Before Running

| Decision | Default Used | When to Change |
|----------|-------------|----------------|
| Rate Type value | `"Age Banded"` | If the carrier uses a different label (e.g., `"Individual Age"`, `"Attained Age"`) |
| Band value | Same as Age | If the plan uses age band ranges (e.g., 18-24) instead of individual ages, replace with a band range lookup |
| UW Class value | `"Standard"` | If the source data includes separate tobacco/non-tobacco rates, split into two runs with the appropriate class label |
| Rate ID format | Sequential integer | If a composite key or carrier-specific ID format is required |
| Output format | CSV | Change `to_csv` to `to_excel` if the downstream system requires XLSX |
