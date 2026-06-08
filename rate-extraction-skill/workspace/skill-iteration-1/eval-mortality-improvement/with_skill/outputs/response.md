# Generating 2029 Mortality Rates from Base Mortality and Improvement Scale

## Format Identification

This is a **Mortality Improvement** file. The source workbook `2024 Annuitization Mortality with Improvement.xlsx` contains two sheets -- `Base_Mortality_Rate` and `Mortality_Improvement_Scale` -- which matches the Mortality Improvement format family. The task is to project mortality rates forward to issue year 2029 by applying annual improvement factors to the base mortality table.

## Formula Explanation

The mortality improvement formula projects base mortality rates (calibrated to 2012) forward in time by compounding an annual improvement factor. Here is how it works:

### Inputs

1. **Base Mortality Rate**: The un-improved mortality rate for a given attained age and gender, read from the `Base_Mortality_Rate` sheet. This table is calibrated to the year 2012.

2. **Improvement Scale**: The annual rate of mortality improvement for a given attained age and gender, read from the `Mortality_Improvement_Scale` sheet. For example, a scale of 0.015 means mortality improves by 1.5% per year at that age.

3. **Issue Year**: The year the policy is issued. For this task, `issue_year = 2029`.

4. **Improvement Base Year**: A fixed constant of **2012**. This is the year to which the base mortality table is calibrated.

### Calculation Steps

For each combination of issue age (40-120), duration (1-80), and gender (Male, Female):

**Step 1: Compute the attained age**
```
attained_age = issue_age + duration - 1
```
The attained age is the policyholder's actual age at the start of the given policy duration. For example, if someone was issued a policy at age 50 and we are looking at duration 5, their attained age is 50 + 5 - 1 = 54.

**Step 2: Look up the base rate and improvement scale for the attained age**
```
base_rate = base_mortality_rate[attained_age]   (from the Base_Mortality_Rate sheet)
scale     = improvement_scale[attained_age]     (from the Mortality_Improvement_Scale sheet)
```
If the attained age exceeds the range in the base rate table, the final rate is 0.0. If an improvement scale value is missing, default to 0.01 (1%).

**Step 3: Compute years of improvement**
```
years_of_improvement = (issue_year + duration - 1) - 2012
```
This represents how many years of mortality improvement have accumulated from the base year (2012) to the calendar year corresponding to the given duration. For issue year 2029 and duration 1: years = (2029 + 1 - 1) - 2012 = 17.

**Step 4: Apply the improvement formula**
```
final_rate = base_rate * (1 - scale) ^ years_of_improvement
```
Each year of improvement compounds, reducing the mortality rate. The factor `(1 - scale)` is raised to the power of the number of improvement years.

### Worked Example

For issue_year=2029, issue_age=50, duration=5:
```
attained_age         = 50 + 5 - 1 = 54
years_of_improvement = (2029 + 5 - 1) - 2012 = 21
```
If base_rate[54] = 0.003 and scale[54] = 0.015:
```
final_rate = 0.003 * (1 - 0.015) ^ 21
           = 0.003 * 0.985 ^ 21
           = 0.003 * 0.7278
           = 0.002183
```

## Output Format

The output follows the standard mortality improvement schema:

| Column    | Value                                           |
|-----------|-------------------------------------------------|
| Rate ID   | `"2029IA"`                                      |
| Rate Type | `"PM"` (per-mille mortality)                    |
| Age       | Issue age (40-120)                              |
| Gender    | `"Male"` or `"Female"`                          |
| Band      | `1`                                             |
| UW Class  | `"S"` (Standard)                                |
| Duration  | 1-80                                            |
| Rate      | Calculated final rate (full precision float)    |

The output file is `2029_Age Duration.xlsx` with a single sheet named `2029_Age Duration`. Each gender produces 81 ages x 80 durations = 6,480 rows. Both genders together yield **12,960 rows**.

## Python Code

```python
import pandas as pd
import openpyxl
import os
import sys

def generate_2029_mortality_rates(source_file=None):
    """
    Generate 2029 mortality rates by applying the mortality improvement scale
    to the base mortality table from the 2024 Annuitization workbook.
    
    The base mortality table is calibrated to 2012. The improvement formula
    compounds annual improvement from 2012 to the calendar year of each
    policy duration.
    """
    
    # --- Configuration ---
    issue_year = 2029
    improvement_base_year = 2012
    rate_id = f"{issue_year}IA"
    output_file = f"{issue_year}_Age Duration.xlsx"
    sheet_name = f"{issue_year}_Age Duration"
    
    if source_file is None:
        source_file = r"c:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\rate extraction\Data\2024 Annuitization Mortality with Improvement.xlsx"
    
    if not os.path.exists(source_file):
        print(f"Error: Source file not found: {source_file}")
        sys.exit(1)
    
    print(f"Reading base data from: {source_file}...")
    wb = openpyxl.load_workbook(source_file, data_only=True)
    
    # --- 1. Extract Base Mortality Rates (Male & Female) ---
    # Sheet layout (rows 7-127):
    #   Column 1: Age (Male)     Column 2: Base Rate (Male)
    #   Column 5: Age (Female)   Column 6: Base Rate (Female)
    print("Extracting base mortality rates (Male & Female)...")
    sheet_base = wb['Base_Mortality_Rate']
    base_rates = {'Male': {}, 'Female': {}}
    
    for r in range(7, 128):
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
    
    print(f"  Male base rates: {len(base_rates['Male'])} ages loaded")
    print(f"  Female base rates: {len(base_rates['Female'])} ages loaded")
    
    # --- 2. Extract Improvement Scales (Male & Female) ---
    # Sheet layout (rows 6-126):
    #   Column 1: Age
    #   Column 2: Male Scale (decimal, e.g., 0.01 = 1%)
    #   Column 3: Female Scale
    print("Extracting improvement scales (Male & Female)...")
    sheet_scale = wb['Mortality_Improvement_Scale']
    imp_scales = {'Male': {}, 'Female': {}}
    
    for r in range(6, 127):
        age = sheet_scale.cell(row=r, column=1).value
        scale_m = sheet_scale.cell(row=r, column=2).value
        scale_f = sheet_scale.cell(row=r, column=3).value
        if age is not None:
            age_int = int(age)
            imp_scales['Male'][age_int] = float(scale_m) if scale_m is not None else 0.01
            imp_scales['Female'][age_int] = float(scale_f) if scale_f is not None else 0.01
    
    print(f"  Male improvement scales: {len(imp_scales['Male'])} ages loaded")
    print(f"  Female improvement scales: {len(imp_scales['Female'])} ages loaded")
    
    # --- 3. Calculate Projected Mortality Rates ---
    # Formula:
    #   attained_age = issue_age + duration - 1
    #   years_of_improvement = (issue_year + duration - 1) - improvement_base_year
    #   final_rate = base_rate[attained_age] * (1 - scale[attained_age]) ^ years_of_improvement
    print(f"Calculating rates for {issue_year} (Male & Female)...")
    rows = []
    
    for gender in ['Male', 'Female']:
        gender_base = base_rates[gender]
        gender_scale = imp_scales[gender]
        
        for issue_age in range(40, 121):  # Ages 40 to 120
            for duration in range(1, 81):  # Durations 1 to 80
                attained_age = issue_age + duration - 1
                
                if attained_age in gender_base:
                    base_rate = gender_base[attained_age]
                    scale = gender_scale.get(attained_age, 0.01)  # Default 1% if missing
                    
                    years_imp = (issue_year + duration - 1) - improvement_base_year
                    final_rate = base_rate * ((1 - scale) ** years_imp)
                else:
                    final_rate = 0.0
                
                rows.append({
                    'Rate ID': rate_id,
                    'Rate Type': 'PM',
                    'Age': issue_age,
                    'Gender': gender,
                    'Band': 1,
                    'UW Class': 'S',
                    'Duration': duration,
                    'Rate': final_rate
                })
    
    # --- 4. Save Output ---
    df_output = pd.DataFrame(rows)
    print(f"Total records: {len(df_output)}")
    print(f"Saving to {output_file}...")
    df_output.to_excel(output_file, sheet_name=sheet_name, index=False)
    print(f"Done! Created {output_file} with sheet '{sheet_name}'.")
    
    # --- 5. Spot-check validation ---
    print("\n--- Spot Check ---")
    sample = df_output[(df_output['Age'] == 50) & (df_output['Duration'] == 1) & (df_output['Gender'] == 'Male')]
    if not sample.empty:
        r = sample.iloc[0]
        att_age = 50
        yrs = (issue_year + 1 - 1) - improvement_base_year
        print(f"  Male, Age 50, Duration 1:")
        print(f"    Attained age = {att_age}")
        print(f"    Years of improvement = {yrs}")
        print(f"    Rate = {r['Rate']}")
    
    sample_f = df_output[(df_output['Age'] == 65) & (df_output['Duration'] == 10) & (df_output['Gender'] == 'Female')]
    if not sample_f.empty:
        r = sample_f.iloc[0]
        att_age = 65 + 10 - 1
        yrs = (issue_year + 10 - 1) - improvement_base_year
        print(f"  Female, Age 65, Duration 10:")
        print(f"    Attained age = {att_age}")
        print(f"    Years of improvement = {yrs}")
        print(f"    Rate = {r['Rate']}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description='Generate 2029 mortality rates with improvement.')
    parser.add_argument('--source', type=str, default=None, help='Path to source Excel workbook')
    args = parser.parse_args()
    generate_2029_mortality_rates(args.source)
```

## How to Run

Save the code above as `generate_2029.py` and run:

```bash
python generate_2029.py
```

Or specify a custom source file path:

```bash
python generate_2029.py --source "path/to/2024 Annuitization Mortality with Improvement.xlsx"
```

The script will produce `2029_Age Duration.xlsx` containing 12,960 rows (6,480 per gender) in the standard output format.

## Summary of Key Parameters for 2029

| Parameter              | Value   |
|------------------------|---------|
| Issue Year             | 2029    |
| Improvement Base Year  | 2012    |
| Rate ID                | 2029IA  |
| Issue Ages             | 40-120  |
| Durations              | 1-80    |
| Genders                | Male, Female |
| Total Output Rows      | 12,960  |
| Output File            | `2029_Age Duration.xlsx` |
| Output Sheet           | `2029_Age Duration` |
