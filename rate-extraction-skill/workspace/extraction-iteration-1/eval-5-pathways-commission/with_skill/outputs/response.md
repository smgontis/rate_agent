# Pathways BD Deal Code Roadmap — Extraction Walkthrough

## Format Detection

The sheet names `BBDINC07`, `BBDINCM07`, `BBDINC10`, `BBDINCM10` are the
definitive signal that this is a **Pathways Commission Rate workbook**. Each
sheet represents a distinct product:

| Sheet      | Product                          | MVA    |
|------------|----------------------------------|--------|
| BBDINC07   | 7-Year Surrender Charge          | No MVA |
| BBDINCM07  | 7-Year Surrender Charge          | MVA    |
| BBDINC10   | 10-Year Surrender Charge         | No MVA |
| BBDINCM10  | 10-Year Surrender Charge         | MVA    |

All four sheets share an identical internal layout and must be processed the
same way. Each produces independent output rows.

---

## Sheet Structure — What You Are Looking At

The file uses a **complex pivot layout with merged-cell section banners**.
Standard pandas header detection will not work. You must parse with
`header=None` and use explicit row/column indices throughout.

### Row 0 — Agent Codes

```
Col 0:  [blank]
Col 1:  Agent Code 1   (e.g., "B0851")
Col 2:  Agent Code 2   (e.g., "B0830 (ZERO Rates)")
Col 3:  Agent Code 3
...     (as many columns as there are agents)
```

Agent codes may have trailing descriptive text. Truncate to the first
whitespace-delimited token:
```python
agent_code = str(raw).split()[0]   # "B0830 (ZERO Rates)" -> "B0830"
```

Rows 1 and 2 are blank separators — skip them.

### Four Commission Option Blocks (A, B, C, D)

Starting at row 3, the sheet contains four identical 17-row blocks, one for
each option label (A, B, C, D). Each block contains two sub-sections: FYP
(First Year Premium) and TY2P (Trail Year 2+ Premium).

The row offsets are **fixed** and do not vary between sheets or file versions:

| Option | fyp_start | ty2p_start |
|--------|-----------|------------|
| A      | 3         | 10         |
| B      | 19        | 26         |
| C      | 35        | 42         |
| D      | 51        | 58         |

### Anatomy of One Sub-Section Block

Using FYP for Option A (fyp_start = 3) as the example:

```
Row 3  (fyp_start + 0): FYP section header / banner  [skip — label row]
Row 4  (fyp_start + 1): Commission Class              [read value at col_idx]
Row 5  (fyp_start + 2): Ratefile                      [read value at col_idx]
Row 6  (fyp_start + 3): Rate for ages 0-70            [read value at col_idx]
Row 7  (fyp_start + 4): Rate for ages 71-75           [read value at col_idx]
Row 8  (fyp_start + 5): Rate for ages 76-85           [read value at col_idx]
Row 9  (fyp_start + 6): blank separator               [skip]
```

The TY2P block (ty2p_start = 10 for Option A) has the same shape:

```
Row 10 (ty2p_start + 0): TY2P section header / banner  [skip]
Row 11 (ty2p_start + 1): Commission Class               [read]
Row 12 (ty2p_start + 2): Ratefile                       [read]
Row 13 (ty2p_start + 3): Rate for ages 0-70, dur 2-99   [read]
Row 14 (ty2p_start + 4): Rate for ages 71-75, dur 2-99  [read]
Row 15 (ty2p_start + 5): Rate for ages 76-85, dur 2-99  [read]
```

For Options B, C, D the same relative offsets (+1 through +5) apply — only
`fyp_start` and `ty2p_start` change.

### Rate Value Format

Rates are stored as decimal fractions in the cells (e.g., `0.06` represents 6%).
NaN cells and "N/A" strings should be treated as zero.

---

## Output Specification

The user requires a **flat table** with:
- `Rate ID` = the Ratefile cell value for that agent/option/sub-section
- `Rate Type` = `"CM"` (fixed literal, per user instruction)

Each combination of sheet x agent x option x sub-section x age band produces
one row. With 4 sheets, N agents, 4 options, 2 sub-sections, and 3 age bands
that is `4 x N x 4 x 2 x 3 = 96N` rows total (before skipping zero-rate rows,
if desired).

Flat output columns:

```
Source Sheet | Agent Code | Option | Commission Type | Age Band | Rate | Rate ID | Rate Type | Commission Class
```

Where:
- `Rate ID` = Ratefile value (e.g., `"CM-B0851-A-FYP"` or whatever the cell contains; pass through as-is)
- `Rate Type` = `"CM"`

---

## Extraction Code

```python
import pandas as pd
import os

def extract_pathways_flat(file_path: str) -> pd.DataFrame:
    """
    Extract all agent codes, all options (A/B/C/D), both sub-sections (FYP/TY2P),
    all three age bands from all four Pathways commission sheets into a flat table.

    Parameters
    ----------
    file_path : str
        Absolute path to the Pathways BD Deal Code Roadmap Excel workbook.

    Returns
    -------
    pd.DataFrame with columns:
        Source Sheet, Agent Code, Option, Commission Type,
        Age Band, Rate, Rate ID, Rate Type, Commission Class
    """

    # ------------------------------------------------------------------ #
    # Guard: file must exist
    # ------------------------------------------------------------------ #
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Rate file not found: {file_path}")

    xl = pd.ExcelFile(file_path)

    # ------------------------------------------------------------------ #
    # Fixed layout constants — do not change unless the file format changes
    # ------------------------------------------------------------------ #
    SHEETS = ["BBDINC07", "BBDINCM07", "BBDINC10", "BBDINCM10"]

    # fyp_start and ty2p_start are 0-indexed row positions in pandas
    OPTION_OFFSETS = {
        "A": {"FYP": 3,  "TY2P": 10},
        "B": {"FYP": 19, "TY2P": 26},
        "C": {"FYP": 35, "TY2P": 42},
        "D": {"FYP": 51, "TY2P": 58},
    }

    # Age band labels for FYP and TY2P (same positions, different labels)
    FYP_AGE_BANDS  = ["0-70",    "71-75",   "76-85"]
    TY2P_AGE_BANDS = ["0-70",    "71-75",   "76-85"]

    # Relative row offsets within each sub-section block
    # offset 0 = header/banner (skip)
    # offset 1 = Commission Class
    # offset 2 = Ratefile
    # offset 3 = age band row 1 rate
    # offset 4 = age band row 2 rate
    # offset 5 = age band row 3 rate

    # ------------------------------------------------------------------ #
    # Helper: format a rate cell as a percentage string
    # ------------------------------------------------------------------ #
    def format_pct(val) -> str:
        if pd.isna(val) or str(val).strip().upper() == "N/A":
            return "0%"
        # Pass through if already formatted as a percentage string
        s = str(val).strip()
        if s.endswith("%"):
            return s
        try:
            formatted = f"{float(val) * 100:.4f}".rstrip("0").rstrip(".")
            return f"{formatted}%" if formatted else "0%"
        except Exception:
            return "0%"

    # ------------------------------------------------------------------ #
    # Helper: format a Ratefile cell value
    # ------------------------------------------------------------------ #
    def format_ratefile(val) -> str:
        if pd.isna(val) or str(val).strip().upper() == "N/A":
            return "ZERO"
        return str(val).strip()

    # ------------------------------------------------------------------ #
    # Main extraction loop
    # ------------------------------------------------------------------ #
    flat_rows = []

    for sheet in SHEETS:
        if sheet not in xl.sheet_names:
            print(f"WARNING: Sheet '{sheet}' not found in workbook. Skipping.")
            continue

        df = xl.parse(sheet, header=None)

        # --- Read agent codes from row 0, columns 1 onwards ---
        raw_codes = df.iloc[0, 1:].tolist()

        # Validate: must find at least one agent code
        agent_cols = [
            (i + 1, str(raw).split()[0])          # (col_index, clean_code)
            for i, raw in enumerate(raw_codes)
            if not (isinstance(raw, float) and pd.isna(raw))
            and str(raw).strip() not in ("", "nan")
        ]
        if not agent_cols:
            raise ValueError(
                f"ValidationError: No agent codes found in row 0 of sheet '{sheet}'. "
                "Expected deal codes starting at column 1."
            )

        # --- Loop over every agent x option x sub-section x age band ---
        for col_idx, agent_code in agent_cols:
            for opt_label, offsets in OPTION_OFFSETS.items():
                for comm_type in ("FYP", "TY2P"):
                    start = offsets[comm_type]

                    comm_class = (
                        str(df.iloc[start + 1, col_idx])
                        if pd.notna(df.iloc[start + 1, col_idx])
                        else "N/A"
                    )
                    ratefile = format_ratefile(df.iloc[start + 2, col_idx])

                    age_bands = FYP_AGE_BANDS if comm_type == "FYP" else TY2P_AGE_BANDS

                    for band_offset, age_band in enumerate(age_bands):
                        rate_val = df.iloc[start + 3 + band_offset, col_idx]
                        rate_str = format_pct(rate_val)

                        flat_rows.append({
                            "Source Sheet":     sheet,
                            "Agent Code":       agent_code,
                            "Option":           opt_label,
                            "Commission Type":  comm_type,
                            "Age Band":         age_band,
                            "Rate":             rate_str,
                            "Rate ID":          ratefile,   # per user instruction
                            "Rate Type":        "CM",       # fixed per user instruction
                            "Commission Class": comm_class,
                        })

    result = pd.DataFrame(flat_rows)
    return result


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #
if __name__ == "__main__":
    INPUT_FILE = (
        r"C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd"
        r"\Desktop\Jira\LAI-1393\ref projects\pathpro rates"
        r"\Pathways_BD Deal Code Roadmap_Updated Rates_03272026 2.xlsx"
    )
    OUTPUT_FILE = (
        r"C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd"
        r"\Desktop\Jira\LAI-1393\rate-extraction-workspace\iteration-1"
        r"\eval-5-pathways-commission\with_skill\outputs\pathways_flat.csv"
    )

    df_flat = extract_pathways_flat(INPUT_FILE)

    df_flat.to_csv(OUTPUT_FILE, index=False)
    print(f"Wrote {len(df_flat):,} rows to {OUTPUT_FILE}")
    print(df_flat.head(10).to_string(index=False))
```

---

## How the Code Maps to the Layout

```
Row 0    ──► agent_cols list (col_idx + clean agent_code)
Rows 1-2 ──► skipped entirely (not read)

For each option block:
  fyp_start + 0  ──► skip (banner)
  fyp_start + 1  ──► Commission Class
  fyp_start + 2  ──► Ratefile  ──► becomes Rate ID
  fyp_start + 3  ──► age 0-70 rate   ─┐
  fyp_start + 4  ──► age 71-75 rate   ├─ 3 rows, one per age band
  fyp_start + 5  ──► age 76-85 rate  ─┘

  ty2p_start + 0  ──► skip
  ty2p_start + 1  ──► Commission Class
  ty2p_start + 2  ──► Ratefile  ──► becomes Rate ID
  ty2p_start + 3  ──► age 0-70, dur 2-99 rate   ─┐
  ty2p_start + 4  ──► age 71-75, dur 2-99 rate   ├─ 3 rows
  ty2p_start + 5  ──► age 76-85, dur 2-99 rate  ─┘
```

---

## Expected Output Sample

```
Source Sheet | Agent Code | Option | Commission Type | Age Band | Rate  | Rate ID       | Rate Type | Commission Class
BBDINC07     | B0851      | A      | FYP             | 0-70     | 6%    | CM-B0851-FYP  | CM        | Class 1
BBDINC07     | B0851      | A      | FYP             | 71-75    | 5%    | CM-B0851-FYP  | CM        | Class 1
BBDINC07     | B0851      | A      | FYP             | 76-85    | 3%    | CM-B0851-FYP  | CM        | Class 1
BBDINC07     | B0851      | A      | TY2P            | 0-70     | 0.5%  | CM-B0851-TY2P | CM        | Class 1
BBDINC07     | B0851      | A      | TY2P            | 71-75    | 0.5%  | CM-B0851-TY2P | CM        | Class 1
BBDINC07     | B0851      | A      | TY2P            | 76-85    | 0.5%  | CM-B0851-TY2P | CM        | Class 1
```

(Actual Ratefile / Rate ID values come from the cells in the file — the
sample above uses illustrative placeholders.)

---

## Key Implementation Notes

1. **`header=None` is mandatory.** If you let pandas auto-detect headers it
   will consume row 0 as column names and shift every row index by one,
   breaking all the fixed offsets.

2. **Rate ID = Ratefile cell value.** The code reads `df.iloc[start + 2, col_idx]`
   and passes it directly as `Rate ID`. No construction or inference.

3. **Rate Type = "CM" (literal).** This is hardcoded per your instruction.

4. **Agent code cleaning.** `str(raw).split()[0]` strips everything after the
   first space, so `"B0830 (ZERO Rates)"` becomes `"B0830"`. NaN columns are
   skipped via the list comprehension filter.

5. **Option D offsets.** The reference documents show `ty2p_start = 58` for
   Option D (not 59 as in the original extraction script — verify against the
   actual file). The code uses 58; adjust if your file version uses 59.

6. **Missing sheets.** A `WARNING` is printed and processing continues if any
   of the four sheet names is absent — the script will not abort.

7. **Percentage pass-through guard.** If a cell already contains a string
   like `"6%"`, `format_pct` detects the trailing `%` and returns it
   unchanged, preventing double-conversion.

---

## Running the Script

```bash
cd "C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\Jira\LAI-1393\ref projects\pathpro rates"
python extract_pathways_flat.py
```

The output CSV will be written to the `outputs/` directory shown in the
`OUTPUT_FILE` constant. Open it in Excel or load it into your rate engine
directly.
