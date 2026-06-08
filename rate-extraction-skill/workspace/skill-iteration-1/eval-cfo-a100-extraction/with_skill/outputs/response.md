# CFO A100 Rate Extraction: Explanation and Script

## Format Identification

Your file has columns **PLAN, AGE, MALE, FEMALE** -- this is a **CFO A100** format, the simplest of the CFO rate file family. In this layout, rates are given directly per plan, age, and gender, with no discount calculations required.

### Raw Layout Example

```
PLAN  | AGE | MALE    | FEMALE
A100  | 40  | 0.0010  | 0.0009
A100  | 41  | 0.0011  | 0.0010
```

## Target Output Format

The standard output schema for all CFO formats is:

```
Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate
```

## Transformation Rules

Here are the specific rules for converting CFO A100 data into the standard format:

1. **Unpivot (melt) the gender columns.** The raw file has `MALE` and `FEMALE` as separate columns. Each row in the source becomes two rows in the output -- one for Male and one for Female.

2. **Set Gender** to `"Male"` or `"Female"` based on which column the rate came from.

3. **Set Rate ID** to the value in the `PLAN` column (e.g., `"A100"`).

4. **Set Rate Type** to `"issue_age"` for all rows. This is a constant for all CFO formats.

5. **Set Band** to `0` for all rows. A100 does not use premium bands.

6. **Set UW Class** to `"S"` (Standard) for all rows. A100 provides a single rate per gender/age with no discount tiers, so all rates are treated as Standard.

7. **Drop rows** where the Rate is less than or equal to 0 or is null/missing.

8. **Round Rate** to 4 decimal places.

### Column Mapping Summary

| Output Column | Source / Rule |
|---------------|---------------|
| `Rate ID` | Value from `PLAN` column |
| `Rate Type` | Always `"issue_age"` |
| `Gender` | `"Male"` from MALE column, `"Female"` from FEMALE column |
| `Band` | Always `0` |
| `UW Class` | Always `"S"` |
| `Age` | Value from `AGE` column |
| `Rate` | Value from `MALE` or `FEMALE` column, rounded to 4 decimals |

## Python Script

```python
import pandas as pd
import sys
import os

def extract_cfo_a100(input_file, output_file=None):
    """
    Convert a CFO A100 rate file (PLAN, AGE, MALE, FEMALE)
    into the standard format (Rate ID, Rate Type, Gender, Band, UW Class, Age, Rate).

    Parameters
    ----------
    input_file : str
        Path to the input .xlsx file with columns PLAN, AGE, MALE, FEMALE.
    output_file : str, optional
        Path to save the output CSV. If not provided, saves alongside the input
        file with '_standardized.csv' suffix.

    Returns
    -------
    pd.DataFrame
        The standardized rate table.
    """

    # -------------------------------------------------------------------------
    # 1. Read the Excel file
    # -------------------------------------------------------------------------
    df = pd.read_excel(input_file)

    # Normalize column names to uppercase for case-insensitive matching
    df.columns = df.columns.str.strip().str.upper()

    # Validate that the required columns exist
    required_cols = {"PLAN", "AGE", "MALE", "FEMALE"}
    if not required_cols.issubset(set(df.columns)):
        missing = required_cols - set(df.columns)
        raise ValueError(
            f"Input file is missing required columns: {missing}. "
            f"Found columns: {list(df.columns)}"
        )

    # -------------------------------------------------------------------------
    # 2. Clean rate values
    # -------------------------------------------------------------------------
    # Convert MALE and FEMALE columns to numeric, coercing errors to NaN
    for col in ["MALE", "FEMALE"]:
        # Handle string values: strip %, commas, whitespace
        if df[col].dtype == object:
            df[col] = (
                df[col]
                .astype(str)
                .str.strip()
                .str.replace("%", "", regex=False)
                .str.replace(",", "", regex=False)
                .replace({"N/A": None, "nan": None, "": None})
            )
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Ensure AGE is numeric
    df["AGE"] = pd.to_numeric(df["AGE"], errors="coerce")

    # Drop rows where AGE is missing
    df = df.dropna(subset=["AGE"])

    # -------------------------------------------------------------------------
    # 3. Unpivot (melt) MALE and FEMALE into rows
    # -------------------------------------------------------------------------
    melted = df.melt(
        id_vars=["PLAN", "AGE"],
        value_vars=["MALE", "FEMALE"],
        var_name="Gender_Raw",
        value_name="Rate",
    )

    # -------------------------------------------------------------------------
    # 4. Map gender values
    # -------------------------------------------------------------------------
    melted["Gender"] = melted["Gender_Raw"].map({"MALE": "Male", "FEMALE": "Female"})

    # -------------------------------------------------------------------------
    # 5. Assign fixed columns
    # -------------------------------------------------------------------------
    melted["Rate ID"] = melted["PLAN"].astype(str)
    melted["Rate Type"] = "issue_age"
    melted["Band"] = 0
    melted["UW Class"] = "S"
    melted["Age"] = melted["AGE"].astype(int)

    # -------------------------------------------------------------------------
    # 6. Round rates to 4 decimal places
    # -------------------------------------------------------------------------
    melted["Rate"] = melted["Rate"].round(4)

    # -------------------------------------------------------------------------
    # 7. Drop rows where Rate <= 0 or Rate is null
    # -------------------------------------------------------------------------
    melted = melted.dropna(subset=["Rate"])
    melted = melted[melted["Rate"] > 0]

    # -------------------------------------------------------------------------
    # 8. Select and order the output columns
    # -------------------------------------------------------------------------
    output = melted[["Rate ID", "Rate Type", "Gender", "Band", "UW Class", "Age", "Rate"]].copy()
    output = output.sort_values(by=["Rate ID", "Gender", "Age"]).reset_index(drop=True)

    # -------------------------------------------------------------------------
    # 9. Save the output
    # -------------------------------------------------------------------------
    if output_file is None:
        base, _ = os.path.splitext(input_file)
        output_file = base + "_standardized.csv"

    output.to_csv(output_file, index=False)
    print(f"Standardized output saved to: {output_file}")
    print(f"Total rows: {len(output)}")
    print(f"\nFirst 10 rows:")
    print(output.head(10).to_string(index=False))

    return output


# -------------------------------------------------------------------------
# Run from command line
# -------------------------------------------------------------------------
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python cfo_a100_extraction.py <input_file.xlsx> [output_file.csv]")
        sys.exit(1)

    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None

    extract_cfo_a100(input_path, output_path)
```

## How to Use

1. **Install dependencies** (if not already installed):
   ```bash
   pip install pandas openpyxl
   ```

2. **Run the script from the command line:**
   ```bash
   python cfo_a100_extraction.py your_rates_file.xlsx
   ```
   This produces `your_rates_file_standardized.csv` in the same directory.

3. **Or specify a custom output path:**
   ```bash
   python cfo_a100_extraction.py your_rates_file.xlsx output_rates.csv
   ```

4. **Or use it as a library in your own code:**
   ```python
   from cfo_a100_extraction import extract_cfo_a100

   df = extract_cfo_a100("your_rates_file.xlsx", "output.csv")
   ```

## Example Walkthrough

Given this input:

| PLAN | AGE | MALE   | FEMALE |
|------|-----|--------|--------|
| A100 | 40  | 0.0010 | 0.0009 |
| A100 | 41  | 0.0011 | 0.0010 |
| A100 | 42  | 0.0013 | 0.0011 |

The script produces:

| Rate ID | Rate Type | Gender | Band | UW Class | Age | Rate   |
|---------|-----------|--------|------|----------|-----|--------|
| A100    | issue_age | Female | 0    | S        | 40  | 0.0009 |
| A100    | issue_age | Female | 0    | S        | 41  | 0.0010 |
| A100    | issue_age | Female | 0    | S        | 42  | 0.0011 |
| A100    | issue_age | Male   | 0    | S        | 40  | 0.0010 |
| A100    | issue_age | Male   | 0    | S        | 41  | 0.0011 |
| A100    | issue_age | Male   | 0    | S        | 42  | 0.0013 |

Notice that:
- Each input row becomes **two** output rows (one Male, one Female).
- The output is sorted by Rate ID, then Gender, then Age.
- Band is always `0` and UW Class is always `"S"` for A100.
- Rate Type is always `"issue_age"`.
- The Rate ID comes directly from the PLAN column value.

## Validation Checklist

After running the script, verify:
- [ ] Row count = 2 x (number of input rows with valid rates). Some rows may be excluded if both MALE and FEMALE values are missing or zero.
- [ ] All rates are > 0 and rounded to 4 decimal places.
- [ ] Ages are reasonable for insurance (typically 0-120).
- [ ] Rate ID matches the plan codes from your source file.
- [ ] No duplicate rows exist for the same (Rate ID, Gender, Age) combination.
