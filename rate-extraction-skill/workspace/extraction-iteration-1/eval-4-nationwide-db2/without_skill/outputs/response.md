# Nationwide Premium Rate Extraction — Plan Code 170

## Overview

The goal is to extract rates for plan code 170 (Male and Female, all age bands) from a Nationwide premium rate Excel file containing sheets `GROSS_PREM` and `C_GROSS_PRM`. The GP_PLAN keys are:

- **Male (plan 170):** `76001707`
- **Female (plan 170):** `76001708`

---

## Proposed Approach

### Step 1 — Understand the Sheet Structure

Before writing a robust extraction, we need to confirm the column layout of both sheets:

- `GROSS_PREM` — likely the primary rate table (gross premium rates per band).
- `C_GROSS_PRM` — likely a companion or composite table (could be cumulative, composite, or a cross-reference table).

Both sheets are expected to share a common key column (e.g., `GP_PLAN` or similar) that links to the plan code and gender combination.

### Step 2 — Filter by GP_PLAN Key

Filter rows where the plan key equals `76001707` (Male) or `76001708` (Female). This isolates all rows for plan code 170 regardless of gender.

### Step 3 — Capture All Bands

Once filtered, retain all age/band rows for each gender. Bands are typically encoded as separate rows (age banding) or columns (band ranges). The script will handle both patterns.

### Step 4 — Tag with Rate ID and Rate Type

Once you provide the Rate ID and Rate Type, the script will append those as additional columns to the output, making the result ready for database load or further processing.

### Step 5 — Output

Write the extracted records to a clean output CSV (or Excel), one row per band per gender, with all relevant columns preserved.

---

## Agreed Approach Summary

| Item | Value |
|---|---|
| Source sheets | `GROSS_PREM`, `C_GROSS_PRM` |
| Filter key column | `GP_PLAN` (or equivalent — confirm column name) |
| Male key | `76001707` |
| Female key | `76001708` |
| Output | CSV per sheet, or combined with a `source_sheet` tag |
| Rate ID | To be provided by you |
| Rate Type | To be provided by you |

---

## Extraction Script

```python
"""
nationwide_plan170_extract.py
--------------------------------
Extracts plan code 170 (Male + Female) rates from a Nationwide
premium rate Excel file. Sheets: GROSS_PREM and C_GROSS_PRM.

Usage:
    python nationwide_plan170_extract.py \
        --input  "path/to/nationwide_rates.xlsx" \
        --output "path/to/output_plan170.csv" \
        --rate_id    <RATE_ID_VALUE> \
        --rate_type  <RATE_TYPE_VALUE>

Requires: pandas, openpyxl
    pip install pandas openpyxl
"""

import argparse
import sys
import pandas as pd


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SHEETS = ["GROSS_PREM", "C_GROSS_PRM"]

# GP_PLAN values for plan code 170
PLAN_KEYS = {
    76001707: "Male",
    76001708: "Female",
}

# Column name that holds the GP_PLAN key — adjust if the actual column
# name in the file differs (e.g., "GP_PLAN", "GPPLAN", "Plan_Key", etc.)
GP_PLAN_COL = "GP_PLAN"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_sheet(filepath: str, sheet_name: str) -> pd.DataFrame:
    """Load a single sheet from the Excel file."""
    try:
        df = pd.read_excel(filepath, sheet_name=sheet_name, engine="openpyxl")
        print(f"  Loaded sheet '{sheet_name}': {len(df):,} rows x {len(df.columns)} cols")
        return df
    except Exception as exc:
        print(f"  ERROR loading sheet '{sheet_name}': {exc}", file=sys.stderr)
        return pd.DataFrame()


def find_gpplan_column(df: pd.DataFrame, hint: str = GP_PLAN_COL) -> str | None:
    """
    Try to locate the GP_PLAN column. Checks for an exact match first,
    then a case-insensitive match, then a partial match.
    Returns the actual column name if found, else None.
    """
    # Exact match
    if hint in df.columns:
        return hint

    # Case-insensitive
    lower_map = {c.lower(): c for c in df.columns}
    if hint.lower() in lower_map:
        return lower_map[hint.lower()]

    # Partial match (e.g., "GP_PLAN" inside "X_GP_PLAN_ID")
    candidates = [c for c in df.columns if hint.lower() in c.lower()]
    if len(candidates) == 1:
        print(f"  INFO: Using '{candidates[0]}' as the GP_PLAN column (partial match).")
        return candidates[0]
    if len(candidates) > 1:
        print(f"  WARNING: Multiple partial matches for '{hint}': {candidates}. "
              f"Using first: '{candidates[0]}'.")
        return candidates[0]

    return None


def extract_plan170(df: pd.DataFrame, sheet_name: str,
                    rate_id, rate_type) -> pd.DataFrame:
    """
    Filter the dataframe to plan 170 rows and enrich with metadata.
    """
    if df.empty:
        return pd.DataFrame()

    gp_col = find_gpplan_column(df)
    if gp_col is None:
        print(f"  ERROR: Could not find GP_PLAN column in sheet '{sheet_name}'.",
              file=sys.stderr)
        print(f"  Available columns: {list(df.columns)}", file=sys.stderr)
        return pd.DataFrame()

    # Coerce to numeric for a clean comparison (handles strings like "76001707")
    df[gp_col] = pd.to_numeric(df[gp_col], errors="coerce")

    # Filter to plan 170 keys
    mask = df[gp_col].isin(PLAN_KEYS.keys())
    result = df[mask].copy()

    if result.empty:
        print(f"  WARNING: No rows found for plan 170 keys in sheet '{sheet_name}'.")
        return pd.DataFrame()

    # Add descriptive columns
    result.insert(0, "SOURCE_SHEET", sheet_name)
    result.insert(1, "GENDER", result[gp_col].map(PLAN_KEYS))
    result.insert(2, "RATE_ID", rate_id)
    result.insert(3, "RATE_TYPE", rate_type)

    print(f"  Extracted {len(result):,} rows from '{sheet_name}' "
          f"(Male: {(result['GENDER']=='Male').sum()}, "
          f"Female: {(result['GENDER']=='Female').sum()})")
    return result


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Extract Nationwide plan 170 rates from GROSS_PREM / C_GROSS_PRM sheets."
    )
    parser.add_argument("--input",     required=True,  help="Path to the Nationwide Excel file")
    parser.add_argument("--output",    required=True,  help="Path for the output CSV")
    parser.add_argument("--rate_id",   required=False, default="TBD",
                        help="Rate ID to tag on all extracted rows")
    parser.add_argument("--rate_type", required=False, default="TBD",
                        help="Rate Type to tag on all extracted rows")
    args = parser.parse_args()

    print(f"\nNationwide Plan 170 Extraction")
    print(f"  Input  : {args.input}")
    print(f"  Output : {args.output}")
    print(f"  Rate ID    : {args.rate_id}")
    print(f"  Rate Type  : {args.rate_type}")
    print()

    all_results = []

    for sheet in SHEETS:
        print(f"Processing sheet: {sheet}")
        df = load_sheet(args.input, sheet)
        extracted = extract_plan170(df, sheet, args.rate_id, args.rate_type)
        if not extracted.empty:
            all_results.append(extracted)
        print()

    if not all_results:
        print("No data extracted. Check GP_PLAN column name and key values.", file=sys.stderr)
        sys.exit(1)

    combined = pd.concat(all_results, ignore_index=True)
    combined.to_csv(args.output, index=False)
    print(f"Done. {len(combined):,} total rows written to: {args.output}")


if __name__ == "__main__":
    main()
```

---

## How to Run

```bash
# Install dependencies (once)
pip install pandas openpyxl

# Run the extraction — Rate ID and Rate Type supplied as arguments
python nationwide_plan170_extract.py \
    --input  "C:/path/to/Nationwide_Rates.xlsx" \
    --output "C:/path/to/plan170_extracted.csv" \
    --rate_id    "YOUR_RATE_ID" \
    --rate_type  "YOUR_RATE_TYPE"
```

---

## What the Script Does

1. **Loads** both `GROSS_PREM` and `C_GROSS_PRM` sheets from the provided Excel file.
2. **Auto-detects** the GP_PLAN column — handles exact, case-insensitive, and partial name matches so minor column naming variations do not break the run.
3. **Filters** to rows where `GP_PLAN` is `76001707` (Male) or `76001708` (Female).
4. **Enriches** each row with:
   - `SOURCE_SHEET` — which sheet the row came from
   - `GENDER` — derived from the GP_PLAN key
   - `RATE_ID` — passed in at runtime
   - `RATE_TYPE` — passed in at runtime
5. **Writes** a single combined CSV with all bands for both genders from both sheets.

---

## Things to Confirm Before Running

| Item | Question |
|---|---|
| Column name | Is the key column literally named `GP_PLAN`? If it differs (e.g., `GPPLAN`, `GP_PLAN_ID`), either pass it in or the auto-detect logic will find it. |
| Key data type | Are the GP_PLAN values numeric integers or text strings? The script coerces to numeric to be safe. |
| Band encoding | Are bands in separate rows (one row per band) or as separate columns per row? Current script preserves all columns — no band reshaping is applied. If you need bands pivoted/unpivoted, let me know. |
| Both sheets needed | Should both `GROSS_PREM` and `C_GROSS_PRM` feed the same output, or should they remain as separate files? |
| Rate ID / Rate Type | Please provide these — they will be appended as-is to every output row. |

---

*Awaiting your Rate ID and Rate Type to finalize and confirm the script is ready to run.*
