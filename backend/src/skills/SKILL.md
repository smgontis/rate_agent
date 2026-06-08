<!-- Runtime skill — edit via skill draft flow or directly here. Development workspace: rate-extraction-skill/ -->
---
name: rate-extraction
description: >
  Extract, transform, and standardize insurance rates from raw Excel/CSV files.
  Covers mortality rates, GLWB payout factors, HVWL rider rates, CFO premium files,
  attained-age mapping tables, Nationwide (NW) DB2 premium files, and Pathways
  commission rate workbooks. Use this skill whenever the user mentions rate
  extraction, rate formatting, processing rate files, mortality improvement tables,
  GLWB210/GLWB320 processing, CFO rate files (A100/B100/C100/DB2), HVWL CV codes,
  attained age mapping, insurance rate transformation, Nationwide premium rates,
  Pathways/pathpro commission rates, GP_PLAN key decoding, BD deal codes,
  commission options A/B/C/D, FYP/TY2P commission structures, or has raw Excel/CSV
  rate data that needs to be converted into a standardized output. Also trigger when
  the user asks about rate file formats, discount calculations for underwriting
  classes, or how to identify what type of rate file they're looking at.
---

# Insurance Rate Extraction

This skill teaches you how to take raw insurance rate files (Excel or CSV) and
transform them into a clean, standardized format. Insurance companies store rates
in many different layouts — the job is to detect which layout you're looking at,
apply the correct transformation rules, and produce a consistent output.

## The Big Picture

```
Raw File (Excel/CSV)
      |
      v
  1. DETECT the format (what kind of rate file is this?)
      |
      v
  2. EXTRACT the data (find the rates, ages, durations, metadata)
      |
      v
  3. TRANSFORM to standard columns (unpivot, calculate, clean)
      |
      v
  Standardized Output (CSV)
```

The format families documented in the reference files are **examples of patterns**
drawn from real projects — they are not an exhaustive list. New rate file layouts
will appear. The job is always to read the file, understand its structure, and
apply the right transformation — not to match against a fixed menu.

## Step 1: Identify the Format

**Read the file first.** Do not assume a format before looking. Open the file,
inspect sheet names, column headers, and the first 20–30 rows of data. Ask:

- What are the column names? Do they suggest ages, durations, bands, dates, rates?
- Are there merged cells or multi-row headers that hide the real structure?
- Is the data already flat (one rate per row) or pivoted (rates spread across columns)?
- Does the layout match a known pattern from the reference files?

**Known patterns** (use these as a starting point, not a complete list):

| Signal | Pattern |
|--------|---------|
| Columns: `PLAN`, `AGE`, `MALE`, `FEMALE` | CFO A100 — see `references/cfo-formats.md` |
| Columns contain `PFD-DISC-1` or `NS-DISC-1` | CFO C100 — see `references/cfo-formats.md` |
| Columns have DISCOUNT/DISC keywords + BASERATE or ISSUE AGE | CFO B100 — see `references/cfo-formats.md` |
| Columns: `FULLPLAN`, `GP_BASIC_PREM`, `GP_PFD_DISC` | CFO DB2 old — see `references/cfo-formats.md` |
| Columns: `GPPLAN`, `J`, `K`, `L` | CFO DB2 new — see `references/cfo-formats.md` |
| Columns: `GP_PLAN`, `GP_AGE`, `GP_BAND`, `GP_BASIC_PREM` (no `FULLPLAN`) | Nationwide DB2 — see `references/nationwide-db2.md` |
| Sheet names include `BBDINC07`, `BBDINCM07`, `BBDINC10`, `BBDINCM10` | Pathways Commission — see `references/pathways-commission.md` |
| Sheets `Base_Mortality_Rate` and `Mortality_Improvement_Scale` | Mortality Improvement — see `references/mortality-improvement.md` |
| Cell content: `CLASS-BASE-SUB` in first column | HVWL CV Codes — see `references/hvwl-format.md` |
| Cell content: `Single Life Payout Factors by Attained Age` + `Issue Age` | GLWB320 — see `references/glwb-formats.md` |
| Cell content: `Single Life Payout Factors by Attained Age` (alone) | GLWB210 — see `references/glwb-formats.md` |
| `master` sheet with a `Lifesys Ratekey` column | Attained Age Mapping — see `references/attained-age-mapping.md` |
| Date-indexed column + rate type labels + rate values (no Age/Duration) | Declared Interest Rates — see `references/declared-interest-rates.md` (stub) |

**If the file does not match any known pattern:**
1. Describe what you see — sheet names, column headers, sample rows.
2. Identify the dimensions: what varies across rows vs. columns?
3. Tell the user: "This looks like a [description] layout. Here is how I would
   extract it: [proposed approach]. Does this match your expectation?"
4. Do not produce output until the user confirms the approach.

For detailed rules on each format, read the appropriate reference file:
- `references/cfo-formats.md` — All four CFO sub-formats (A100, C100, B100, DB2)
- `references/nationwide-db2.md` — Nationwide DB2 premium files (`GP_PLAN` key decoding + UW class discounts)
- `references/pathways-commission.md` — Pathways/pathpro commission rate workbooks (raw Excel pivot layout)
- `references/glwb-formats.md` — GLWB210 and GLWB320 payout factor tables
- `references/hvwl-format.md` — HVWL CV Codes rider rate extraction
- `references/mortality-improvement.md` — Base mortality with improvement scale calculation
- `references/attained-age-mapping.md` — Master sheet + Lifesys Ratekey lookup
- `references/declared-interest-rates.md` — Declared Interest Rates format (stub — awaiting sample file)

## Step 2: Standard Output Columns

Each format produces slightly different columns, but they converge on a common
set. Here's what each column means:

| Column | Meaning | Example |
|--------|---------|---------|
| `Rate ID` | User-defined identifier for the rate set — format and value are always directed by the user. Never infer or construct a Rate ID without explicit user instruction. Examples from reference projects: `B0805IBT7B` (agent code + ratefile code), `B0805IB07B`. | `B0805IB07B` |
| `Rate Type` | Segment code — a pointer to a rate file or product rule. Segments identify what a rate is used for (e.g., `PR` = Premium Rates, `DB` = Death Benefits, `DV` = Dividends, and many others depending on the product). Always preserve the segment code exactly as it appears in the source — never assume it is limited to a fixed list. | `PR` |
| `Age` / `Issue_Age` | The age at policy issue | `40` |
| `Attained_Age` | Current age = Issue Age + Duration | `55` |
| `Duration` | Policy year (1-based) | `15` |
| `Gender` | `Male`, `Female`, `M`, `F`, or `Unisex` | `Male` |
| `Band` | Face amount band. Band 1 = $0–$100,000; Band 2 = $100,001–$250,000; Band 3 = $250,001–$999,999; Band 4 = $1,000,000+. Default is Band 1 when not specified. | `1` |
| `UW Class` | Underwriting class: S=Standard, N=Non-smoker, P=Preferred, T=Tobacco | `S` |
| `Rate` | The actual rate value (decimal) | `0.001579` |
| `Segment` | Life type for GLWB: `Single Life` or `Joint Life` | `Single Life` |
| `Effective_Date` | When the rate takes effect (GLWB formats) | `1/1/2023` |

## Step 3: Common Transformation Rules

These patterns appear across multiple formats. Internalize them:

### Rate Value Cleaning
- Strip `%` suffix before converting to float
- Strip commas from numbers (e.g., `1,234.5` becomes `1234.5`)
- Treat `N/A`, `nan`, empty string as missing — skip or forward-fill

### Forward-Fill Pattern
Many rate tables are sparse — metadata values appear once and apply to rows below
until a new value appears. Forward-fill these columns:
- **GLWB210**: Effective Date and individual rate values
- **GLWB320**: Effective Date, Rollup Rates (1-10 and 11+), GLWB Charge

### Duration Calculation
For age-duration tables: `Duration = Attained_Age - Issue_Age`
Only keep records where Duration >= 0.

### Discount-Based UW Class Calculation
CFO formats calculate four underwriting classes from a base rate and discount columns:
```
S (Standard)    = base_rate
N (Non-smoker)  = base_rate - NS_discount
P (Preferred)   = base_rate - PFD_discount - NS_discount
T (Tobacco)     = base_rate - PFD_discount
```
All results are clipped to a minimum of 0 (no negative rates).

### Mortality Improvement Formula
```
final_rate = base_rate * (1 - improvement_scale) ^ years_of_improvement
years_of_improvement = (issue_year + duration - 1) - 2012
```
The base year 2012 is a fixed constant in this system. Ages range 40-120,
durations 1-80.

## Choosing the Right Approach

When the user gives you a rate file to process:

1. **Look at the file first.** Read the first 20-30 rows. Check column headers.
   Match against the detection table above.
2. **Announce what you found.** Tell the user: "This looks like a [format name]
   file because [reason]."
3. **Read the relevant reference file** for the detailed extraction rules.
4. **Write a transformation script** (Python with pandas) or explain the manual
   steps, depending on what the user needs.
5. **Validate the output.** Spot-check a few rows: do the ages make sense? Are
   rates in a reasonable range (usually 0.0001 to 5.0 for mortality, percentages
   for GLWB)? Do durations line up with issue age + attained age?

## Edge Cases to Watch For

- **Sheet name matching**: Numeric prefixes like `"1 AD030"` should match sheet
  `"AD030"` — strip the prefix with regex `^\d+\s+`
- **Age values vs rate values**: In attained-age files, ages are 18-102 while
  rates are typically < 5.0. Use this threshold to disambiguate.
- **Multiple sections in one file**: GLWB files often have several sections
  (Single Life, Joint Life) separated by new header rows. Process each section
  independently.
- **Date formats in cells**: Effective dates may appear as `1/1/2023` or Excel
  serial numbers — normalize to string format.
- **Product code validation**: HVWL product codes follow `\d+-\d+-\d+` pattern
  (e.g., `2-14-1`). Skip rows that don't match.
