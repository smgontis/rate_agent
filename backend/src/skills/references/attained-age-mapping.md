# Attained Age Mapping Format

This format is used when an Excel workbook has a "master" sheet that lists rate
keys, and each rate key corresponds to another sheet in the same workbook that
contains the actual rate value. The job is to look up each key, find the matching
sheet, extract the rate, and append it to the master data.

## Detection

- `rate_type` parameter is set to `"attained_age"` in the request
- The Excel workbook has a sheet named `master` (or similar) with a column
  called `Lifesys Ratekey`

## Source Workbook Layout

### Master Sheet
```
Column 1     | Column 2      | Column 3 | ... | Lifesys Ratekey
Plan Name    | Plan Desc     | Age      | ... | AD036
Plan Name 2  | Plan Desc 2   | Age      | ... | AD037
Plan Name 3  | Plan Desc 3   | Age      | ... | 1 AD030
```

### Rate Sheets (one per unique Ratekey)
Each rate key like `"AD036"` should have a corresponding sheet named `"AD036"`.
The sheet contains rate data as numeric values in its cells.

## Sheet Name Matching

The Lifesys Ratekey value may not exactly match a sheet name. Apply these rules
in order until a match is found:

1. **Exact match** (case insensitive): `"AD036"` matches sheet `"AD036"` or `"ad036"`
2. **Strip numeric prefix**: Remove patterns like `"1 "` from the beginning.
   - `"1 AD030"` → `"AD030"` → try exact match with cleaned value
   - Regex: `^\d+\s+` removes leading digits + whitespace
3. **Partial match (cleaned)**: Check if cleaned target is a substring of any sheet
   name, or vice versa
4. **Partial match (original)**: Check if the original target is a substring of any
   sheet name, or vice versa

If no match is found, the extraction fails for that row (rate = null).

## Rate Extraction from a Sheet

Once you've identified the matching sheet, extract the rate value. The challenge
is that rate sheets don't have a consistent layout — they may contain a mix of
labels, ages, and rate values.

### Strategy 1: Small Values (Primary)
Scan every cell in the sheet. Collect all numeric values where `0 <= value <= 5.0`.
These are likely rates (as opposed to age values which are typically 18-102).
Return the **first** value found.

### Strategy 2: Broader Search (Fallback)
If Strategy 1 finds nothing, scan again with a wider range: `0 <= value <= 100`.
Return the first value found.

### Cell Cleaning
For each cell:
- Strip `%` suffix
- Strip commas
- Skip `nan`, `None`, empty strings
- Convert to float; skip on ValueError

## Transformation

1. Read the master sheet
2. Get the first 3 columns of the master sheet as the base output
3. Read the `Lifesys Ratekey` column
4. For each key value:
   - Skip if null or empty
   - Find the matching sheet (using the matching rules above)
   - Extract the rate from that sheet
   - Log failures for debugging
5. Add an `extracted_rate` column to the output

## Output Schema
```
[Column 1 of master] | [Column 2 of master] | [Column 3 of master] | extracted_rate
```

The first three columns are passed through exactly as they appear in the master
sheet. The fourth column is the extracted rate (float or null).

## Finding the Master Sheet

The processor looks for a sheet named `"master"` by default, but uses the same
fuzzy matching logic if the exact name isn't found. The `lifesys_column` parameter
defaults to `"Lifesys Ratekey"` but will also search for any column containing
both `"lifesys"` and `"ratekey"` (case insensitive).

## Error Reporting

Track two types of failures:
- **Sheet found, rate extraction failed**: The Lifesys key matched a sheet, but
  no numeric value could be extracted from it
- **No matching sheet**: No sheet in the workbook matched the Lifesys key

Report the first 5 failures and a count of additional ones. Also report the
overall success rate (e.g., "Successfully extracted 42/50 rates (84.0%)").
