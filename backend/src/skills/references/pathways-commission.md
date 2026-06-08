# Pathways Commission Rate Format

The Pathways (pathpro) commission rate workbook contains agent-level commission
structures for annuity products. The raw source file uses a complex pivot layout
with merged-cell section banners — it must be processed with positional row/column
indexing, not header-based parsing.

## Detection

Excel workbook where at least one sheet name matches one of:
`BBDINC07`, `BBDINCM07`, `BBDINC10`, `BBDINCM10`

The presence of any of these sheet names is the definitive signal.

## Source File

Reference file: `Pathways_BD Deal Code Roadmap_Updated Rates_03272026 2.xlsx`

## Sheet Meaning

| Sheet | Product | MVA |
|-------|---------|-----|
| `BBDINC07` | 7-Year Surrender Charge | No MVA |
| `BBDINCM07` | 7-Year Surrender Charge | MVA |
| `BBDINC10` | 10-Year Surrender Charge | No MVA |
| `BBDINCM10` | 10-Year Surrender Charge | MVA |

Process all four sheets; each sheet produces independent output rows.

## Raw Sheet Layout

Each sheet has the same internal structure. **Do not use pandas header detection
— parse with `header=None` and use explicit row/column indices.**

```
Row 0: Column 0 blank | Agent Code 1 | Agent Code 2 | ... (as many as exist)
Row 1: blank row (skip)
Row 2: blank row (skip)

Then 4 commission option blocks (A, B, C, D), each 17 rows tall:

  Row N+0:  "Option X" banner (merged, skip)
  Row N+1:  "FYP" label (merged, skip)
  Row N+2:  blank (skip)
  Row N+3:  FYP section header  ← fyp_start = N+3
  Row N+4:  Commission Class
  Row N+5:  Ratefile
  Row N+6:  age_0_70 rate
  Row N+7:  age_71_75 rate
  Row N+8:  age_76_85 rate
  Row N+9:  blank (skip)
  Row N+10: "TY2P" label (merged, skip)   ← ty2p_start = N+10
  Row N+11: TY2P section header
  Row N+12: Commission Class
  Row N+13: Ratefile
  Row N+14: age_0_70 durations 2-99 rate
  Row N+15: age_71_75 durations 2-99 rate
  Row N+16: age_76_85 durations 2-99 rate
```

**Block start rows (0-indexed):**

| Option | fyp_start | ty2p_start |
|--------|-----------|------------|
| A      | 3         | 10         |
| B      | 19        | 26         |
| C      | 35        | 42         |
| D      | 51        | 58         |

The block offsets are fixed — they do not change between sheets or file versions.

## Agent Code Parsing

Agent codes are in row 0, starting at column index 1. Read them with:
```python
deal_codes = df.iloc[0, 1:].tolist()
```

Agent codes may contain descriptive suffixes (e.g., `"B0830 (ZERO Rates)"`) —
truncate to the first whitespace-delimited token: `agent_code = str(raw).split()[0]`

Skip columns where `raw` is NaN.

## Rate Value Parsing

Commission rates are stored as decimal fractions (e.g., `0.06` = 6%).

```python
def format_pct(val):
    if pd.isna(val) or str(val).strip().upper() == "N/A":
        return "0%"
    try:
        formatted = f"{float(val) * 100:.4f}".rstrip("0").rstrip(".")
        return f"{formatted}%" if formatted else "0%"
    except Exception:
        return "0%"

def format_ratefile(val):
    if pd.isna(val) or str(val).strip().upper() == "N/A":
        return "ZERO"
    return str(val)
```

## Output Schema

There are two natural output representations. Choose based on downstream need:

### Option A — JSON hierarchy (matches `pathway_rates_extracted.json`)

```json
{
  "BBDINC07": {
    "B0851": {
      "A": {
        "FYP": {
          "Commission Class": "...",
          "Ratefile": "...",
          "age_0_70": "6%",
          "age_71_75": "5%",
          "age_76_85": "3%"
        },
        "TY2P": {
          "Commission Class": "...",
          "Ratefile": "...",
          "age_0_70_durations_2_to_99": "0.5%",
          "age_71_75_durations_2_to_99": "0.5%",
          "age_76_85_durations_2_to_99": "0.5%"
        }
      }
    }
  }
}
```

### Option B — Flat CSV (normalized for rate loading)

```
Source Sheet | Agent Code | Option | Commission Type | Age Band | Rate | Ratefile | Commission Class
BBDINC07     | B0851      | A      | FYP             | 0-70     | 6%   | ...      | ...
```

Flat CSV is easier for downstream database loading. Produce it when the user
needs to load rates into a rate engine or join against age-band tables.

## Source Metadata

Always preserve:
- `source_file` — original filename
- `source_sheet` — sheet name (e.g., `BBDINC07`)

## Extraction Script

Reference the existing extraction script at:
`ref projects/pathpro rates/extract_pathway_rates.py`

This script produces the JSON hierarchy. To produce the flat CSV instead, add
a flattening step after the main extraction loop:

```python
flat_rows = []
for sheet, agents in final_output.items():
    for agent_code, options in agents.items():
        for opt_label, opt_data in options.items():
            for comm_type in ["FYP", "TY2P"]:
                cd = opt_data[comm_type]
                age_fields = (
                    [("0-70", "age_0_70"),
                     ("71-75", "age_71_75"),
                     ("76-85", "age_76_85")]
                    if comm_type == "FYP" else
                    [("0-70", "age_0_70_durations_2_to_99"),
                     ("71-75", "age_71_75_durations_2_to_99"),
                     ("76-85", "age_76_85_durations_2_to_99")]
                )
                for age_band, field in age_fields:
                    flat_rows.append({
                        "Source Sheet":      sheet,
                        "Agent Code":        agent_code,
                        "Option":            opt_label,
                        "Commission Type":   comm_type,
                        "Age Band":          age_band,
                        "Rate":              cd[field],
                        "Ratefile":          cd["Ratefile"],
                        "Commission Class":  cd["Commission Class"],
                    })
df_flat = pd.DataFrame(flat_rows)
```

## Edge Cases

- **Missing sheets:** If any of the 4 expected sheet names are absent, log a
  warning and continue — do not abort.
- **Extra agent code columns:** The number of agent code columns varies by file
  version. Always read dynamically from row 0 rather than hardcoding column count.
- **Block row offsets are fixed:** If a future file version shifts the blocks,
  the offsets in the table above will need updating. Validate by checking that
  row `fyp_start + 3` contains the expected "FYP" section header text before
  reading rates.
- **Percentage already formatted:** Some cells may already contain a `%` suffix
  as a string (e.g., `"6%"`). The `format_pct` function handles raw decimals;
  add a guard to pass through already-formatted strings unchanged.
- **Validation error:** If no agent codes are found in row 0 of a sheet, raise:
  ```
  ValidationError: No agent codes found in row 0 of sheet '{sheet}'. 
  Expected deal codes starting at column 1.
  ```
