#!/usr/bin/env python3
"""
AWS Lambda Function for S3-Triggered Data Type Identification and Processing
===========================================================================

This Lambda function processes specific S3 files provided in the event payload.
It downloads files from S3, processes them, and uploads the results back to S3.
Supports HVWL_CV_Codes, GLWB210, and GLWB320 data formats.
Handles both CSV and Excel files with multiple sheets.

Input Format:
{
    "uuid": "",
    "s3_paths": ["s3://bucket/path/to/file.xlsx"],
    "action": "RateExtraction",
    "client": "PathPRO"
}

Output Format:
{
    "statusCode": 200,
    "body": {
        "results": [
            {
                "file": "filename.xlsx",
                "status": "success",
                "structured_data": {
                    "tab or csv": "sheet_name",
                    "processor_used": "HVWLCVProcessor",
                    "s3_processed_path": "s3://bucket/output/path"
                }
            }
        ],
        "summary": {
            "total": 1,
            "successful": 1,
            "failed": 0,
            "processing_time": 12.345,
            "timestamp": "2025-08-27T10:30:00.000000"
        }
    }
}

Author: Data Transformation Script for AWS Lambda
Date: August 2025
"""

import json
import pandas as pd
import os
import sys
import io
import boto3
from datetime import datetime
from typing import Dict, Any, Optional
import traceback

# Add current directory to path for local imports
sys.path.append(os.path.dirname(__file__))

# Initialize S3 client
s3_client = boto3.client('s3')

# Import local modules
from data_type_identifier import DataTypeIdentifier
from processors.hvwl_cv_processor import HVWLCVProcessor
from processors.glwb210_processor import GLWB210Processor
from processors.glwb320_processor import GLWB320Processor

# Configuration
OUTPUT_BUCKET = os.environ.get('OUTPUT_BUCKET', 'gen-ai-dev-team')
OUTPUT_PREFIX = os.environ.get('OUTPUT_PREFIX', 'deepak/rates_testing/output_rates_files/')

def get_processor(data_type: str):
    """
    Get the appropriate processor for the data type
    
    Args:
        data_type: The identified data type
        
    Returns:
        Processor instance or None
    """
    processors = {
        'HVWL_CV_Codes': HVWLCVProcessor,
        'glwb210': GLWB210Processor,
        'glwb320': GLWB320Processor
    }
    
    processor_class = processors.get(data_type)
    if processor_class:
        return processor_class()
    return None

def get_processor_name(data_type: str) -> str:
    """Get the processor class name for the data type"""
    processor_names = {
        'HVWL_CV_Codes': 'HVWLCVProcessor',
        'glwb210': 'GLWB210Processor',
        'glwb320': 'GLWB320Processor'
    }
    return processor_names.get(data_type, 'UnknownProcessor')

def process_excel_file_new_format(file_content: bytes, file_name: str, s3_path: str, uuid: str) -> Dict[str, Any]:
    """
    Process an Excel file with new output format
    
    Args:
        file_content: Excel file content as bytes
        file_name: Name of the Excel file
        s3_path: Original S3 path
        uuid: Request UUID
        
    Returns:
        Dict containing processing results
    """
    try:
        print(f"Processing Excel file: {file_name}")
        
        # Read Excel file with all sheets
        excel_data = pd.read_excel(io.BytesIO(file_content), sheet_name=None, engine='openpyxl')
        
        identifier = DataTypeIdentifier()
        
        # Process each sheet and find the first successful one
        for sheet_name, sheet_df in excel_data.items():
            print(f"Processing sheet: {sheet_name}")
            
            try:
                # Skip empty sheets
                if sheet_df.empty:
                    print(f"Skipping empty sheet: {sheet_name}")
                    continue
                
                # Identify data type for this sheet
                data_type = identifier.identify_data_type_from_dataframe(sheet_df)
                print(f"Sheet '{sheet_name}' identified as data type: {data_type}")
                
                if data_type == 'invalid':
                    print(f"Invalid data type for sheet: {sheet_name}")
                    continue
                
                # Get processor for this data type
                processor = get_processor(data_type)
                if not processor:
                    print(f"No processor available for data type: {data_type}")
                    continue
                
                # Process the sheet data
                if hasattr(processor, 'process_excel_sheet'):
                    result_df = processor.process_excel_sheet(sheet_df, sheet_name)
                else:
                    result_df = processor.process_dataframe(sheet_df)
                
                if result_df is None or result_df.empty:
                    print(f"No data generated for sheet: {sheet_name}")
                    continue
                
                # Generate output file name for this sheet
                base_name = os.path.splitext(file_name)[0]
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_key = f"{OUTPUT_PREFIX}{base_name}_{sheet_name}_processed_{data_type}_{timestamp}.csv"
                
                # Convert result to CSV and upload to S3
                output_buffer = io.StringIO()
                result_df.to_csv(output_buffer, index=False)
                output_content = output_buffer.getvalue()
                
                s3_client.put_object(
                    Bucket=OUTPUT_BUCKET,
                    Key=output_key,
                    Body=output_content,
                    ContentType='text/csv'
                )
                
                output_s3_path = f"s3://{OUTPUT_BUCKET}/{output_key}"
                
                print(f"Successfully processed sheet '{sheet_name}' and uploaded: {output_s3_path}")
                
                # Return success result for the first successful sheet
                return {
                    'status': 'success',
                    'structured_data': {
                        'tab or csv': sheet_name,
                        'processor_used': get_processor_name(data_type),
                        's3_processed_path': output_s3_path
                    }
                }
                
            except Exception as sheet_error:
                print(f"Error processing sheet '{sheet_name}': {sheet_error}")
                continue
        
        # If no sheets were successfully processed
        return {
            'status': 'error',
            'error': 'No sheets could be processed successfully'
        }
        
    except Exception as e:
        print(f"Error processing Excel file {file_name}: {e}")
        print(traceback.format_exc())
        return {
            'status': 'error',
            'error': f'Failed to process Excel file: {str(e)}'
        }

def process_csv_file_new_format(file_content: str, file_name: str, s3_path: str, uuid: str) -> Dict[str, Any]:
    """
    Process a CSV file with new output format
    
    Args:
        file_content: CSV file content as string
        file_name: Name of the CSV file
        s3_path: Original S3 path
        uuid: Request UUID
        
    Returns:
        Dict containing processing results
    """
    try:
        print(f"Processing CSV file: {file_name}")
        
        # Create DataFrame from file content
        df = pd.read_csv(io.StringIO(file_content))
        
        print(f"File shape: {df.shape}")
        
        # Initialize data type identifier
        identifier = DataTypeIdentifier()
        data_type = identifier.identify_data_type_from_dataframe(df)
        
        print(f"Identified data type: {data_type}")
        
        if data_type == 'invalid':
            return {
                'status': 'error',
                'error': 'Invalid data type detected'
            }
        
        # Process data based on type
        processor = get_processor(data_type)
        if not processor:
            return {
                'status': 'error',
                'error': f'No processor available for data type: {data_type}'
            }
        
        # Process the data
        result_df = processor.process_dataframe(df)
        
        if result_df is None or result_df.empty:
            return {
                'status': 'error',
                'error': 'No data generated during processing'
            }
        
        # Generate output file name
        base_name = os.path.splitext(file_name)[0]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_key = f"{OUTPUT_PREFIX}{base_name}_processed_{data_type}_{timestamp}.csv"
        
        # Convert result to CSV
        output_buffer = io.StringIO()
        result_df.to_csv(output_buffer, index=False)
        output_content = output_buffer.getvalue()
        
        # Upload processed file to S3
        s3_client.put_object(
            Bucket=OUTPUT_BUCKET,
            Key=output_key,
            Body=output_content,
            ContentType='text/csv'
        )
        
        output_s3_path = f"s3://{OUTPUT_BUCKET}/{output_key}"
        
        print(f"Successfully processed CSV file and uploaded: {output_s3_path}")
        
        return {
            'status': 'success',
            'structured_data': {
                'tab or csv': file_name,
                'processor_used': get_processor_name(data_type),
                's3_processed_path': output_s3_path
            }
        }
        
    except Exception as e:
        print(f"Error processing CSV file {file_name}: {e}")
        print(traceback.format_exc())
        return {
            'status': 'error',
            'error': f'Failed to process CSV file: {str(e)}'
        }

def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """
    AWS Lambda handler function for processing specific S3 paths
    
    Args:
        event: Lambda event with format: 
               {
                   "uuid": "",
                   "s3_paths": [""],
                   "action": "RateExtraction",
                   "client": "PathPRO"
               }
        context: Lambda context object
        
    Returns:
        Dict: Response with format:
              {
                  "statusCode": 200/500,
                  "body": {
                      "results": [...],
                      "summary": {...}
                  }
              }
    """
    start_time = datetime.now()
    
    try:
        print("Starting S3 file processing Lambda function")
        print(f"Event received: {json.dumps(event, indent=2)}")
        
        # Parse and validate input
        if not event:
            raise ValueError("Empty event received")
            
        uuid = event.get('uuid', '')
        s3_paths = event.get('s3_paths', [])
        action = event.get('action', 'RateExtraction')
        client = event.get('client', 'PathPRO')
        
        if not s3_paths:
            raise ValueError("No s3_paths provided in event")
            
        if not isinstance(s3_paths, list):
            raise ValueError("s3_paths must be a list")
            
        print(f"Processing {len(s3_paths)} S3 paths for client: {client}, action: {action}")
        
        results = []
        successful_count = 0
        failed_count = 0
        
        # Process each S3 path
        for s3_path in s3_paths:
            file_start_time = datetime.now()
            
            try:
                print(f"Processing S3 path: {s3_path}")
                
                # Parse S3 path
                if not s3_path.startswith('s3://'):
                    raise ValueError(f"Invalid S3 path format: {s3_path}")
                    
                # Extract bucket and key from S3 path
                s3_parts = s3_path.replace('s3://', '').split('/', 1)
                if len(s3_parts) != 2:
                    raise ValueError(f"Invalid S3 path format: {s3_path}")
                    
                bucket_name = s3_parts[0]
                object_key = s3_parts[1]
                file_name = os.path.basename(object_key)
                
                # Check file extension
                file_extension = object_key.lower().split('.')[-1]
                if file_extension not in ['csv', 'xlsx', 'xls']:
                    raise ValueError(f"Unsupported file type: .{file_extension}")
                
                # Download file from S3
                print(f"Downloading file from S3: {bucket_name}/{object_key}")
                response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
                
                # Process file based on type
                if file_extension == 'csv':
                    file_content = response['Body'].read().decode('utf-8')
                    processing_result = process_csv_file_new_format(file_content, file_name, s3_path, uuid)
                elif file_extension in ['xlsx', 'xls']:
                    file_content = response['Body'].read()
                    processing_result = process_excel_file_new_format(file_content, file_name, s3_path, uuid)
                
                file_processing_time = (datetime.now() - file_start_time).total_seconds()
                
                if processing_result['status'] == 'success':
                    successful_count += 1
                    results.append({
                        "file": file_name,
                        "status": "success",
                        "structured_data": processing_result['structured_data'],
                        "processing_time": file_processing_time
                    })
                else:
                    failed_count += 1
                    results.append({
                        "file": file_name,
                        "status": "error",
                        "error": processing_result['error'],
                        "processing_time": file_processing_time
                    })
                    
            except Exception as file_error:
                failed_count += 1
                file_processing_time = (datetime.now() - file_start_time).total_seconds()
                
                print(f"Error processing file {s3_path}: {str(file_error)}")
                print(traceback.format_exc())
                
                results.append({
                    "file": os.path.basename(s3_path) if s3_path else "unknown",
                    "status": "error", 
                    "error": str(file_error),
                    "processing_time": file_processing_time
                })
        
        # Calculate total processing time
        total_processing_time = (datetime.now() - start_time).total_seconds()
        
        # Create response body
        response_body = {
            "results": results,
            "summary": {
                "total": len(s3_paths),
                "successful": successful_count,
                "failed": failed_count,
                "processing_time": total_processing_time,
                "timestamp": datetime.now().isoformat()
            }
        }
        
        # Return success response
        return {
            "statusCode": 200,
            "body": response_body
        }
        
    except Exception as e:
        total_processing_time = (datetime.now() - start_time).total_seconds()
        error_message = str(e)
        
        print(f"Error in lambda_handler: {error_message}")
        print(traceback.format_exc())
        
        return {
            "statusCode": 500,
            "body": {
                "results": [],
                "summary": {
                    "total": 0,
                    "successful": 0,
                    "failed": 1,
                    "processing_time": total_processing_time,
                    "timestamp": datetime.now().isoformat()
                },
                "error": error_message
            }
        }

# For local testing
if __name__ == "__main__":
    # Test event for manual execution
    test_event = {
        "uuid": "test-12345",
        "s3_paths": ["s3://gen-ai-dev-team/deepak/rates_testing/input_rates_files/HVWL_CV-Rates.xlsx"],
        "action": "RateExtraction",
        "client": "PathPRO"
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))
