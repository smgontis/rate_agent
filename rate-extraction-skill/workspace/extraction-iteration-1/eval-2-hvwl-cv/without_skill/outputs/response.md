# Extracting Individual Rates from a CLASS-BASE-SUB Rate Table CSV

## Understanding the Structure

What you're describing is a typical insurance rate table CSV, structured as a multi-dimensional lookup. Here's how to interpret it:

- **Column 1 (CLASS-BASE-SUB):** A composite key combining classification, base class, and subclass — e.g., `2-14-1` means Class 2, Base 14, Sub 1. This identifies the product/risk segment.
- **Duration headers (e.g., `1 - 10`, `11 X 20`):** These are policy duration bands (in years). Note that `11 X 20` likely means `11 - 20` — the `X` is probably a formatting artifact (a dash rendered as `X` due to CSV encoding, font, or copy-paste issues).
- **Sections by issue age:** Each section of the file is a block of rows sharing a common issue age (e.g., age 25, age 30, etc.). The issue age is typically either a header row or a repeated value in a leading column.

---

## Step-by-Step Extraction Approach

### 1. Identify the Section Delimiter (Issue Age)

Look for rows where:
- The `CLASS-BASE-SUB` column contains a label like `ISSUE AGE: 35` or just `35`
- Or there is a blank/separator row followed by a new age group header

These rows mark the start of a new age section — they are **not** rate rows themselves and should be captured as metadata.

### 2. Parse the Duration Headers

The column headers are your duration bands. Normalize them:
- `1 - 10` → duration range 1 to 10
- `11 X 20` → treat `X` as `-`, so duration range 11 to 20
- Strip extra spaces and standardize the delimiter

### 3. Build a Flat (Tidy) Record Per Rate

For each data row within an age section, for each duration column, extract one record with four fields:

| Field | Example Value |
|---|---|
| `issue_age` | 35 |
| `class_base_sub` | 2-14-1 |
| `duration_start` | 11 |
| `duration_end` | 20 |
| `rate` | 4.75 |

This "long format" (one rate per row) is much easier to work with than the original wide format.

---

## Python Code to Extract Rates

```python
import pandas as pd
import re

def normalize_duration(header):
    """Convert '11 X 20' or '11 - 20' to (11, 20)."""
    # Replace X or x used as a dash
    header = header.strip().upper().replace(' X ', ' - ')
    parts = re.split(r'\s*-\s*', header)
    if len(parts) == 2:
        return int(parts[0]), int(parts[1])
    return None, None

def extract_rates(csv_path):
    records = []
    current_age = None

    with open(csv_path, 'r') as f:
        lines = f.readlines()

    # Find the header row (contains CLASS-BASE-SUB and duration columns)
    header_row_idx = None
    duration_columns = []
    for i, line in enumerate(lines):
        if 'CLASS-BASE-SUB' in line.upper():
            header_row_idx = i
            cols = [c.strip() for c in line.split(',')]
            duration_columns = cols[1:]  # everything after the first column
            break

    if header_row_idx is None:
        raise ValueError("Could not find header row with CLASS-BASE-SUB")

    # Parse duration ranges from headers
    duration_ranges = [normalize_duration(d) for d in duration_columns]

    # Process data rows
    for line in lines[header_row_idx + 1:]:
        cols = [c.strip() for c in line.split(',')]
        if not any(cols):
            continue  # skip blank lines

        first_col = cols[0]

        # Check if this row is an issue age marker
        # Common patterns: "ISSUE AGE 35", "AGE: 35", or just a bare number
        age_match = re.match(r'(?:ISSUE\s+)?AGE\s*:?\s*(\d+)', first_col, re.IGNORECASE)
        bare_age_match = re.match(r'^\d+$', first_col)

        if age_match:
            current_age = int(age_match.group(1))
            continue
        elif bare_age_match and all(c == '' for c in cols[1:]):
            # A row with only a number and no rate values = age marker
            current_age = int(first_col)
            continue

        # Otherwise it's a rate row
        class_base_sub = first_col
        if not class_base_sub or current_age is None:
            continue

        for j, (dur_start, dur_end) in enumerate(duration_ranges):
            if j + 1 < len(cols):
                raw_rate = cols[j + 1]
                if raw_rate:
                    try:
                        rate = float(raw_rate.replace(',', ''))
                        records.append({
                            'issue_age': current_age,
                            'class_base_sub': class_base_sub,
                            'duration_start': dur_start,
                            'duration_end': dur_end,
                            'rate': rate
                        })
                    except ValueError:
                        pass  # skip non-numeric cells

    return pd.DataFrame(records)

# Usage
df = extract_rates('your_rate_table.csv')
print(df.head())
df.to_csv('rates_extracted.csv', index=False)
```

---

## Key Gotchas to Watch For

1. **The `X` vs `-` issue:** `11 X 20` is almost certainly `11 - 20`. The code above handles this, but verify by checking if the pattern is consistent throughout the file.

2. **Issue age detection:** The age section delimiter varies by file. It might be:
   - A row like `ISSUE AGE 35` with empty rate cells
   - A merged cell (which CSV exports as a value in column 1, blanks elsewhere)
   - A completely separate column you haven't noticed yet

3. **CLASS-BASE-SUB as a composite key:** If you need to filter or join on individual components, split on `-`:
   ```python
   df[['class', 'base', 'sub']] = df['class_base_sub'].str.split('-', expand=True)
   ```

4. **Watch for trailing/leading spaces** in the CSV — `' 2-14-1'` and `'2-14-1'` will appear as different keys. Always `.strip()` your values.

5. **Empty rate cells:** Some duration/age/class combinations may legitimately have no rate. The code above skips blanks — decide whether you want to store `None`/`NaN` instead.

---

## Quick Validation Check

After extraction, verify the shape makes sense:

```python
print(f"Unique issue ages: {sorted(df['issue_age'].unique())}")
print(f"Unique CLASS-BASE-SUB codes: {df['class_base_sub'].nunique()}")
print(f"Duration bands: {sorted(df[['duration_start','duration_end']].drop_duplicates().values.tolist())}")
print(f"Total rate records: {len(df)}")
# Expected: ages * codes * durations should roughly equal total records
```

If the count is off, you likely have some age sections not being detected, or some rows being misclassified as age markers.

---

## Summary

The pattern is: **wide format rate table, segmented by issue age, with CLASS-BASE-SUB as the row key and duration bands as columns.** The extraction process is:

1. Detect issue age section headers as you iterate rows
2. Normalize duration column names (handle the `X` vs `-` artifact)
3. Pivot each row from wide to long, attaching the current issue age
4. Output one flat record per `(issue_age, class_base_sub, duration_band)` combination
