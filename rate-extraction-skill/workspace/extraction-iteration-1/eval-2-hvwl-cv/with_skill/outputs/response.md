# HVWL CV Codes Rate Extraction

## What You're Looking At

Your file is an **HVWL CV Codes** rate file. The detection signal is clear: the first column contains `CLASS-BASE-SUB`. This is a known format for High Value Whole Life (HVWL) Cash Value (CV) rider rates.

The key characteristics that confirm this:
- First column has `CLASS-BASE-SUB` somewhere in the first 50 rows
- Product codes like `2-14-1` follow the `\d+-\d+-\d+` pattern
- Duration headers appear on a row labeled `DURATIONS` with range labels like `1 - 10` and `11 X 20`
- Each section block represents a distinct issue age

---

## How the File Is Structured

The file repeats the same block pattern for each issue age. Here is what each block looks like:

```
Row A:  CLASS-BASE-SUB | (column headers)
Row B:  2-14-1         | 45     | ...       <- product code + issue age
Row C:  DURATIONS      | 1 - 10 | 11 X 20  | 21 - 30 | ... | NFO DUR | NFO AMT
Row D:  (label)        | 0.0012 | 0.0089   | 0.0145  | ... | 5       | 1000
Row E:  (label)        | 0.0013 | 0.0091   | 0.0148  | ...
...     (up to 10 data rows)
```

Then the whole pattern repeats for the next issue age.

---

## How to Extract the Rates

### Step 1: Find Section Boundaries

Scan the entire first column (convert to strings). Every row where the value equals `"CLASS-BASE-SUB"` marks the start of a new section. Build a list of those row indices.

### Step 2: Read Section Metadata

For each `CLASS-BASE-SUB` row at index `N`:

- **Product code row** = row `N + 1`
  - Column 0 = product code (e.g., `"2-14-1"`) — validate with regex `\d+-\d+-\d+`; skip the section if it doesn't match
  - Column 1 = Issue Age (integer, e.g., `45`)
- **DURATIONS row** = the next row after `N` whose first column value is `"DURATIONS"`

### Step 3: Parse the Duration Columns

Read the DURATIONS row starting from column 1. Each cell contains a range label. Extract the **starting duration** (the first number):

| Label in file | Starting duration |
|---------------|-------------------|
| `1 - 10`      | 1                 |
| `11 X 20`     | 11                |
| `21 - 30`     | 21                |

Parsing rules (in order):
1. If the cell contains ` - ` (space-dash-space), split on that and take the first part
2. If the cell contains ` X ` (case-insensitive), split on that and take the first part
3. Fallback: extract the first integer with regex `\d+`

The last two columns of the DURATIONS row are `NFO DUR` and `NFO AMT` — these are metadata, not duration ranges.

### Step 4: Read NFO Values

From the **first data row** immediately after the DURATIONS header:
- Column 11 = NFO DUR value
- Column 12 = NFO AMT value

These are the same for all rows in the section — read them once and carry them forward.

### Step 5: Build Individual Rate Records

For each data row in the section (rows 1 through 10, 1-based), and for each duration range column:

```
duration     = range_start + (row_number - 1)
attained_age = issue_age + duration
rate         = cell value (strip commas, convert to float; skip if empty or NaN)
```

**Example**: Issue Age = 45, DURATIONS row has `1 - 10`, `11 X 20`, `21 - 30`, and you are on data row 3 (row_number = 3):

| Duration range | Start | Duration calc      | Duration | Attained Age | Rate   |
|----------------|-------|--------------------|----------|--------------|--------|
| `1 - 10`       | 1     | 1 + (3-1) = 3      | 3        | 48           | 0.0014 |
| `11 X 20`      | 11    | 11 + (3-1) = 13    | 13       | 58           | 0.0093 |
| `21 - 30`      | 21    | 21 + (3-1) = 23    | 23       | 68           | 0.0151 |

---

## Output Schema

Each extracted record has these columns:

| Column          | Description                                      | Example    |
|-----------------|--------------------------------------------------|------------|
| `Issue_Age`     | From the product code row (column 1)             | `45`       |
| `Attained_Age`  | `issue_age + duration`                           | `58`       |
| `Duration`      | `range_start + (row_number - 1)`                 | `13`       |
| `Rate`          | Cell value, cleaned (strip commas, to float)     | `0.0093`   |
| `Gender`        | Always `M` (hardcoded for this format)           | `M`        |
| `Segment`       | Always `S` (Standard, hardcoded)                 | `S`        |
| `Product_Code`  | From column 0 of the product code row            | `2-14-1`   |
| `CLASS-BASE-SUB`| The full value of the CLASS-BASE-SUB row         | (as-is)    |
| `NFO DUR`       | From column 11 of the first data row             | `5`        |
| `NFO AMT`       | From column 12 of the first data row             | `1000`     |

---

## Python Extraction Script

```python
import pandas as pd
import re

def parse_duration_start(label):
    """Extract the starting duration integer from a range label like '1 - 10' or '11 X 20'."""
    label = str(label).strip()
    # Try ' - ' separator first
    if ' - ' in label:
        part = label.split(' - ')[0].strip()
    # Try ' X ' separator (case-insensitive)
    elif re.search(r'\s+[Xx]\s+', label):
        part = re.split(r'\s+[Xx]\s+', label)[0].strip()
    else:
        part = label
    # Extract first integer
    m = re.search(r'\d+', part)
    return int(m.group()) if m else None

def extract_hvwl_rates(filepath):
    df = pd.read_csv(filepath, header=None, dtype=str)
    col0 = df.iloc[:, 0].fillna('').astype(str).str.strip()

    # Find all CLASS-BASE-SUB row indices
    section_starts = df.index[col0 == 'CLASS-BASE-SUB'].tolist()

    records = []

    for n in section_starts:
        # --- Read product code row (N+1) ---
        prod_row = df.iloc[n + 1]
        product_code = str(prod_row.iloc[0]).strip()
        if not re.fullmatch(r'\d+-\d+-\d+', product_code):
            continue  # not a valid product code row — skip
        try:
            issue_age = int(float(str(prod_row.iloc[1]).strip()))
        except (ValueError, IndexError):
            continue

        class_base_sub = str(df.iloc[n].iloc[0]).strip()

        # --- Find the DURATIONS row after N ---
        dur_indices = df.index[(df.index > n) & (col0 == 'DURATIONS')]
        if len(dur_indices) == 0:
            continue
        dur_idx = dur_indices[0]
        dur_row = df.iloc[dur_idx]

        # --- Parse duration range columns ---
        # Columns 1 onward; last two are NFO DUR and NFO AMT
        duration_cols = []   # list of (col_index, range_start)
        nfo_dur_col = None
        nfo_amt_col = None

        for c in range(1, len(dur_row)):
            cell = str(dur_row.iloc[c]).strip()
            if cell in ('', 'nan'):
                continue
            if cell == 'NFO DUR':
                nfo_dur_col = c
            elif cell == 'NFO AMT':
                nfo_amt_col = c
            else:
                start = parse_duration_start(cell)
                if start is not None:
                    duration_cols.append((c, start))

        # --- Read data rows (up to 10 rows after DURATIONS) ---
        nfo_dur = None
        nfo_amt = None

        for row_number in range(1, 11):
            row_idx = dur_idx + row_number
            if row_idx >= len(df):
                break
            data_row = df.iloc[row_idx]

            # Stop if we hit another CLASS-BASE-SUB or DURATIONS
            first_cell = str(data_row.iloc[0]).strip()
            if first_cell in ('CLASS-BASE-SUB', 'DURATIONS'):
                break

            # Capture NFO values from the first data row
            if row_number == 1:
                if nfo_dur_col is not None:
                    try:
                        nfo_dur = float(str(data_row.iloc[nfo_dur_col]).strip())
                    except ValueError:
                        nfo_dur = None
                if nfo_amt_col is not None:
                    try:
                        nfo_amt = float(str(data_row.iloc[nfo_amt_col]).strip())
                    except ValueError:
                        nfo_amt = None

            # Extract rate for each duration range column
            for col_idx, range_start in duration_cols:
                cell_val = str(data_row.iloc[col_idx]).strip()
                if cell_val in ('', 'nan'):
                    continue
                try:
                    rate = float(cell_val.replace(',', ''))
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

    return pd.DataFrame(records)

# Usage
result = extract_hvwl_rates('your_file.csv')
result.to_csv('hvwl_rates_output.csv', index=False)
print(result.head(20))
```

---

## Key Rules to Remember

1. **`CLASS-BASE-SUB` = section boundary.** Every time you see it in column 0, a new issue age block begins.
2. **Product code validation.** Column 0 of the row after `CLASS-BASE-SUB` must match `\d+-\d+-\d+` (e.g., `2-14-1`). Skip any section that does not.
3. **Duration range labels can use ` - ` or ` X ` as separators.** Both mean the same thing — always extract the first number as the range start.
4. **`row_number` is 1-based within the data block.** The formula `duration = range_start + (row_number - 1)` gives you the individual duration for each cell.
5. **NFO DUR and NFO AMT** come from the first data row, columns 11 and 12, and apply to the entire section.
6. **Gender is always `M` and Segment is always `S`** for this format — do not try to read these from the file.
