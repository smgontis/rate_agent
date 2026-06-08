# Declared Interest Rates Format (STUB)

> **Status: Awaiting sample file.**
> This format has been defined structurally but no reference file exists yet.
> When a sample file is received, update this document with:
> - Actual column names from the source
> - Detection fingerprint (unique headers or cell content)
> - Any product-specific quirks (merged cells, multi-row headers, etc.)
> - A worked extraction example

## Intended Output Schema

```
Effective Date | Rate Type | Rate Value | source_file | source_page
```

| Field | Meaning | Example |
|-------|---------|---------|
| `Effective Date` | Date the rate takes effect | `2024-01-01` |
| `Rate Type` | Label for the rate (e.g., crediting rate, declared rate, minimum rate) | `Crediting Rate` |
| `Rate Value` | The rate as a decimal | `0.0325` |
| `source_file` | Original filename | `Q1_2024_Rates.xlsx` |
| `source_page` | Sheet name or PDF page number | `Sheet1` or `3` |

## Detection (TBD)

Once a sample file is available, add a fingerprint here. Candidate signals:
- A date column where values are dates (not ages)
- A column named `Rate Type`, `Rate Category`, `Crediting Rate`, or similar
- No `Age` or `Duration` column

## Validation Error

If a file appears to be a declared interest rate file but the format cannot be
confirmed, raise:
```
ValidationError: File '{filename}' may be a Declared Interest Rates file but 
the structure could not be confirmed. Expected columns: [Effective Date, Rate Type, 
Rate Value]. Please provide a sample file or confirm the column layout.
```

Do NOT produce partial output. Stop and report the error to the user.
