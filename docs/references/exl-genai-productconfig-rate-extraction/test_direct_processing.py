#!/usr/bin/env python3
"""
Lambda Direct Processing Test (No S3)
=====================================
"""

import json
import pandas as pd
import io
import sys
import os
sys.path.append('.')

from lambda_function import process_excel_file_new_format, process_csv_file_new_format
from data_type_identifier import DataTypeIdentifier

def test_direct_processing():
    """Test lambda processing functions directly without S3"""
    print("🔬 Direct Lambda Processing Test")
    print("=" * 50)
    
    # Test CFO A100 Excel Processing
    print("\n1. Testing CFO A100 Excel Processing...")
    
    # Create sample A100 data
    a100_df = pd.DataFrame({
        'Plan': ['123', '456'],
        'Age': [25, 30],
        'Male': [10.50, 12.00],
        'Female': [9.80, 11.20]
    })
    
    # Convert to Excel bytes
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        a100_df.to_excel(writer, sheet_name='Sheet1', index=False)
    excel_bytes = buffer.getvalue()
    
    # Test processing
    try:
        result = process_excel_file_new_format(
            excel_bytes,
            'CFO_A100_test.xlsx',
            's3://test/CFO_A100_test.xlsx',
            'test-uuid',
            'age_duration'
        )
        
        print(f"   Status: {result['status']}")
        if result['status'] == 'success':
            print(f"   Sheets processed: {len(result['structured_data'])}")
            if result['structured_data']:
                sheet_data = result['structured_data'][0]
                print(f"   Processor: {sheet_data.get('processor_used')}")
                print(f"   Records: {sheet_data.get('output_records', 0)}")
                print("   ✅ CFO A100 processing working")
        else:
            print(f"   Error: {result.get('error')}")
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
    
    # Test CFO C100 CSV Processing
    print("\n2. Testing CFO C100 CSV Processing...")
    
    c100_df = pd.DataFrame({
        'Age': [0, 1],
        'Band': [0, 0],
        'Gender': ['M', 'F'],
        'Male Discount 0': [5.70, 5.81],
        'Female Discount 0': [5.06, 5.12],
        'PFD-DISC-1': [0.02, 0.03],
        'NS-DISC-1': [0.02, 0.03]
    })
    
    csv_content = c100_df.to_csv(index=False)
    
    try:
        result = process_csv_file_new_format(
            csv_content,
            'CFO_C100_test.csv',
            's3://test/CFO_C100_test.csv',
            'test-uuid',
            'age_duration'
        )
        
        print(f"   Status: {result['status']}")
        if result['status'] == 'success':
            print(f"   Processor: {result.get('processor_used')}")
            print(f"   Records: {result.get('output_records', 0)}")
            print("   ✅ CFO C100 CSV processing working")
        else:
            print(f"   Error: {result.get('error')}")
            
    except Exception as e:
        print(f"   ❌ Exception: {str(e)}")
    
    # Test Data Type Detection
    print("\n3. Testing Data Type Detection...")
    
    identifier = DataTypeIdentifier()
    
    test_cases = [
        (a100_df, 'CFO A100'),
        (c100_df, 'CFO C100'),
        (pd.DataFrame({'Discount': [0.1], 'Discount .1': [0.2]}), 'CFO B100'),
        (pd.DataFrame({'FullPlan': ['123'], 'GP_BASIC_PREM': [10], 'GP_PFD_DISC': [0.1]}), 'CFO DB2')
    ]
    
    for test_df, name in test_cases:
        detected = identifier.identify_data_type_from_dataframe(test_df)
        print(f"   {name}: {detected} {'✅' if detected == 'cfo' else '❌'}")

if __name__ == "__main__":
    test_direct_processing()