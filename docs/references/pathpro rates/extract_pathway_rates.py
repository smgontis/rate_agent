import pandas as pd
import json
import os

def extract_rates(file_path):
    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return

    # Load the workbook
    try:
        xl = pd.ExcelFile(file_path)
    except Exception as e:
        print(f"Error loading Excel file: {e}")
        return

    sheets_to_process = ['BBDINC07', 'BBDINCM07', 'BBDINC10', 'BBDINCM10']
    final_output = {}

    # Define row mappings for metadata and rates (0-indexed for pandas)
    # Row 4 in Excel is index 3 in Pandas
    option_mapping = {
        "A": {"FYP": 3, "TY2P": 10},
        "B": {"FYP": 19, "TY2P": 26},
        "C": {"FYP": 35, "TY2P": 42},
        "D": {"FYP": 52, "TY2P": 59}
    }

    for sheet in sheets_to_process:
        if sheet not in xl.sheet_names:
            print(f"Warning: Sheet {sheet} not found in workbook. Skipping.")
            continue

        df = xl.parse(sheet, header=None)
        sheet_data = {}
        
        # Get Deal Codes from the first row (skipping first column)
        deal_codes = df.iloc[0, 1:].tolist()
        
        for i, raw_code in enumerate(deal_codes):
            if pd.isna(raw_code): continue
            
            # Clean up the agent code name
            agent_code = str(raw_code).split(' ')[0]
            col_idx = i + 1
            
            code_options = {}
            for opt_label, rows in option_mapping.items():
                fyp_start = rows["FYP"]
                ty2p_start = rows["TY2P"]
                
                # Helper function to format percentages safely without rounding
                def format_pct(val):
                    if pd.isna(val) or str(val).strip().upper() == "N/A": return "0%"
                    try:
                        formatted = f"{float(val) * 100:.4f}".rstrip('0').rstrip('.')
                        return f"{formatted}%" if formatted else "0%"
                    except:
                        return "0%"

                # Helper function to format Ratefile
                def format_ratefile(val):
                    if pd.isna(val) or str(val).strip().upper() == "N/A": return "ZERO"
                    return str(val)

                # FYP Data (First Year)
                fyp_data = {
                    "Commission Class": str(df.iloc[fyp_start + 1, col_idx]) if pd.notna(df.iloc[fyp_start + 1, col_idx]) else "N/A",
                    "Ratefile": format_ratefile(df.iloc[fyp_start + 2, col_idx]),
                    "age_0_70": format_pct(df.iloc[fyp_start + 3, col_idx]),
                    "age_71_75": format_pct(df.iloc[fyp_start + 4, col_idx]),
                    "age_76_85": format_pct(df.iloc[fyp_start + 5, col_idx])
                }
                
                # TY2P Data (Trails)
                ty2p_data = {
                    "Commission Class": str(df.iloc[ty2p_start + 1, col_idx]) if pd.notna(df.iloc[ty2p_start + 1, col_idx]) else "N/A",
                    "Ratefile": format_ratefile(df.iloc[ty2p_start + 2, col_idx]),
                    "age_0_70_durations_2_to_99": format_pct(df.iloc[ty2p_start + 3, col_idx]),
                    "age_71_75_durations_2_to_99": format_pct(df.iloc[ty2p_start + 4, col_idx]),
                    "age_76_85_durations_2_to_99": format_pct(df.iloc[ty2p_start + 5, col_idx])
                }
                
                code_options[opt_label] = {
                    "FYP": fyp_data,
                    "TY2P": ty2p_data
                }
            
            sheet_data[agent_code] = code_options
        
        final_output[sheet] = sheet_data

    # Save consolidated output to JSON
    output_filename = 'pathway_rates_extracted.json'
    with open(output_filename, 'w') as f:
        json.dump(final_output, f, indent=2)
    
    print(f"Extraction complete! Data saved to {output_filename}")

if __name__ == "__main__":
    path = r'c:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\pathway rate file\Pathways_BD Deal Code Roadmap_Updated Rates_03272026 2.xlsx'
    extract_rates(path)
