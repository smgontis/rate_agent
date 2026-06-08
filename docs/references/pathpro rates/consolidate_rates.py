import json
import openpyxl
import re

def format_percentage(val):
    if val is None or val == 'N/A':
        return '0%'
    try:
        # Convert to float if it's not already
        num = float(val)
        if num == 0:
            return '0%'
        
        # Check if it's already a percentage (e.g. 0.06 for 6%)
        # The sheet seems to have decimals like 0.001, 0.0038, 0.06 etc.
        # But wait, looking at the previous output:
        # "V58" value is 0.001 (which is 0.1%?)
        # "Y63" value is 0.005 (which is 0.5%?)
        # Usually in these sheets, 0.06 means 6%.
        # Let's multiply by 100.
        
        percent = num * 100
        # Format to string, no rounding, strip trailing zeros
        s = f"{percent:.10f}".rstrip('0').rstrip('.')
        return s + '%'
    except (ValueError, TypeError):
        return '0%'

def extract_agent_code(val):
    if val is None:
        return None
    s = str(val).strip()
    if not s:
        return None
    # Extract first part before space or parenthesis
    match = re.match(r'^([^\s\(]+)', s)
    if match:
        return match.group(1)
    return s

def process_sheet(sheet):
    data = {}
    
    # Identify Agent Codes and their columns
    agent_cols = {}
    for col in range(2, sheet.max_column + 1):
        cell_val = sheet.cell(row=1, column=col).value
        code = extract_agent_code(cell_val)
        if code:
            agent_cols[code] = col
    
    for code, col in agent_cols.items():
        data[code] = {}
        
        options = {
            'A': {'fyp_rows': (5, 9), 'ty2p_rows': (12, 16)},
            'B': {'fyp_rows': (21, 25), 'ty2p_rows': (28, 32)},
            'C': {'fyp_rows': (37, 41), 'ty2p_rows': (44, 48)},
            'D': {'fyp_rows': (54, 58), 'ty2p_rows': (61, 65)}
        }
        
        for opt_name, rows in options.items():
            opt_data = {}
            
            # FYP
            fyp_start, fyp_end = rows['fyp_rows']
            comm_class = sheet.cell(row=fyp_start, column=col).value
            ratefile = sheet.cell(row=fyp_start + 1, column=col).value
            
            if ratefile is None or ratefile == 'N/A':
                ratefile = 'ZERO'
            
            opt_data['FYP'] = {
                'Commission Class': comm_class if comm_class else 'N/A',
                'Ratefile': ratefile,
                'age_0_70': format_percentage(sheet.cell(row=fyp_start + 2, column=col).value),
                'age_71_75': format_percentage(sheet.cell(row=fyp_start + 3, column=col).value),
                'age_76_85': format_percentage(sheet.cell(row=fyp_start + 4, column=col).value)
            }
            
            # TY2P
            ty2p_start, ty2p_end = rows['ty2p_rows']
            comm_class_ty2p = sheet.cell(row=ty2p_start, column=col).value
            ratefile_ty2p = sheet.cell(row=ty2p_start + 1, column=col).value
            
            if ratefile_ty2p is None or ratefile_ty2p == 'N/A':
                ratefile_ty2p = 'ZERO'
                
            opt_data['TY2P'] = {
                'Commission Class': comm_class_ty2p if comm_class_ty2p else 'N/A',
                'Ratefile': ratefile_ty2p,
                'age_0_70_durations_2_to_99': format_percentage(sheet.cell(row=ty2p_start + 2, column=col).value),
                'age_71_75_durations_2_to_99': format_percentage(sheet.cell(row=ty2p_start + 3, column=col).value),
                'age_76_85_durations_2_to_99': format_percentage(sheet.cell(row=ty2p_start + 4, column=col).value)
            }
            
            data[code][opt_name] = opt_data
            
    return data

def main():
    filepath = r'C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\pathway rate file\Pathways_BD Deal Code Roadmap_Updated Rates_03272026 2.xlsx'
    wb = openpyxl.load_workbook(filepath, data_only=True)
    
    sheets_to_process = ['BBDINC07', 'BBDINCM07', 'BBDINC10', 'BBDINCM10']
    final_output = {}
    
    for sheet_name in sheets_to_process:
        if sheet_name in wb.sheetnames:
            print(f"Processing sheet: {sheet_name}")
            final_output[sheet_name] = process_sheet(wb[sheet_name])
        else:
            print(f"Sheet {sheet_name} not found in workbook.")
            
    output_path = r'C:\Users\sm_gontis\OneDrive - EXLService.com (I) Pvt. Ltd\Desktop\pathway rate file\pathway_rates_extracted.json'
    with open(output_path, 'w') as f:
        json.dump(final_output, f, indent=2)
    print(f"Successfully saved to {output_path}")

if __name__ == "__main__":
    main()
