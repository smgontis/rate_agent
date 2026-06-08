# Pathway Rate Extraction Documentation

## Project Overview
This project involved extracting structured commission rate data from a complex Excel workbook and converting it into a machine-readable JSON format. The source data contains commission structures for various agent codes, split into four primary options (A, B, C, D) and two commission types (FYP and TY2P).

## Source Information
- **Source File:** `Pathways_BD Deal Code Roadmap_Updated Rates_03272026 2.xlsx`
- **Sheets Processed:**
  - `BBDINC07` (07 Year SC, Non-MVA)
  - `BBDINCM07` (07 Year SC, MVA)
  - `BBDINC10` (10 Year SC, Non-MVA)
  - `BBDINCM10` (10 Year SC, MVA)

## Data Structure
The final JSON output (`pathway_rates_extracted.json`) follows this hierarchy:
- **Sheet Name**
  - **Agent Code** (e.g., B0851, B1005)
    - **Commission Option** (A, B, C, D)
      - **FYP** (First Year Premium)
        - Commission Class
        - Ratefile
        - age_0_70
        - age_71_75
        - age_76_85
      - **TY2P** (Trails Year 2+)
        - Commission Class
        - Ratefile
        - age_0_70_durations_2_to_99
        - age_71_75_durations_2_to_99
        - age_76_85_durations_2_to_99

## Extraction Rules & Logic
- **Precision:** Percentages are extracted with full decimal precision (no rounding).
- **Formatting:** Trailing zeros in percentages are removed for cleanliness (e.g., `6.00%` becomes `6%`).
- **N/A Handling:** Columns or cells marked as "N/A" or empty are automatically converted:
  - Ratefile: `ZERO`
  - Rates: `0%`
- **Agent Code Cleanup:** Agent codes with descriptive text (e.g., "B0830 (ZERO Rates)") are truncated to their primary ID ("B0830").

## Automation
A Python script (`extract_pathway_rates.py`) was developed to perform this extraction. 
- **Requirements:** `pandas`, `openpyxl`.
- **Execution:** Run with Python 3.x using the following command:
  ```bash
  python extract_pathway_rates.py
  ```

## Validation Results
Final verification was performed by comparing values for Agent Code `B0850` in the `BBDINC07` sheet. The JSON output perfectly matches the Excel source values, including the correct conversion of decimal values to formatted percentage strings.

---
*Documentation generated on Tuesday, April 7, 2026.*
