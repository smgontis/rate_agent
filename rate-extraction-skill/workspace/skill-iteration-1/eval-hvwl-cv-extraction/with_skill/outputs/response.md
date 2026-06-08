# Extracting Individual Rates from an HVWL CV Codes File

## What You Have

Your file is an **HVWL CV Codes** (High Value Whole Life Cash Value) rate file. Here is how the layout works:

- **`CLASS-BASE-SUB`** in the first column marks the start of each section.
- The row immediately below it contains the **product code** (like `2-14-1`) in column 0 and the **issue age** in column 1.
- A **`DURATIONS`** row follows, whose columns are duration range headers like `1 - 10`, `11 X 20`, `21 - 30`, etc.
- Below the DURATIONS row are up to 10 **data rows**, each holding the actual rates for those duration ranges.
- Each section may also have **NFO DUR** and **NFO AMT** columns (columns 11 and 12) on the first data row.

The trick is that each rate cell doesn't correspond to a single duration -- the column tells you the *starting* duration of a range, and the row's position within the data block tells you the offset. So:

```
duration = range_start + (row_number_within_block - 1)
attained_age = issue_age + duration
```

For example, if the column header is `11 X 20` (starting duration = 11) and you are on the 3rd data row in the block, the duration is `11 + 2 = 13`.

## How to Extract the Rates

The approach:

1. Scan the first column to find every row where the value is `CLASS-BASE-SUB` -- each one marks a new section.
2. For each section, read the product code and issue age from the next row.
3. Find the `DURATIONS` row and parse the range headers to get starting durations.
4. Walk through the data rows below DURATIONS, and for each cell, compute the individual duration and attained age.
5. Collect everything into a flat table with one row per rate.

## Complete Python Script

```python
import pandas as pd
import re
import sys


def parse_duration_start(label):
    """
    Extract the starting duration number from a duration range label.
    Examples:
        '1 - 10'  -> 1
        '11 X 20' -> 11
        '21 - 30' -> 21
    """
    s = str(label).strip()

    # Try space-dash-space split first
    if ' - ' in s:
        return int(s.split(' - ')[0].strip())

    # Try space-X-space (case insensitive)
    if re.search(r'\sX\s', s, re.IGNORECASE):
        return int(re.split(r'\sX\s', s, flags=re.IGNORECASE)[0].strip())

    # Try bare dash
    if '-' in s:
        return int(s.split('-')[0].strip())

    # Fallback: extract first number
    m = re.search(r'\d+', s)
    if m:
        return int(m.group())

    return None


def extract_hvwl_cv(filepath):
    """
    Extract individual rates from an HVWL CV Codes CSV file.

    Parameters
    ----------
    filepath : str
        Path to the CSV file.

    Returns
    -------
    pd.DataFrame
        Flat table with columns:
        Issue_Age, Attained_Age, Duration, Rate, Gender, Segment,
        Product_Code, CLASS-BASE-SUB, NFO DUR, NFO AMT
    """
    # Read the raw CSV with no header -- we'll parse structure ourselves
    df = pd.read_csv(filepath, header=None, dtype=str)

    # Identify key rows by looking at the first column
    col0 = df.iloc[:, 0].astype(str).str.strip()
    class_rows = col0[col0 == 'CLASS-BASE-SUB'].index.tolist()
    duration_rows = col0[col0 == 'DURATIONS'].index.tolist()

    records = []

    for class_idx in class_rows:
        # --- Read section metadata ---
        # Product code row is CLASS-BASE-SUB + 1
        prod_row_idx = class_idx + 1
        if prod_row_idx >= len(df):
            continue

        product_code = str(df.iloc[prod_row_idx, 0]).strip()

        # Validate product code pattern (e.g., 2-14-1)
        if not re.match(r'\d+-\d+-\d+', product_code):
            continue

        # Issue age is in column 1 of the product code row
        try:
            issue_age = int(float(str(df.iloc[prod_row_idx, 1]).strip()))
        except (ValueError, TypeError):
            continue

        # CLASS-BASE-SUB value (the full content of that header row)
        class_base_sub = str(df.iloc[class_idx, 0]).strip()

        # --- Find the DURATIONS row for this section ---
        dur_idx = None
        for d in duration_rows:
            if d > class_idx:
                dur_idx = d
                break
        if dur_idx is None:
            continue

        # --- Parse duration range headers (starting from column 1) ---
        duration_starts = []
        for col_pos in range(1, len(df.columns)):
            cell = str(df.iloc[dur_idx, col_pos]).strip()
            if cell in ('', 'nan', 'NFO DUR', 'NFO AMT'):
                continue
            start = parse_duration_start(cell)
            if start is not None:
                duration_starts.append((col_pos, start))

        # --- Identify NFO DUR and NFO AMT column positions ---
        nfo_dur_col = None
        nfo_amt_col = None
        for col_pos in range(1, len(df.columns)):
            cell = str(df.iloc[dur_idx, col_pos]).strip().upper()
            if cell == 'NFO DUR':
                nfo_dur_col = col_pos
            elif cell == 'NFO AMT':
                nfo_amt_col = col_pos

        # --- Read data rows (up to 10 rows after DURATIONS) ---
        # Determine where the section ends: at the next CLASS-BASE-SUB row,
        # or after 10 data rows, whichever comes first.
        next_class_rows = [c for c in class_rows if c > dur_idx]
        section_end = next_class_rows[0] if next_class_rows else len(df)
        max_data_rows = min(10, section_end - dur_idx - 1)

        # Read NFO values from the first data row
        nfo_dur = None
        nfo_amt = None
        first_data_idx = dur_idx + 1
        if first_data_idx < len(df):
            if nfo_dur_col is not None:
                val = str(df.iloc[first_data_idx, nfo_dur_col]).strip()
                if val not in ('', 'nan'):
                    nfo_dur = val
            if nfo_amt_col is not None:
                val = str(df.iloc[first_data_idx, nfo_amt_col]).strip()
                if val not in ('', 'nan'):
                    nfo_amt = val

        for row_offset in range(max_data_rows):
            data_row_idx = dur_idx + 1 + row_offset
            if data_row_idx >= len(df):
                break

            row_number = row_offset + 1  # 1-based

            for col_pos, range_start in duration_starts:
                cell_val = str(df.iloc[data_row_idx, col_pos]).strip()

                # Skip empty / NaN cells
                if cell_val in ('', 'nan', 'N/A'):
                    continue

                # Clean the rate value
                try:
                    rate = float(cell_val.replace(',', '').replace('%', ''))
                except ValueError:
                    continue

                duration = range_start + (row_number - 1)
                attained_age = issue_age + duration

                records.append({
                    'Issue_Age': issue_age,
                    'Attained_Age': attained_age,
                    'Duration': duration,
                    'Rate': rate,
                    'Gender': 'M',
                    'Segment': 'S',
                    'Product_Code': product_code,
                    'CLASS-BASE-SUB': class_base_sub,
                    'NFO DUR': nfo_dur,
                    'NFO AMT': nfo_amt,
                })

    result = pd.DataFrame(records)
    return result


# --- Main execution ---
if __name__ == '__main__':
    input_file = sys.argv[1] if len(sys.argv) > 1 else 'input.csv'
    output_file = sys.argv[2] if len(sys.argv) > 2 else 'output.csv'

    print(f"Reading: {input_file}")
    output_df = extract_hvwl_cv(input_file)
    output_df.to_csv(output_file, index=False)
    print(f"Wrote {len(output_df)} rows to: {output_file}")
    print(output_df.head(20).to_string(index=False))
```

## How to Run It

```bash
python extract_hvwl.py your_file.csv output.csv
```

Or if you want to use it interactively in a notebook:

```python
df = extract_hvwl_cv("your_file.csv")
df.head(20)
```

## What the Output Looks Like

Each row in the output represents a single rate at a specific issue age, duration, and attained age:

| Issue_Age | Attained_Age | Duration | Rate   | Gender | Segment | Product_Code | CLASS-BASE-SUB | NFO DUR | NFO AMT |
|-----------|-------------|----------|--------|--------|---------|-------------|----------------|---------|---------|
| 45        | 46          | 1        | 0.0012 | M      | S       | 2-14-1       | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 47          | 2        | 0.0013 | M      | S       | 2-14-1       | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 48          | 3        | 0.0014 | M      | S       | 2-14-1       | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 56          | 11       | 0.0089 | M      | S       | 2-14-1       | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 57          | 12       | 0.0091 | M      | S       | 2-14-1       | CLASS-BASE-SUB | 5       | 1000    |
| 45        | 58          | 13       | 0.0093 | M      | S       | 2-14-1       | CLASS-BASE-SUB | 5       | 1000    |

## Key Details to Keep in Mind

1. **Duration calculation**: Within each data block, the first row maps to the starting duration of each range, the second row maps to starting duration + 1, and so on. This is why row position within the block matters.

2. **Product code validation**: Only rows where column 0 matches the `\d+-\d+-\d+` pattern (like `2-14-1`) are treated as valid sections. Anything else is skipped.

3. **The `X` separator**: Some duration headers use `X` instead of `-` (e.g., `11 X 20`). The parser handles both.

4. **NFO DUR and NFO AMT**: These are read once from the first data row of each section and applied to all records in that section.

5. **Gender and Segment**: For HVWL CV files, Gender is always `M` (Male) and Segment is always `S` (Standard) -- these are hardcoded per the format specification.

6. **Multiple sections**: The script processes all sections in the file automatically. Each `CLASS-BASE-SUB` marker starts a new section, potentially with a different issue age or product code.
