# Pathways BD Deal Code Roadmap — Structure Walkthrough and Extraction Code

## 1. Understanding the File Structure

### Sheets
The workbook contains four sheets:

| Sheet Name  | Description                          |
|-------------|--------------------------------------|
| BBDINC07    | BD Inc, 7-year, non-CM variant       |
| BBDINCM07   | BD Inc, 7-year, CM variant           |
| BBDINC10    | BD Inc, 10-year, non-CM variant      |
| BBDINCM10   | BD Inc, 10-year, CM variant          |

### Row 0 — Agent Codes
Row 0 (the first row, index 0 when using `header=None`) is a header row containing **agent codes** spread across the columns. These codes identify the specific agent/deal configurations. The layout is horizontal — each agent code occupies one or more columns.

### Commission Option Blocks (A, B, C, D)
Each sheet contains **four commission option blocks**, labeled A, B, C, and D. Each block has two sub-sections:

- **FYP** — First Year Premium commission rates
- **TY2P** — Trail Year 2+ Premium commission rates

The blocks are stacked vertically down the sheet. A typical vertical layout within one sheet looks like:

```
Row 0:        [blank] | AgentCode1 | AgentCode2 | AgentCode3 | ...
...
Option A header row
  FYP row(s)
  TY2P row(s)
...
Option B header row
  FYP row(s)
  TY2P row(s)
...
Option C header row
  FYP row(s)
  TY2P row(s)
...
Option D header row
  FYP row(s)
  TY2P row(s)
```

Each data cell at the intersection of (Option Block + Sub-section) x Agent Code contains a **Ratefile value** (the Rate ID for that combination).

### Target Flat Table Schema
Each extracted row should have:

| Column       | Description                                              |
|--------------|----------------------------------------------------------|
| Sheet        | Sheet name (e.g., BBDINC07)                              |
| AgentCode    | Agent code from row 0                                    |
| Option       | Commission option label (A, B, C, D)                     |
| SubSection   | FYP or TY2P                                              |
| Rate_ID      | The Ratefile cell value                                  |
| Rate_Type    | Always "CM"                                              |

---

## 2. Key Assumptions Before Coding

Before running the extraction, confirm these details by inspecting the raw sheet:

1. **How are option blocks delimited?** — Usually by a label cell in column 0 (or a merged cell) containing text like "Option A", "A", or "Commission Schedule A". You need to identify the exact label text.
2. **How are FYP and TY2P rows labeled?** — Typically column 0 of those rows contains "FYP" or "TY2P" as a string identifier.
3. **Do agent codes repeat across columns?** — Some layouts use merged cells so one agent code spans multiple columns. `openpyxl` or `pandas` with `header=None` will expose merged-cell values as NaN in all but the first cell; you must forward-fill.
4. **Are there blank rows between blocks?** — You need to handle or skip blank/separator rows.

---

## 3. Inspection Script — Run This First

Run this to understand the raw layout before writing the extraction logic:

```python
import pandas as pd

FILE = "Pathways BD Deal Code Roadmap.xlsx"
SHEETS = ["BBDINC07", "BBDINCM07", "BBDINC10", "BBDINCM10"]

for sheet in SHEETS:
    print(f"\n{'='*60}")
    print(f"SHEET: {sheet}")
    df = pd.read_excel(FILE, sheet_name=sheet, header=None)
    print(f"Shape: {df.shape}")
    print("\n--- First 30 rows, first 10 columns ---")
    print(df.iloc[:30, :10].to_string())
```

This will show you exactly which rows contain option labels, FYP/TY2P markers, and how agent codes are arranged.

---

## 4. Full Extraction Script

This script is written to handle the most common layout pattern. **You will need to adjust `OPTION_LABELS` and `SUBSECTION_LABELS` to match the exact text found in your sheet after running the inspection above.**

```python
import pandas as pd
import numpy as np

# ── Configuration ────────────────────────────────────────────────────────────

FILE = "Pathways BD Deal Code Roadmap.xlsx"
SHEETS = ["BBDINC07", "BBDINCM07", "BBDINC10", "BBDINCM10"]
RATE_TYPE = "CM"

# Adjust these to match the exact label strings found in column 0 of your sheet
OPTION_LABELS = {
    "A": ["Option A", "A", "Commission A"],   # add all possible variants
    "B": ["Option B", "B", "Commission B"],
    "C": ["Option C", "C", "Commission C"],
    "D": ["Option D", "D", "Commission D"],
}

SUBSECTION_LABELS = {
    "FYP":  ["FYP", "1st Year", "First Year"],
    "TY2P": ["TY2P", "Trail Year 2+", "TY2+", "Renewal"],
}

# ── Helpers ──────────────────────────────────────────────────────────────────

def normalize(val):
    """Convert a cell value to a stripped string, or empty string if null."""
    if pd.isna(val):
        return ""
    return str(val).strip()

def match_label(val, label_dict):
    """Return the canonical key if val matches any label variant, else None."""
    v = normalize(val).upper()
    for key, variants in label_dict.items():
        for variant in variants:
            if variant.upper() == v:
                return key
    return None

def extract_agent_codes(row0):
    """
    Extract agent codes from row 0.
    Forward-fills NaN to handle merged cells.
    Returns a dict of {col_index: agent_code_string}.
    Skips the first column (row label column).
    """
    codes = {}
    last_code = None
    for col_idx, val in enumerate(row0):
        if col_idx == 0:
            continue  # skip the row-label column
        v = normalize(val)
        if v:
            last_code = v
        if last_code:
            codes[col_idx] = last_code
    return codes

# ── Main Extraction ──────────────────────────────────────────────────────────

def extract_sheet(df, sheet_name):
    """
    Parse a single sheet and return a list of flat row dicts.
    """
    records = []

    # Step 1: Get agent codes from row 0
    agent_codes = extract_agent_codes(df.iloc[0])

    if not agent_codes:
        print(f"  WARNING: No agent codes found in row 0 of {sheet_name}")
        return records

    # Step 2: Walk rows 1..end to find option blocks and subsection rows
    current_option = None
    current_subsection = None

    for row_idx in range(1, len(df)):
        row = df.iloc[row_idx]
        col0_val = normalize(row.iloc[0])

        # Check if this row is an option block header
        opt = match_label(col0_val, OPTION_LABELS)
        if opt:
            current_option = opt
            current_subsection = None  # reset subsection on new option block
            continue

        # Check if this row is a subsection header (FYP or TY2P)
        sub = match_label(col0_val, SUBSECTION_LABELS)
        if sub:
            current_subsection = sub
            # This row itself may contain data values — fall through below
            # OR the data may be on the next row(s). Inspect your sheet to decide.
            # For now, treat this row as a data row if current_option is set.

        # If we are inside a known option + subsection, extract data values
        if current_option and current_subsection:
            for col_idx, agent_code in agent_codes.items():
                if col_idx >= len(row):
                    continue
                cell_val = normalize(row.iloc[col_idx])
                if cell_val == "":
                    continue  # skip blank cells

                records.append({
                    "Sheet":      sheet_name,
                    "AgentCode":  agent_code,
                    "Option":     current_option,
                    "SubSection": current_subsection,
                    "Rate_ID":    cell_val,
                    "Rate_Type":  RATE_TYPE,
                })

    return records

# ── Run Over All Sheets ──────────────────────────────────────────────────────

def run_extraction(file_path):
    all_records = []

    for sheet in SHEETS:
        print(f"Processing sheet: {sheet}")
        try:
            df = pd.read_excel(file_path, sheet_name=sheet, header=None)
        except Exception as e:
            print(f"  ERROR reading {sheet}: {e}")
            continue

        records = extract_sheet(df, sheet)
        print(f"  Extracted {len(records)} rows from {sheet}")
        all_records.extend(records)

    result_df = pd.DataFrame(all_records, columns=[
        "Sheet", "AgentCode", "Option", "SubSection", "Rate_ID", "Rate_Type"
    ])

    return result_df

# ── Entry Point ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    output_file = "pathways_commission_flat.csv"
    df_out = run_extraction(FILE)
    print(f"\nTotal rows extracted: {len(df_out)}")
    print(df_out.head(20).to_string())
    df_out.to_csv(output_file, index=False)
    print(f"\nSaved to: {output_file}")
```

---

## 5. Handling Merged Cells with openpyxl (Alternative Approach)

If `pandas` is not forward-filling merged cells correctly (a common issue), use `openpyxl` directly to unmerge before parsing:

```python
import openpyxl
import pandas as pd

def load_unmerged(file_path, sheet_name):
    """Load a sheet and expand merged cell values before converting to DataFrame."""
    wb = openpyxl.load_workbook(file_path, data_only=True)
    ws = wb[sheet_name]

    # Expand merged cells — fill all cells in the merged range with top-left value
    for merged_range in list(ws.merged_cells.ranges):
        min_row = merged_range.min_row
        min_col = merged_range.min_col
        top_left_value = ws.cell(min_row, min_col).value
        ws.unmerge_cells(str(merged_range))
        for row in ws.iter_rows(
            min_row=min_row, max_row=merged_range.max_row,
            min_col=min_col, max_col=merged_range.max_col
        ):
            for cell in row:
                cell.value = top_left_value

    # Convert to DataFrame
    data = ws.values
    df = pd.DataFrame(data)
    return df
```

Replace the `pd.read_excel(...)` call in `run_extraction` with `load_unmerged(file_path, sheet)`.

---

## 6. Validation Checks

After extraction, run these checks to confirm correctness:

```python
# Check all four sheets are represented
print(df_out["Sheet"].value_counts())

# Check all four options are present per sheet
print(df_out.groupby(["Sheet", "Option"]).size().unstack(fill_value=0))

# Check both subsections per option
print(df_out.groupby(["Option", "SubSection"]).size().unstack(fill_value=0))

# Check Rate_Type is always CM
assert (df_out["Rate_Type"] == "CM").all(), "Rate_Type mismatch found!"

# Sample of agent codes
print(df_out["AgentCode"].unique())

# Check for any blank Rate_IDs that slipped through
blank_rates = df_out[df_out["Rate_ID"] == ""]
print(f"Blank Rate_IDs: {len(blank_rates)}")
```

---

## 7. Common Pitfalls and Fixes

| Problem | Cause | Fix |
|---|---|---|
| Agent codes show as NaN | Merged cells not expanded | Use `openpyxl` unmerge approach |
| Option blocks not detected | Label text doesn't match | Print col0 values and update `OPTION_LABELS` |
| FYP/TY2P rows not detected | Label text doesn't match | Print col0 values and update `SUBSECTION_LABELS` |
| Same value repeated for all agents | Forward-fill overfilling | Inspect raw row 0 and limit forward-fill scope |
| Missing data for one sheet | Sheet name typo | Confirm exact sheet names with `pd.ExcelFile(FILE).sheet_names` |
| Subsection resets on wrong rows | Blank rows treated as new block | Add logic to skip fully-blank rows before checking labels |

---

## 8. Step-by-Step Process Summary

1. Run the inspection script to see raw layout of all four sheets.
2. Identify exact text used for option block labels (A/B/C/D) in column 0.
3. Identify exact text used for FYP and TY2P sub-section labels in column 0.
4. Confirm whether agent codes in row 0 use merged cells.
5. Update `OPTION_LABELS` and `SUBSECTION_LABELS` in the extraction script.
6. If merged cells are present, switch to the `openpyxl` unmerge loader.
7. Run the extraction script and check the output CSV.
8. Run the validation checks to confirm all sheets, options, and sub-sections are represented.
9. The output CSV has `Rate_Type = CM` for every row, and `Rate_ID` is the Ratefile cell value.
