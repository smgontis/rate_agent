# Generating 2029 Mortality Rates from Base Mortality and Improvement Scale

## Overview

The goal is to produce projected mortality rates for **issue year 2029** by applying a mortality improvement scale to base mortality rates. The source workbook `2024 Annuitization Mortality with Improvement.xlsx` contains two key sheets:

1. **Base_Mortality_Rate** -- contains static (base year) mortality rates by age for both Male and Female.
2. **Mortality_Improvement_Scale** -- contains annual improvement factors by age for both Male and Female.

---

## Formula Explanation

### Concept

Mortality improvement modeling assumes that mortality rates decrease over time due to medical advances, lifestyle improvements, etc. Starting from a base mortality rate observed in a reference year, you project forward by compounding an annual improvement factor.

### The Projection Formula

```
Projected_Rate(age, duration) = Base_Rate(attained_age) * (1 - Improvement_Scale(attained_age)) ^ N
```

Where:

| Variable | Definition |
|---|---|
| **Issue Age** | The age at which the annuity policy is issued (ranges from 40 to 120). |
| **Duration** | The number of years since policy issue (ranges from 1 to 80). |
| **Attained Age** | `Issue_Age + Duration - 1` -- the actual age of the individual at a given duration. |
| **Base_Rate(attained_age)** | The base (2012-era) mortality rate `q(x)` for the attained age, read from the `Base_Mortality_Rate` sheet. |
| **Improvement_Scale(attained_age)** | The annual improvement factor for that attained age, read from the `Mortality_Improvement_Scale` sheet. For example, a value of 0.01 means mortality improves by 1% per year. |
| **N (years of improvement)** | `(Issue_Year + Duration - 1) - Improvement_Base_Year`. The improvement base year is **2012**. This counts how many years of compounded improvement are applied. |
| **Issue_Year** | The target year -- in this case **2029**. |

### Worked Example

For a **Male**, Issue Age = 65, Duration = 1, in issue year 2029:

- Attained Age = 65 + 1 - 1 = **65**
- N = (2029 + 1 - 1) - 2012 = **17 years**
- Projected Rate = Base_Rate(65) * (1 - Improvement_Scale(65))^17

If `Base_Rate(65) = 0.01200` and `Improvement_Scale(65) = 0.01`:

```
Projected Rate = 0.01200 * (1 - 0.01)^17
               = 0.01200 * (0.99)^17
               = 0.01200 * 0.84308
               = 0.010117 (approximately)
```

### Source Workbook Layout

**Base_Mortality_Rate sheet:**
- Row 7 onward contains data (rows 1-6 are headers).
- Column A = Age (Male), Column B = Rate (Male).
- Column E = Age (Female), Column F = Rate (Female).
- Ages range from 0 to 120.

**Mortality_Improvement_Scale sheet:**
- Row 6 onward contains data (rows 1-5 are headers).
- Column A = Age, Column B = Male improvement scale, Column C = Female improvement scale.
- Ages range from 0 to 120.

---

## Python Code

```python
import pandas as pd
import openpyxl
import os
import argparse

def generate_2029_mortality_rates(source_file=None, output_file=None):
    """
    Generate 2029 projected mortality rates for both Male and Female
    from the base mortality rates and mortality improvement scale.

    Formula:
        Projected_Rate = Base_Rate(attained_age) * (1 - Improvement_Scale(attained_age)) ^ N
        where N = (issue_year + duration - 1) - improvement_base_year

    Parameters
    ----------
    source_file : str, optional
        Path to the source workbook. Defaults to the standard location.
    output_file : str, optional
        Path for the output Excel file. Defaults to '2029_Age Duration.xlsx'.
    """

    # -------------------------------------------------------------------------
    # Configuration
    # -------------------------------------------------------------------------
    issue_year = 2029
    improvement_base_year = 2012  # The year the base mortality rates correspond to
    age_range = range(40, 121)    # Issue ages: 40 through 120
    duration_range = range(1, 81) # Durations: 1 through 80

    if source_file is None:
        source_file = (
            r'c:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd'
            r'\Desktop\rate extraction\Data'
            r'\2024 Annuitization Mortality with Improvement.xlsx'
        )

    if output_file is None:
        output_file = '2029_Age Duration.xlsx'

    sheet_name = '2029_Age Duration'

    # -------------------------------------------------------------------------
    # Validate source file exists
    # -------------------------------------------------------------------------
    if not os.path.exists(source_file):
        print(f"Error: Source file not found: {source_file}")
        return

    # -------------------------------------------------------------------------
    # Load workbook
    # -------------------------------------------------------------------------
    print(f"Reading base data from: {source_file}...")
    try:
        wb = openpyxl.load_workbook(source_file, data_only=True)
    except Exception as e:
        print(f"Error loading workbook: {e}")
        return

    # -------------------------------------------------------------------------
    # 1. Extract Base Mortality Rates (Male & Female)
    #    Sheet: Base_Mortality_Rate
    #    Male:   Column A (age), Column B (rate) -- rows 7 to 127
    #    Female: Column E (age), Column F (rate) -- rows 7 to 127
    # -------------------------------------------------------------------------
    print("Extracting base mortality rates (Male & Female)...")
    sheet_base = wb['Base_Mortality_Rate']
    base_rates = {'Male': {}, 'Female': {}}

    for r in range(7, 128):  # rows 7 through 127 (ages 0-120)
        # Male
        age_m = sheet_base.cell(row=r, column=1).value
        rate_m = sheet_base.cell(row=r, column=2).value
        if age_m is not None:
            base_rates['Male'][int(age_m)] = float(rate_m) if rate_m is not None else 0.0

        # Female
        age_f = sheet_base.cell(row=r, column=5).value
        rate_f = sheet_base.cell(row=r, column=6).value
        if age_f is not None:
            base_rates['Female'][int(age_f)] = float(rate_f) if rate_f is not None else 0.0

    print(f"  Loaded {len(base_rates['Male'])} male and {len(base_rates['Female'])} female base rates.")

    # -------------------------------------------------------------------------
    # 2. Extract Improvement Scales (Male & Female)
    #    Sheet: Mortality_Improvement_Scale
    #    Column A = Age, Column B = Male scale, Column C = Female scale
    #    Data starts at row 6
    # -------------------------------------------------------------------------
    print("Extracting improvement scales (Male & Female)...")
    sheet_scale = wb['Mortality_Improvement_Scale']
    imp_scales = {'Male': {}, 'Female': {}}

    for r in range(6, 127):  # rows 6 through 126 (ages 0-120)
        age = sheet_scale.cell(row=r, column=1).value
        scale_m = sheet_scale.cell(row=r, column=2).value
        scale_f = sheet_scale.cell(row=r, column=3).value
        if age is not None:
            age_int = int(age)
            imp_scales['Male'][age_int] = float(scale_m) if scale_m is not None else 0.01
            imp_scales['Female'][age_int] = float(scale_f) if scale_f is not None else 0.01

    print(f"  Loaded {len(imp_scales['Male'])} male and {len(imp_scales['Female'])} female improvement scales.")

    # -------------------------------------------------------------------------
    # 3. Calculate Projected 2029 Mortality Rates
    #
    #    For each (gender, issue_age, duration):
    #      attained_age = issue_age + duration - 1
    #      N = (issue_year + duration - 1) - improvement_base_year
    #      projected_rate = base_rate(attained_age) * (1 - improvement_scale(attained_age))^N
    # -------------------------------------------------------------------------
    print(f"Calculating projected mortality rates for {issue_year} (Male & Female)...")
    rows = []

    for gender in ['Male', 'Female']:
        gender_base = base_rates[gender]
        gender_scale = imp_scales[gender]

        for issue_age in age_range:
            for duration in duration_range:
                attained_age = issue_age + duration - 1

                if attained_age in gender_base:
                    base_rate = gender_base[attained_age]
                    scale = gender_scale.get(attained_age, 0.01)  # Default 1% if missing

                    # Number of years of improvement from base year to calendar year at this duration
                    years_of_improvement = (issue_year + duration - 1) - improvement_base_year

                    # Apply compounded improvement
                    projected_rate = base_rate * ((1 - scale) ** years_of_improvement)
                else:
                    projected_rate = 0.0

                rows.append({
                    'Rate ID': f'{issue_year}IA',
                    'Rate Type': 'PM',
                    'Age': issue_age,
                    'Gender': gender,
                    'Band': 1,
                    'UW Class': 'S',
                    'Duration': duration,
                    'Rate': projected_rate
                })

    # -------------------------------------------------------------------------
    # 4. Save Output
    # -------------------------------------------------------------------------
    df_output = pd.DataFrame(rows)
    print(f"Saving {len(df_output)} records to {output_file}...")

    try:
        df_output.to_excel(output_file, sheet_name=sheet_name, index=False)
        print(f"Done! Created '{output_file}' with sheet '{sheet_name}'.")
    except Exception as e:
        print(f"Error saving to Excel: {e}")

    return df_output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description='Generate 2029 projected mortality rates (Male & Female).'
    )
    parser.add_argument(
        '--source', type=str, default=None,
        help='Path to the source Excel workbook (optional).'
    )
    parser.add_argument(
        '--output', type=str, default=None,
        help='Path for the output Excel file (optional).'
    )

    args = parser.parse_args()
    generate_2029_mortality_rates(source_file=args.source, output_file=args.output)
```

---

## How to Run

```bash
# Default paths (source from Data folder, output to current directory)
python generate_2029_mortality_rates.py

# Custom paths
python generate_2029_mortality_rates.py --source "path/to/source.xlsx" --output "path/to/output.xlsx"
```

---

## Output Format

The output Excel file `2029_Age Duration.xlsx` contains a single sheet `2029_Age Duration` with these columns:

| Column | Description | Example |
|---|---|---|
| Rate ID | Identifier for the rate set | `2029IA` |
| Rate Type | Type of rate | `PM` |
| Age | Issue age | 40-120 |
| Gender | Male or Female | `Male` |
| Band | Band number | 1 |
| UW Class | Underwriting class | `S` |
| Duration | Policy duration in years | 1-80 |
| Rate | Projected mortality rate | 0.001234 |

**Total records:** 81 ages x 80 durations x 2 genders = **12,960 records**

---

## Key Assumptions

1. **Improvement base year is 2012.** The base mortality rates in the workbook correspond to 2012 mortality levels. All improvement is compounded forward from that year.

2. **Attained age model.** The mortality rate for a given (issue age, duration) pair is looked up using the attained age (`issue_age + duration - 1`), not the issue age alone.

3. **Calendar year for improvement.** The calendar year at which mortality is evaluated is `issue_year + duration - 1`. For duration 1 in 2029, the calendar year is 2029; for duration 2, it is 2030; and so on.

4. **Default improvement scale.** If an improvement scale is missing for a particular age, a default of 1% (0.01) is used.

5. **Ages beyond 120.** If the attained age exceeds the range of available base rates (i.e., beyond age 120), the projected rate defaults to 0.0.
