import os
import pandas as pd
from pathlib import Path

# Define the target agent codes
AGENT_CODES = ['B0851', 'B0850', 'B0841', 'B0840', 'B0830', 'B0820', 'B0810', 'B0805']

# Define the sheets to process
SHEETS = ['BBDINC07', 'BBDINCM07', 'BBDINC10', 'BBDINCM10']

# Base paths
BASE_PATH = r'c:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\pathway rate file'
ISSUE_AGE_PATH = os.path.join(BASE_PATH, 'Issue_Age')
AGE_DURATION_PATH = os.path.join(BASE_PATH, 'Age_Duration')
OUTPUT_PATH = BASE_PATH

def consolidate_issue_age():
    """Consolidate all Issue_Age CSV files for target agent codes"""
    consolidated_data = []

    for sheet in SHEETS:
        sheet_path = os.path.join(ISSUE_AGE_PATH, sheet)
        if not os.path.exists(sheet_path):
            print(f"Warning: Sheet path {sheet_path} not found. Skipping.")
            continue

        for agent_code in AGENT_CODES:
            agent_path = os.path.join(sheet_path, agent_code)
            if not os.path.exists(agent_path):
                print(f"Warning: Agent code {agent_code} not found in {sheet}. Skipping.")
                continue

            # Find all CSV files for this agent in this sheet
            csv_files = [f for f in os.listdir(agent_path) if f.endswith('.csv')]

            for csv_file in csv_files:
                file_path = os.path.join(agent_path, csv_file)
                try:
                    df = pd.read_csv(file_path)
                    consolidated_data.append(df)
                    print(f"Processed: {sheet}/{agent_code}/{csv_file}")
                except Exception as e:
                    print(f"Error reading {file_path}: {e}")

    if consolidated_data:
        result_df = pd.concat(consolidated_data, ignore_index=True)
        output_file = os.path.join(OUTPUT_PATH, 'Issue_Age_Consolidated.csv')
        result_df.to_csv(output_file, index=False)
        print(f"\n[SUCCESS] Issue_Age consolidated file created: {output_file}")
        print(f"  Total records: {len(result_df)}")
    else:
        print("No data found for consolidation.")

def consolidate_age_duration():
    """Consolidate all Age_Duration CSV files for target agent codes"""
    consolidated_data = []

    for sheet in SHEETS:
        sheet_path = os.path.join(AGE_DURATION_PATH, sheet)
        if not os.path.exists(sheet_path):
            print(f"Warning: Sheet path {sheet_path} not found. Skipping.")
            continue

        for agent_code in AGENT_CODES:
            agent_path = os.path.join(sheet_path, agent_code)
            if not os.path.exists(agent_path):
                print(f"Warning: Agent code {agent_code} not found in {sheet}. Skipping.")
                continue

            # Find all CSV files for this agent in this sheet
            csv_files = [f for f in os.listdir(agent_path) if f.endswith('.csv')]

            for csv_file in csv_files:
                file_path = os.path.join(agent_path, csv_file)
                try:
                    df = pd.read_csv(file_path)
                    consolidated_data.append(df)
                    print(f"Processed: {sheet}/{agent_code}/{csv_file}")
                except Exception as e:
                    print(f"Error reading {file_path}: {e}")

    if consolidated_data:
        result_df = pd.concat(consolidated_data, ignore_index=True)
        output_file = os.path.join(OUTPUT_PATH, 'Age_Duration_Consolidated.csv')
        result_df.to_csv(output_file, index=False)
        print(f"\n[SUCCESS] Age_Duration consolidated file created: {output_file}")
        print(f"  Total records: {len(result_df)}")
    else:
        print("No data found for consolidation.")

if __name__ == "__main__":
    print("=" * 70)
    print("CONSOLIDATING ISSUE_AGE FILES")
    print("=" * 70)
    consolidate_issue_age()

    print("\n" + "=" * 70)
    print("CONSOLIDATING AGE_DURATION FILES")
    print("=" * 70)
    consolidate_age_duration()

    print("\n" + "=" * 70)
    print("CONSOLIDATION COMPLETE")
    print("=" * 70)
