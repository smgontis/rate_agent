# Extracting Individual Rates from an HVWL CV-Style CSV

## Understanding the Format

Your CSV follows a repeating **section block** pattern used in HVWL (High Value Whole Life) Cash Value rate tables. Each section represents a single **issue age** and **product code**, and contains:

1. **CLASS-BASE-SUB header row** -- a row where the first column literally says `CLASS-BASE-SUB`, with column headers for class info following it.
2. **Product code / metadata row** -- the very next row contains the product code (e.g., `2-14-1`) in column 0 and the **issue age** (e.g., `45`) in column 1.
3. **DURATIONS header row** -- a row where column 0 says `DURATIONS` and the remaining columns have duration range labels like `1 - 10`, `11 X 20`, `21 - 30`, etc. The last columns may be `NFO DUR` and `NFO AMT`.
4. **Data rows** -- up to 10 rows of rate values underneath the DURATIONS header. Each row corresponds to an offset within each duration range.

This pattern then repeats for the next issue age / product code.

### Visual Example

```
CLASS-BASE-SUB | AGE  | ...other headers...
2-14-1         | 45   | ...other metadata...
DURATIONS      | 1 - 10 | 11 X 20 | 21 - 30 | NFO DUR | NFO AMT
(label)        | 0.0012 | 0.0089  | 0.0145  | 5       | 1000
(label)        | 0.0013 | 0.0091  | 0.0148  |         |
(label)        | 0.0014 | 0.0093  | 0.0151  |         |
... (up to 10 data rows)

CLASS-BASE-SUB | AGE  | ...
2-14-1         | 46   | ...
DURATIONS      | 1 - 10 | 11 X 20 | ...
...
```

## How the Duration Ranges Map to Individual Durations

Each column header like `1 - 10` or `11 X 20` represents a **range** of durations. The key insight is:

- The **starting duration** is the first number in the range (e.g., `1` from `1 - 10`, `11` from `11 X 20`).
- Each **data row** within the section adds an offset: row 1 = offset 0, row 2 = offset 1, row 3 = offset 2, etc.
- So the actual duration for a cell = `range_start + (row_number - 1)`.

### Concrete Example

Given issue age = 45, duration ranges `1 - 10`, `11 X 20`, `21 - 30`:

| Data Row # | "1 - 10" column | "11 X 20" column | "21 - 30" column |
|-----------|-----------------|-------------------|-------------------|
| Row 1     | Duration=1, Rate=0.0012 | Duration=11, Rate=0.0089 | Duration=21, Rate=0.0145 |
| Row 2     | Duration=2, Rate=0.0013 | Duration=12, Rate=0.0091 | Duration=22, Rate=0.0148 |
| Row 3     | Duration=3, Rate=0.0014 | Duration=13, Rate=0.0093 | Duration=23, Rate=0.0151 |
| ...       | ... | ... | ... |
| Row 10    | Duration=10, Rate=... | Duration=20, Rate=... | Duration=30, Rate=... |

The **Attained Age** is simply: `Issue_Age + Duration` (e.g., 45 + 3 = 48).

## Parsing the Duration Range Headers

The duration range strings use inconsistent separators. Here is how to parse them:

- `"1 - 10"` -- split on ` - ` (space-dash-space), take the first part -> `1`
- `"11 X 20"` -- split on ` X ` (space-X-space, case-insensitive), take the first part -> `11`
- `"21-30"` or `"91 -100"` -- split on `-` with optional spaces, take the first part -> `21` or `91`
- Fallback: extract the first number using regex `\d+`

## Complete Python Code

```python
import pandas as pd
import numpy as np
import re


def parse_duration_start(duration_str: str) -> int:
    """
    Extract the starting duration number from a range string.
    
    Examples:
        "1 - 10"  -> 1
        "11 X 20" -> 11
        "21 - 30" -> 21
        "91 -100" -> 91
    """
    duration_str = str(duration_str).strip()
    
    # "1 - 10" style
    if ' - ' in duration_str:
        return int(duration_str.split(' - ')[0])
    
    # "11 X 20" style (case-insensitive)
    if ' X ' in duration_str.upper():
        parts = re.split(r'\s+[Xx]\s+', duration_str)
        return int(parts[0])
    
    # "21-30" or "91 -100" style (bare dash with optional spaces)
    if '-' in duration_str:
        parts = re.split(r'\s*-\s*', duration_str)
        return int(parts[0])
    
    # Fallback: grab the first number
    numbers = re.findall(r'\d+', duration_str)
    if numbers:
        return int(numbers[0])
    
    return 1  # last resort default


def extract_hvwl_cv_rates(csv_path: str) -> pd.DataFrame:
    """
    Extract individual rates from an HVWL CV-style CSV file.
    
    The CSV has repeating section blocks:
      - CLASS-BASE-SUB header row
      - Product code row (with issue age)
      - DURATIONS row (with range headers)
      - Up to 10 data rows with rates
    
    Args:
        csv_path: Path to the input CSV file.
    
    Returns:
        A DataFrame with one row per (Issue_Age, Duration, Rate) combination.
    """
    # Read the CSV with no header (raw)
    df = pd.read_csv(csv_path, header=None)
    
    # Convert first column to trimmed strings for scanning
    first_col = df.iloc[:, 0].astype(str).str.strip()
    
    # Find all CLASS-BASE-SUB and DURATIONS row indices
    class_base_indices = first_col[first_col == 'CLASS-BASE-SUB'].index.tolist()
    durations_indices = first_col[first_col == 'DURATIONS'].index.tolist()
    
    product_pattern = re.compile(r'^\d+-\d+-\d+$')
    all_records = []
    
    for class_idx in class_base_indices:
        # --- Read the CLASS-BASE-SUB row ---
        class_base_sub_row = df.iloc[class_idx].values.tolist()
        class_base_sub_value = str(class_base_sub_row[0]).strip()
        
        # --- Read the product code / issue age row (next row) ---
        if class_idx + 1 >= len(df):
            continue
        
        product_row = df.iloc[class_idx + 1]
        product_code = str(product_row.iloc[0]).strip() if pd.notna(product_row.iloc[0]) else ""
        
        if not product_pattern.match(product_code):
            continue  # Not a valid product code row; skip this section
        
        issue_age = int(product_row.iloc[1])
        
        # --- Find the DURATIONS row for this section ---
        durations_idx = None
        for dur_idx in durations_indices:
            if dur_idx > class_idx:
                durations_idx = dur_idx
                break
        
        if durations_idx is None:
            continue
        
        # --- Parse duration range columns ---
        durations_row = df.iloc[durations_idx].values.tolist()
        duration_ranges = []   # list of (column_index, range_label, start_duration)
        
        for col_idx in range(1, len(durations_row)):
            cell = durations_row[col_idx]
            if pd.notna(cell):
                label = str(cell).strip()
                if label and label not in ('NFO DUR', 'NFO AMT', ''):
                    start_dur = parse_duration_start(label)
                    duration_ranges.append((col_idx, label, start_dur))
        
        # --- Read NFO DUR and NFO AMT from the first data row ---
        nfo_dur = ""
        nfo_amt = ""
        if durations_idx + 1 < len(df):
            first_data_row = df.iloc[durations_idx + 1].values.tolist()
            if len(first_data_row) > 11 and pd.notna(first_data_row[11]):
                nfo_dur = str(first_data_row[11]).strip()
            if len(first_data_row) > 12 and pd.notna(first_data_row[12]):
                nfo_amt = str(first_data_row[12]).strip()
        
        # --- Process up to 10 data rows after the DURATIONS header ---
        for row_offset in range(1, 11):
            data_row_idx = durations_idx + row_offset
            if data_row_idx >= len(df):
                break
            
            data_row = df.iloc[data_row_idx].values.tolist()
            
            # Stop if we hit an empty row or the next CLASS-BASE-SUB
            first_cell = str(data_row[0]).strip() if pd.notna(data_row[0]) else ""
            if first_cell == 'CLASS-BASE-SUB':
                break
            
            row_number = row_offset  # 1-based row within the data block
            
            for col_idx, range_label, start_dur in duration_ranges:
                if col_idx >= len(data_row):
                    continue
                
                rate_value = data_row[col_idx]
                if pd.isna(rate_value):
                    continue
                
                # Clean and convert to float
                rate_str = str(rate_value).replace(',', '').strip()
                if not rate_str:
                    continue
                
                try:
                    rate_float = float(rate_str)
                except (ValueError, TypeError):
                    continue
                
                duration = start_dur + (row_number - 1)
                attained_age = issue_age + duration
                
                all_records.append({
                    'Issue_Age': issue_age,
                    'Attained_Age': attained_age,
                    'Duration': duration,
                    'Rate': rate_float,
                    'Gender': 'M',
                    'Segment': 'S',
                    'Product_Code': product_code,
                    'CLASS-BASE-SUB': class_base_sub_value,
                    'NFO DUR': nfo_dur,
                    'NFO AMT': nfo_amt,
                })
    
    # Build the final DataFrame
    if not all_records:
        print("No rate records found. Check that the CSV matches the expected format.")
        return pd.DataFrame()
    
    result_df = pd.DataFrame(all_records)
    
    # Enforce column order
    column_order = [
        'Issue_Age', 'Attained_Age', 'Duration', 'Rate',
        'Gender', 'Segment', 'Product_Code', 'CLASS-BASE-SUB',
        'NFO DUR', 'NFO AMT'
    ]
    result_df = result_df[column_order]
    
    return result_df


# ─── Usage ──────────────────────────────────────────────────────────
if __name__ == "__main__":
    input_csv = "your_hvwl_cv_file.csv"   # <-- replace with your CSV path
    output_csv = "extracted_rates.csv"
    
    rates = extract_hvwl_cv_rates(input_csv)
    
    print(f"Extracted {len(rates)} individual rate records.")
    print(rates.head(20))
    
    rates.to_csv(output_csv, index=False)
    print(f"Saved to {output_csv}")
```

## Step-by-Step Explanation of What the Code Does

1. **Reads the CSV with no header** (`header=None`) so that every row is accessible by integer index. This is necessary because the file has no single header row -- it has repeating block structures.

2. **Scans the first column** to find every row that says `CLASS-BASE-SUB` and every row that says `DURATIONS`. These are the structural landmarks.

3. **For each CLASS-BASE-SUB row**, it:
   - Reads the next row to get the **product code** (e.g., `2-14-1`) and the **issue age** (e.g., `45`).
   - Validates the product code matches the `digit-digit-digit` pattern.
   - Finds the next `DURATIONS` row after this section start.

4. **Parses the DURATIONS header** to extract each duration range column and its starting duration number.

5. **Reads the NFO DUR and NFO AMT** values from columns 11 and 12 of the first data row.

6. **Iterates through up to 10 data rows** below the DURATIONS header:
   - For each data row and each duration range column, it calculates:
     - `duration = range_start + (row_number - 1)`
     - `attained_age = issue_age + duration`
   - Extracts the rate value from the cell, cleans it (strips commas), and converts to float.
   - Produces one output record per non-empty cell.

7. **Assembles all records** into a flat DataFrame with columns: `Issue_Age`, `Attained_Age`, `Duration`, `Rate`, `Gender`, `Segment`, `Product_Code`, `CLASS-BASE-SUB`, `NFO DUR`, `NFO AMT`.

## Key Gotchas

- **Duration range separators vary**: You may see ` - ` (space-dash-space), ` X ` (space-X-space), or just `-`. The `parse_duration_start` function handles all of these.
- **Up to 10 data rows per section**: Each section can have 1 to 10 rows of data beneath the DURATIONS header. Each row fills in the next duration within each range.
- **NFO DUR and NFO AMT**: These are metadata columns that appear only in the first data row of each section (columns 11 and 12). They apply to the entire section.
- **Gender and Segment are hardcoded**: In HVWL CV files, these are typically always `M` (Male) and `S` (Standard). Adjust if your file differs.
- **Empty cells are skipped**: If a cell in the rate grid is empty or NaN, no record is generated for that duration.

## Output Example

Running this on a file with issue age 45 and three duration range columns would produce something like:

| Issue_Age | Attained_Age | Duration | Rate   | Gender | Segment | Product_Code | CLASS-BASE-SUB | NFO DUR | NFO AMT |
|-----------|-------------|----------|--------|--------|---------|-------------|----------------|---------|---------|
| 45        | 46          | 1        | 0.0012 | M      | S       | 2-14-1      | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 56          | 11       | 0.0089 | M      | S       | 2-14-1      | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 66          | 21       | 0.0145 | M      | S       | 2-14-1      | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 47          | 2        | 0.0013 | M      | S       | 2-14-1      | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 57          | 12       | 0.0091 | M      | S       | 2-14-1      | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 67          | 22       | 0.0148 | M      | S       | 2-14-1      | CLASS-BASE-SUB | 5       | 1000    |
| ...       | ...         | ...      | ...    | ...    | ...     | ...         | ...            | ...     | ...     |
