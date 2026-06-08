# CFO A100 Rate Extraction: Rules and Script

## Overview

The A100 format is one of the simpler CFO rate file layouts. The source file is an Excel workbook (`.xlsx`) with four columns:

| PLAN | AGE | MALE | FEMALE |
|------|-----|------|--------|
| 123  | 18  | 16.82 | 16.31 |
| 123  | 19  | 17.216 | 16.676 |
| 456  | 18  | 18.45 | 17.92 |

The goal is to transform (unpivot) this into the standard **Rate Load File** format with seven columns:

| Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate |
|---------|-----------|--------|------|----------|-----|------|

---

## Transformation Rules

### 1. Unpivot Male/Female into separate rows
Each source row produces **two** output rows -- one for MALE and one for FEMALE. The rate value from the MALE column goes into one row, and the rate value from the FEMALE column goes into another.

### 2. Column Mapping

| Output Column | Rule |
|---------------|------|
| **Rate ID** | Set to the `PLAN` value (as a string, stripped of whitespace). This is the plan code identifier. |
| **Rate Type** | Always set to `"issue_age"`. A100 rates are issue-age-based rates (the rate is determined by the insured's age at policy issue). |
| **Gender** | Set to `"M"` for the Male rate row and `"F"` for the Female rate row. Derived from the first character of the melted column name, uppercased. |
| **Band** | Always set to `0`. A100 files do not have banding -- there is a single band for all rates. |
| **UW Class** | Always set to `"S"` (Standard). A100 files do not carry underwriting class discounts (unlike B100 and C100 which have S/N/P/T classes based on smoking and preferred status). |
| **Age** | Copied directly from the `AGE` column, cast to integer. |
| **Rate** | The numeric rate value from either the `MALE` or `FEMALE` column, rounded to 4 decimal places. |

### 3. Data Cleaning Rules
- **Drop rows where Rate <= 0**: Any row where the rate is zero or negative is excluded.
- **Drop rows with missing values**: Rows missing Plan, Age, or Rate are dropped.
- **Numeric coercion**: The MALE and FEMALE columns are coerced to numeric; non-numeric values become NaN and are dropped.
- **Column name normalization**: Column names are stripped of whitespace to handle minor formatting inconsistencies.
- **Rate rounding**: All rates are rounded to 4 decimal places.

### 4. Why A100 is Simpler than Other CFO Formats

- **B100** files have discount columns (Disc_S, Disc_N, Disc_P, Disc_T) that must be subtracted from base rates to compute four UW classes (Standard, Non-smoker, Preferred, and Tobacco/Preferred Non-smoker).
- **C100** files have gender-specific base rates plus `PFD-DISC-1` and `NS-DISC-1` discount columns, requiring cross-computation of four UW classes.
- **A100** files have no discount columns -- the MALE and FEMALE values are the final rates, always assigned UW Class = "S" and Band = 0.

---

## Example

**Input:**

| Plan | Age | Male   | Female |
|------|-----|--------|--------|
| 123  | 18  | 16.82  | 16.31  |
| 123  | 19  | 17.216 | 16.676 |

**Output:**

| Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate    |
|---------|-----------|--------|------|----------|-----|---------|
| 123     | issue_age | M      | 0    | S        | 18  | 16.82   |
| 123     | issue_age | M      | 0    | S        | 19  | 17.216  |
| 123     | issue_age | F      | 0    | S        | 18  | 16.31   |
| 123     | issue_age | F      | 0    | S        | 19  | 16.676  |

---

## Python Script

```python
"""
CFO A100 Rate Extraction Script
================================
Converts an A100-format Excel file (columns: PLAN, AGE, MALE, FEMALE)
into the standard Rate Load File format:
    Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate

Usage:
    python cfo_a100_extract.py input_file.xlsx output_file.csv

Requirements:
    pip install pandas openpyxl
"""

import pandas as pd
import sys
import os


def process_cfo_a100(input_path: str, output_path: str = None) -> pd.DataFrame:
    """
    Process a CFO A100 Excel file and convert to the standard rate format.

    Parameters
    ----------
    input_path : str
        Path to the input .xlsx file with columns: Plan, Age, Male, Female
    output_path : str, optional
        Path for the output CSV file. If None, derived from input filename.

    Returns
    -------
    pd.DataFrame
        The transformed DataFrame in standard rate format.
    """

    # ------------------------------------------------------------------
    # Step 1: Read the Excel file
    # ------------------------------------------------------------------
    df = pd.read_excel(input_path)

    # Normalize column names (strip whitespace, title-case for consistency)
    df.columns = df.columns.astype(str).str.strip()

    # Attempt to map columns case-insensitively
    col_map = {}
    for col in df.columns:
        upper = col.upper()
        if upper == 'PLAN':
            col_map[col] = 'Plan'
        elif upper == 'AGE':
            col_map[col] = 'Age'
        elif upper == 'MALE':
            col_map[col] = 'Male'
        elif upper == 'FEMALE':
            col_map[col] = 'Female'
    df.rename(columns=col_map, inplace=True)

    # Validate required columns
    required = {'Plan', 'Age', 'Male', 'Female'}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {missing}. Found: {list(df.columns)}")

    # ------------------------------------------------------------------
    # Step 2: Unpivot (melt) Male and Female into separate rows
    # ------------------------------------------------------------------
    melted_df = df.melt(
        id_vars=['Plan', 'Age'],
        value_vars=['Male', 'Female'],
        var_name='Gender',
        value_name='Rate'
    )

    # ------------------------------------------------------------------
    # Step 3: Clean and coerce data types
    # ------------------------------------------------------------------
    melted_df['Rate'] = pd.to_numeric(melted_df['Rate'], errors='coerce')

    # Drop rows with missing or non-positive rates
    melted_df = melted_df.dropna(subset=['Plan', 'Age', 'Rate'])
    melted_df = melted_df[melted_df['Rate'] > 0]

    # ------------------------------------------------------------------
    # Step 4: Build the standard output columns
    # ------------------------------------------------------------------
    # Rate ID = Plan code as string
    melted_df['Rate ID'] = melted_df['Plan'].astype(str).str.strip()

    # Rate Type is always "issue_age" for A100
    melted_df['Rate Type'] = 'issue_age'

    # Gender: take first character and uppercase -> "M" or "F"
    melted_df['Gender'] = melted_df['Gender'].str[0].str.upper()

    # Band: always 0 (A100 has no banding)
    melted_df['Band'] = 0

    # UW Class: always "S" (Standard; A100 has no discount-based classes)
    melted_df['UW Class'] = 'S'

    # Age: integer
    melted_df['Age'] = melted_df['Age'].astype(int)

    # Rate: rounded to 4 decimal places
    melted_df['Rate'] = melted_df['Rate'].round(4)

    # ------------------------------------------------------------------
    # Step 5: Select and order the output columns
    # ------------------------------------------------------------------
    output_columns = ['Rate ID', 'Rate Type', 'Gender', 'Band', 'UW Class', 'Age', 'Rate']
    result_df = melted_df[output_columns].copy()

    # Sort for consistent output
    result_df = result_df.sort_values(
        by=['Rate ID', 'Gender', 'Age']
    ).reset_index(drop=True)

    # ------------------------------------------------------------------
    # Step 6: Write to CSV
    # ------------------------------------------------------------------
    if output_path is None:
        base = os.path.splitext(input_path)[0]
        output_path = f"{base}_rate_load.csv"

    result_df.to_csv(output_path, index=False)

    print(f"Input records:  {len(df)}")
    print(f"Output records: {len(result_df)}")
    print(f"Output saved to: {output_path}")

    return result_df


# ------------------------------------------------------------------
# CLI entry point
# ------------------------------------------------------------------
if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python cfo_a100_extract.py <input.xlsx> [output.csv]")
        sys.exit(1)

    input_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None

    result = process_cfo_a100(input_file, output_file)
    print("\nFirst 10 rows of output:")
    print(result.head(10).to_string(index=False))
```

---

## How to Run

```bash
# Install dependencies (if not already installed)
pip install pandas openpyxl

# Run the script
python cfo_a100_extract.py path/to/your/A100_rates.xlsx

# Optionally specify output path
python cfo_a100_extract.py path/to/your/A100_rates.xlsx path/to/output.csv
```

The script will:
1. Read the XLSX file
2. Validate that PLAN, AGE, MALE, and FEMALE columns exist
3. Unpivot the male/female rates into separate rows
4. Apply the standard column mappings (Rate ID, Rate Type, Gender, Band, UW Class, Age, Rate)
5. Clean the data (drop nulls, drop zero/negative rates, round to 4 decimals)
6. Write the result to a CSV file

---

## Summary of Key A100 Rules

| Property        | A100 Value       | Notes                                       |
|-----------------|------------------|---------------------------------------------|
| Rate Type       | `issue_age`      | All A100 rates are issue-age based          |
| Band            | `0`              | No banding in A100                          |
| UW Class        | `S` (Standard)   | No smoking/preferred discounts in A100      |
| Gender values   | `M` / `F`        | Derived from Male/Female column names       |
| Rate ID         | Plan code        | Directly from the PLAN column               |
| Rate precision  | 4 decimal places | Rates are rounded to 4 decimals             |
| Zero-rate rows  | Excluded         | Only rows with Rate > 0 are kept            |
