#!/usr/bin/env python3
"""
Test script for MortalityImprovementProcessor (Dual Gender)
"""

import json
import pandas as pd
import io
import os
import sys
from unittest.mock import MagicMock, patch

# Add current directory to path for imports
sys.path.append(os.path.dirname(__file__))

from lambda_function import lambda_handler

def create_sample_mortality_data():
    """Create sample mortality and improvement data with both genders"""
    
    # Base Mortality Rates (Ages 0-120)
    # Col 0: Age M, Col 1: Rate M, Col 2: Age M copy (ignored), Col 3: None, Col 4: Age F, Col 5: Rate F
    data_base = {
        'Age[x]_M': list(range(121)),
        'q x+0_M': [0.001 + (i * 0.0005) for i in range(121)],
        'Age_M_copy': list(range(121)),
        'Empty': [None] * 121,
        'Age[x]_F': list(range(121)),
        'q x+0_F': [0.0008 + (i * 0.0004) for i in range(121)]
    }
    base_rates_df = pd.DataFrame(data_base)
    
    # Mortality Improvement Scale (Ages 0-120)
    # Col 0: Age, Col 1: Male Scale, Col 2: Female Scale
    data_scale = {
        'AttainedAge': list(range(121)),
        'Male': [0.01 for _ in range(121)],
        'Female': [0.008 for _ in range(121)]
    }
    imp_scale_df = pd.DataFrame(data_scale)
    
    return {
        'Base_Mortality_Rate': base_rates_df,
        'Mortality_Improvement_Scale': imp_scale_df
    }

def create_excel_bytes(sheets_dict):
    """Convert dictionary of DataFrames to multi-sheet Excel bytes"""
    buffer = io.BytesIO()
    # We use index=False and startrow=6 to simulate the real file structure
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        for sheet_name, df in sheets_dict.items():
            # Start at row 6 to simulate the header/metadata rows
            df.to_excel(writer, sheet_name=sheet_name, index=False, startrow=6)
    return buffer.getvalue()

@patch('lambda_function.s3_client')
@patch('lambda_function.boto3.client')
def test_mortality_processor(mock_boto3_client, mock_s3_client):
    """Test mortality improvement processor through lambda_handler"""
    print("🧪 Testing Dual-Gender MortalityImprovementProcessor")
    print("=" * 60)
    
    # 1. Setup sample data
    sample_sheets = create_sample_mortality_data()
    excel_bytes = create_excel_bytes(sample_sheets)
    
    # 2. Mock S3 get_object to return our sample Excel
    mock_response = {
        'Body': MagicMock(read=MagicMock(return_value=excel_bytes)),
        'ContentLength': len(excel_bytes)
    }
    mock_s3_client.get_object.return_value = mock_response
    
    # 3. Create lambda event
    event = {
        "uuid": "test-mortality-dual-123",
        "s3_paths": ["s3://test-bucket/input/mortality_base_dual.xlsx"],
        "action": "RateExtraction",
        "client": "TestClient",
        "rate_type": "mortality_improvement",
        "issue_year": 2030
    }
    
    # 4. Call lambda_handler
    print(f"🚀 Calling lambda_handler with issue_year=2030")
    response = lambda_handler(event, None)
    
    # 5. Verify results
    body = json.loads(response['body'])
    if response['statusCode'] == 200:
        result = body['results'][0]
        if result['status'] == 'success':
            print(f"✅ Success! Processor generated records.")
            
            # Verify the number of records (should be 2 genders * 81 ages * 80 durations = 13122? 
            # Wait, our loop is issue_age 40-120 (81) * duration 1-80 (80) = 6480. 
            # 6480 * 2 genders = 12960.
            
            # Check s3_client.put_object call to verify data content
            call_args = mock_s3_client.put_object.call_args
            csv_content = call_args.kwargs['Body']
            df_result = pd.read_csv(io.StringIO(csv_content))
            
            print(f"✅ Total Records Generated: {len(df_result)}")
            print(f"✅ Genders in Output: {df_result['Gender'].unique().tolist()}")
            
            assert len(df_result) == 12960
            assert set(df_result['Gender'].unique()) == {'Male', 'Female'}
            
            # Check a female rate specifically
            female_rates = df_result[df_result['Gender'] == 'Female']
            print(f"✅ Female records count: {len(female_rates)}")
            assert len(female_rates) == 6480
            
            print(f"✅ Sample Female Rate (Age 40, Dur 1): {female_rates.iloc[0]['Rate']}")
    else:
        print(f"❌ Error: {body.get('error')}")
        raise Exception("Test Failed")

if __name__ == "__main__":
    try:
        test_mortality_processor()
        print("\n✨ Dual-Gender Test completed successfully!")
    except Exception as e:
        print(f"\n❌ Test failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
