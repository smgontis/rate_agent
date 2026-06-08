#!/usr/bin/env python3
"""
Lambda Function Local Test Runner
=================================

Test the lambda function locally with sample CFO data before AWS deployment.
"""

import json
import base64
import pandas as pd
import io
from lambda_function import lambda_handler

def create_sample_cfo_data():
    """Create sample CFO data for testing"""
    
    # CFO A100 Sample Data
    a100_data = pd.DataFrame({
        'Plan': ['123', '456', '789'],
        'Age': [25, 30, 35],
        'Male': [10.50, 12.00, 14.25],
        'Female': [9.80, 11.20, 13.45]
    })
    
    # CFO C100 Sample Data  
    c100_data = pd.DataFrame({
        'Age': [0, 1, 2],
        'Band': [0, 0, 1], 
        'Gender': ['M', 'F', 'M'],
        'Male Discount 0': [5.70, 5.81, 6.12],
        'Female Discount 0': [5.06, 5.12, 5.45],
        'PFD-DISC-1': [0.02, 0.03, 0.04],
        'NS-DISC-1': [0.02, 0.03, 0.04]
    })
    
    return {
        'cfo_a100': a100_data,
        'cfo_c100': c100_data
    }

def create_excel_bytes(df, sheet_name='Sheet1'):
    """Convert DataFrame to Excel bytes for lambda input"""
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
    return buffer.getvalue()

def test_lambda_locally():
    """Test lambda function locally"""
    print("🧪 Testing Lambda Function Locally")
    print("=" * 50)
    
    sample_data = create_sample_cfo_data()
    
    for file_type, df in sample_data.items():
        print(f"\n📋 Testing {file_type.upper()}...")
        
        # Create Excel file in memory
        excel_bytes = create_excel_bytes(df)
        excel_b64 = base64.b64encode(excel_bytes).decode('utf-8')
        
        # Create lambda event
        event = {
            "uuid": f"test-{file_type}-123",
            "s3_paths": [f"s3://test-bucket/input/{file_type}.xlsx"],
            "action": "RateExtraction",
            "client": "TestClient",
            "file_contents": {
                f"{file_type}.xlsx": excel_b64
            }
        }
        
        # Create lambda context (mock)
        class MockContext:
            def __init__(self):
                self.function_name = "test-function"
                self.memory_limit_in_mb = 512
                self.invoked_function_arn = "arn:aws:lambda:us-east-1:123456789:function:test"
                
        context = MockContext()
        
        try:
            # Call lambda handler
            response = lambda_handler(event, context)
            
            print(f"   Status Code: {response['statusCode']}")
            
            if response['statusCode'] == 200:
                body = json.loads(response['body']) if isinstance(response['body'], str) else response['body']
                
                if 'results' in body and len(body['results']) > 0:
                    result = body['results'][0]
                    print(f"   ✅ File: {result['file']}")
                    print(f"   ✅ Status: {result['status']}")
                    
                    if 'structured_data' in result:
                        structured = result['structured_data']
                        if isinstance(structured, list) and len(structured) > 0:
                            sheet_data = structured[0]
                            print(f"   ✅ Processor: {sheet_data.get('processor_used', 'Unknown')}")
                            print(f"   ✅ Records: {sheet_data.get('output_records', 'Unknown')}")
                        
                else:
                    print(f"   ❌ No results in response")
                    print(f"   Error: {body.get('error', 'Unknown error')}")
            else:
                print(f"   ❌ Failed with status {response['statusCode']}")
                body = json.loads(response['body']) if isinstance(response['body'], str) else response['body']
                print(f"   Error: {body.get('error', 'Unknown error')}")
                
        except Exception as e:
            print(f"   ❌ Exception: {str(e)}")

def create_test_event_file():
    """Create a test event file for AWS testing"""
    sample_data = create_sample_cfo_data()
    
    # Create test event for CFO A100
    a100_excel = create_excel_bytes(sample_data['cfo_a100'])
    a100_b64 = base64.b64encode(a100_excel).decode('utf-8')
    
    test_event = {
        "uuid": "test-cfo-a100-456",
        "s3_paths": ["s3://your-input-bucket/test/CFO_A100_sample.xlsx"],
        "action": "RateExtraction", 
        "client": "TestClient",
        "file_contents": {
            "CFO_A100_sample.xlsx": a100_b64
        }
    }
    
    # Save test event to file
    with open('test_event.json', 'w') as f:
        json.dump(test_event, f, indent=2)
    
    print("📄 Created test_event.json for AWS Lambda testing")
    print("   Use this file to test in AWS Lambda console")

if __name__ == "__main__":
    print("🚀 Lambda CFO Testing Suite")
    print("=" * 60)
    
    # Test 1: Local Testing
    test_lambda_locally()
    
    print("\n" + "=" * 60)
    
    # Test 2: Create AWS Test Event  
    create_test_event_file()
    
    print("\n🎉 Local testing complete!")
    print("📁 Check test_event.json for AWS Lambda console testing")