# Pathway Rate Calculation Guide: Issue_Age & Age_Duration

## Overview

The pipeline processes commission rates from a source Excel file and produces two types of rate tables:

| Rate Type | Commission Type | Key Dimensions |
|-----------|----------------|----------------|
| **Issue_Age** | First Year Premium (FYP) | Age at issue (0–85) |
| **Age_Duration** | Trail Year 2+ (TY2P) | Age at issue (0–85) × Policy Duration (1–99) |

---

## Pipeline Overview

```
Source Excel File (Pathway Rate Workbook)
        ↓
extract_pathway_rates.py
        ↓
pathway_rates_extracted.json   ← Master source data
        ↓
convert_json_to_rates.py
        ├── Issue_Age/          ← One CSV per Ratefile
        └── Age_Duration/       ← One CSV per Ratefile
        ↓
consolidate_agent_rates.py
        ├── Issue_Age_Consolidated.csv        (5,160 rows)
        └── Age_Duration_Consolidated.csv     (136,224 rows)
```

---

## Step 1 — Extract Rates from Excel (`extract_pathway_rates.py`)

The Excel workbook has four sheets, each representing a product plan:

| Sheet Name | Plan |
|------------|------|
| `BBDINC07` | 07 Year SC, Non-MVA |
| `BBDINCM07` | 07 Year SC, MVA |
| `BBDINC10` | 10 Year SC, Non-MVA |
| `BBDINCM10` | 10 Year SC, MVA |

Each sheet contains agent codes (e.g., `B0805`, `B0810`, `B1005`) with four commission options (A, B, C, D). For each option, two rate sections are extracted:

### FYP Rows (Issue_Age source)
Three age-band rates are read:

| Field | Age Range |
|-------|-----------|
| `age_0_70` | Ages 0–70 |
| `age_71_75` | Ages 71–75 |
| `age_76_85` | Ages 76–85 |

### TY2P Rows (Age_Duration source)
Three age-duration-band rates are read:

| Field | Age Range | Duration Range |
|-------|-----------|----------------|
| `age_0_70_durations_2_to_99` | Ages 0–70 | Years 2–99 |
| `age_71_75_durations_2_to_99` | Ages 71–75 | Years 2–99 |
| `age_76_85_durations_2_to_99` | Ages 76–85 | Years 2–99 |

The extracted data is written to `pathway_rates_extracted.json`.

---

## Step 2 — Convert JSON to Rate CSVs (`convert_json_to_rates.py`)

### Ratefile Naming Convention

Each agent/option combination produces a unique Ratefile ID:

- **FYP (Issue_Age):** `{AGENT_CODE}{IB07 or IB10}{OPTION}` → e.g., `B0805IB07A`
- **TY2P (Age_Duration):** `{AGENT_CODE}{IBT7 or IBT0}{OPTION}` → e.g., `B0805IBT7B`

If the Ratefile is `ZERO`, the record is skipped (no commission applies).

### Issue_Age Rate Calculation

For each Ratefile with FYP data:

1. Read the three age-band rates from JSON.
2. Expand each band to individual integer ages:
   - Ages 0–70 → 71 records, each assigned `age_0_70` rate
   - Ages 71–75 → 5 records, each assigned `age_71_75` rate
   - Ages 76–85 → 10 records, each assigned `age_76_85` rate
3. Write 86 rows per Ratefile to a CSV.

**Output columns:**

| Column | Value | Notes |
|--------|-------|-------|
| Rate ID | Ratefile ID | e.g., `B0805IB07B` |
| Rate Type | `CM` | Commission (fixed) |
| Gender | `M` | Male (fixed) |
| Band | `1` | Fixed |
| UW Class | `X` | Fixed |
| Age | 0–85 | One row per age |
| Rate | decimal | e.g., `0.03` |

**Example — Ratefile `B0805IB07B`:**

```
age_0_70  = 0.03  → Ages  0–70:  rate = 0.03  (71 rows)
age_71_75 = 0.03  → Ages 71–75:  rate = 0.03  ( 5 rows)
age_76_85 = 0.02  → Ages 76–85:  rate = 0.02  (10 rows)
Total: 86 rows
```

---

### Age_Duration Rate Calculation

For each Ratefile with TY2P data:

1. Read the three age-duration-band rates from JSON.
2. For each age (0–85), create records for durations 1–99:
   - **Duration 1:** Rate is always `0` (year of issue — no trail commission).
   - **Durations 2–99:** Rate comes from the matching age-band field.
3. Write 86 × 99 = **8,514 rows** per Ratefile to a CSV.

**Output columns:**

| Column | Value | Notes |
|--------|-------|-------|
| Rate ID | Ratefile ID | e.g., `B0805IBT7B` |
| Rate Type | `CM` | Commission (fixed) |
| Age | 0–85 | One row per age × duration |
| Gender | `M` | Male (fixed) |
| Band | `1` | Fixed |
| UW Class | `X` | Fixed |
| Duration | 1–99 | Policy year |
| Rate | decimal | `0` for duration 1; band rate for 2–99 |

**Example — Ratefile `B0805IBT7B`:**

```
age_0_70_durations_2_to_99  = 0.00125
age_71_75_durations_2_to_99 = 0.00125
age_76_85_durations_2_to_99 = 0.00125

Each age 0–85:
  Duration 1:    rate = 0.0      (hardcoded rule)
  Durations 2–99: rate = 0.00125 (from JSON)

Total: 86 ages × 99 durations = 8,514 rows
```

---

## Step 3 — Consolidate (`consolidate_agent_rates.py`)

All individual CSVs for each rate type are merged into a single consolidated file:

| Output File | Records | Source |
|-------------|---------|--------|
| `Issue_Age_Consolidated.csv` | 5,160 | All Issue_Age CSVs |
| `Age_Duration_Consolidated.csv` | 136,224 | All Age_Duration CSVs |

---

## Key Business Rules

| Rule | Detail |
|------|--------|
| Duration 1 = 0 | First policy year always has 0% trail commission |
| Ratefile = `ZERO` | Entire record is skipped; no output rows generated |
| Age bands are uniform | All individual ages within a band receive the same rate |
| Gender, Band, UW Class | Always `M`, `1`, `X` — not derived from source data |
| Rate Type | Always `CM` (Commission) |

---

## Age Band Reference

| Band | Ages | FYP field | TY2P field |
|------|------|-----------|------------|
| Band 0 | 0–70 | `age_0_70` | `age_0_70_durations_2_to_99` |
| Band 1 | 71–75 | `age_71_75` | `age_71_75_durations_2_to_99` |
| Band 2 | 76–85 | `age_76_85` | `age_76_85_durations_2_to_99` |

---

## Record Count Verification

| Rate Type | Ages | Durations | Rows per Ratefile |
|-----------|------|-----------|-------------------|
| Issue_Age | 86 (0–85) | N/A | 86 |
| Age_Duration | 86 (0–85) | 99 (1–99) | 8,514 |
