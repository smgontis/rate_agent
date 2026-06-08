#!/usr/bin/env python3
"""
AWS Lambda Function for S3-Triggered Data Type Identification and Processing
===========================================================================

This Lambda function processes specific S3 files provided in the event payload.
It downloads files from S3, processes them, and uploads the results back to S3.
Supports HVWL_CV_Codes, GLWB210, GLWB320, and CFO data formats.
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
import logging
from datetime import datetime
from typing import Dict, Any, Optional
import traceback

# Configure logging
LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO').upper()
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format='[%(levelname)s] [%(name)s] %(message)s',
    force=True
)
logger = logging.getLogger('lambda_function')

# Add current directory to path for local imports
sys.path.append(os.path.dirname(__file__))

# Initialize S3 client once - reuse across invocations
s3_client = boto3.client('s3')

# Import local modules
from data_type_identifier import DataTypeIdentifier
from processors.hvwl_cv_processor import HVWLCVProcessor
from processors.glwb210_processor import GLWB210Processor
from processors.glwb320_processor import GLWB320Processor
from processors.attained_age_processor import AttainedAgeProcessor
from processors.cfo_processor import CFOProcessor
from processors.mortality_improvement_processor import MortalityImprovementProcessor

# Configuration
OUTPUT_BUCKET = os.environ.get('OUTPUT_BUCKET', 'gen-ai-dev-team')
OUTPUT_PREFIX = os.environ.get('OUTPUT_PREFIX', 'deepak/rates_testing/output_rates_files/')

# Cache processors to avoid recreating them for each request
_processor_cache = {}
_identifier_cache = None

def get_processor(rate_type: str, data_type: str = None):
    """
    Get the appropriate processor based on rate_type and data_type with caching
    """
    global _processor_cache
    
    # Normalize strings
    rate_type = str(rate_type).strip()
    data_type = str(data_type).strip() if data_type else None
    
    # Create cache key
    cache_key = f"{rate_type}_{data_type}" if data_type else rate_type
    logger.info(f"get_processor lookup: rate_type='{rate_type}', data_type='{data_type}', cache_key='{cache_key}'")
    
    if cache_key in _processor_cache:
        logger.info(f"Using cached processor for '{cache_key}'")
        return _processor_cache[cache_key]
    
    processor_instance = None
    
    if rate_type == 'attained_age':
        logger.info("Creating AttainedAgeProcessor")
        processor_instance = AttainedAgeProcessor()
    
    elif rate_type == 'age_duration_mortality':
        logger.info("Creating MortalityImprovementProcessor for age_duration_mortality")
        processor_instance = MortalityImprovementProcessor()
    
    elif rate_type == 'age_duration':
        logger.info(f"Finding processor for age_duration with data_type='{data_type}'")
        processors = {
            'HVWL_CV_Codes': HVWLCVProcessor,
            'glwb210': GLWB210Processor,
            'glwb320': GLWB320Processor,
            'cfo': CFOProcessor,
            'mortality_improvement': MortalityImprovementProcessor
        }
        
        processor_class = processors.get(data_type)
        if processor_class:
            logger.info(f"Creating {processor_class.__name__}")
            processor_instance = processor_class()
        else:
            logger.warning(f"No processor class found for data_type='{data_type}' in age_duration")
            
    elif rate_type == 'issue_age':
        logger.info(f"Finding processor for issue_age with data_type='{data_type}'")
        processors = {
            'cfo': CFOProcessor
        }
        
        processor_class = processors.get(data_type)
        if processor_class:
            logger.info(f"Creating {processor_class.__name__}")
            processor_instance = processor_class()
        else:
            logger.warning(f"No processor class found for data_type='{data_type}' in issue_age")
    
    if processor_instance:
        _processor_cache[cache_key] = processor_instance
        return processor_instance
    
    logger.error(f"get_processor lookup failed for rate_type='{rate_type}', data_type='{data_type}'")
    return None

def get_identifier():
    """Get cached data type identifier"""
    global _identifier_cache
    if _identifier_cache is None:
        _identifier_cache = DataTypeIdentifier()
    return _identifier_cache

def get_processor_name(rate_type: str, data_type: str = None) -> str:
    """Get the processor class name for the rate_type and data_type"""
    rate_type = str(rate_type).strip()
    data_type = str(data_type).strip() if data_type else None
    
    if rate_type == 'attained_age':
        return 'AttainedAgeProcessor'
    elif rate_type == 'age_duration_mortality':
        return 'MortalityImprovementProcessor'
    elif rate_type == 'age_duration':
        processor_names = {
            'HVWL_CV_Codes': 'HVWLCVProcessor',
            'glwb210': 'GLWB210Processor',
            'glwb320': 'GLWB320Processor',
            'cfo': 'CFOProcessor',
            'mortality_improvement': 'MortalityImprovementProcessor'
        }
        return processor_names.get(data_type, 'UnknownProcessor')
    elif rate_type == 'issue_age':
        processor_names = {
            'cfo': 'CFOProcessor'
        }
        return processor_names.get(data_type, 'UnknownProcessor')
    return 'UnknownProcessor'

def process_excel_file_new_format(file_content: bytes, file_name: str, s3_path: str, uuid: str, rate_type: str, extra_params: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Process an Excel file with new output format supporting multiple rate types
    """
    try:
        logger.info(f"Processing Excel: {file_name} (rate_type: {rate_type})")
        
        # Read Excel file structure without eagerly loading all sheets into memory
        excel_file = pd.ExcelFile(io.BytesIO(file_content), engine='openpyxl')
        sheet_names = excel_file.sheet_names
        logger.info(f"Found {len(sheet_names)} sheets: {sheet_names}")
        
        if rate_type == 'attained_age':
            # Load all sheets only if required
            excel_data = {sheet: pd.read_excel(excel_file, sheet_name=sheet) for sheet in sheet_names}
            return process_attained_age_excel(excel_data, file_name, s3_path, uuid)
        elif rate_type == 'age_duration_mortality':
            excel_data = {sheet: pd.read_excel(excel_file, sheet_name=sheet) for sheet in sheet_names}
            return process_mortality_improvement_excel(excel_data, file_name, s3_path, uuid, extra_params)
        elif rate_type in ['age_duration', 'issue_age']:
            # Process sheets one by one to save memory (Consolidated logic)
            return process_sheet_by_sheet(excel_file, file_name, s3_path, uuid, rate_type)
        else:
            return {
                'status': 'error',
                'error': f'Unknown rate_type: {rate_type}'
            }
            
    except Exception as e:
        logger.error(f"Excel processing error: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'error': f'Failed to process Excel file: {str(e)}'
        }

def process_mortality_improvement_excel(excel_data: Dict[str, pd.DataFrame], file_name: str, s3_path: str, uuid: str, extra_params: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Process Excel file for mortality improvement generation
    """
    try:
        logger.info("Processing mortality improvement generation")
        
        # Get mortality improvement processor
        processor = get_processor('age_duration_mortality')
        if not processor:
            return {
                'status': 'error',
                'error': 'No mortality improvement processor available'
            }
        
        logger.info(f"Using processor: {get_processor_name('age_duration_mortality')}")
        
        # Extract issue_year from extra_params
        issue_year = None
        if extra_params:
            issue_year = extra_params.get('issue_year')
            
        # Process the Excel data
        result_df = processor.process_excel_data(excel_data, issue_year=issue_year)
        
        if result_df is None or result_df.empty:
            return {
                'status': 'error',
                'error': 'No data generated during mortality improvement processing'
            }
        
        # Use detected year if not provided
        if issue_year is None:
            issue_year = datetime.now().year
            
        logger.info(f"Generated {len(result_df):,} output records")
        
        # Generate output file name
        base_name = os.path.splitext(file_name)[0]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_key = f"{OUTPUT_PREFIX}{base_name}_processed_mortality_{issue_year}_{timestamp}.csv"
        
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
        logger.info(f"Uploaded to: {output_key}")
        
        return {
            'status': 'success',
            'structured_data': {
                'tab or csv': 'multi-sheet-generation',
                'processor_used': get_processor_name('age_duration_mortality'),
                's3_processed_path': output_s3_path
            }
        }
        
    except Exception as e:
        logger.error(f"Mortality improvement processing error: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'error': f'Failed to process mortality improvement data: {str(e)}'
        }
def process_attained_age_excel(excel_data: Dict[str, pd.DataFrame], file_name: str, s3_path: str, uuid: str) -> Dict[str, Any]:
    """
    Process Excel file for attained_age rate mapping
    """
    try:
        logger.info("Processing attained_age Excel data")
        
        # Get attained age processor
        processor = get_processor('attained_age')
        if not processor:
            return {
                'status': 'error',
                'error': 'No attained age processor available'
            }
        
        logger.info(f"Using processor: {get_processor_name('attained_age')}")
        
        # Process the Excel data (all sheets together)
        result_df = processor.process_excel_data(excel_data)
        
        if result_df is None or result_df.empty:
            return {
                'status': 'error',
                'error': 'No data generated during attained age processing'
            }
        
        logger.info(f"Generated {len(result_df):,} output records")
        
        # Generate output file name
        base_name = os.path.splitext(file_name)[0]
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_key = f"{OUTPUT_PREFIX}{base_name}_processed_attained_age_{timestamp}.csv"
        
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
        logger.info(f"Uploaded to: {output_key}")
        
        return {
            'status': 'success',
            'structured_data': {
                'tab or csv': 'multi-sheet',
                'processor_used': get_processor_name('attained_age'),
                's3_processed_path': output_s3_path
            }
        }
        
    except Exception as e:
        logger.error(f"Attained age processing error: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'error': f'Failed to process attained age data: {str(e)}'
        }

def process_sheet_by_sheet(excel_file: pd.ExcelFile, file_name: str, s3_path: str, uuid: str, rate_type: str) -> Dict[str, Any]:
    """
    Process Excel file sheet by sheet to save memory. Replaces both age_duration and issue_age duplicate logic.
    """
    try:
        logger.info(f"Processing {rate_type} Excel data iteratively")
        
        identifier = get_identifier()
        sheet_names = excel_file.sheet_names
        
        for i, sheet_name in enumerate(sheet_names, 1):
            logger.info(f"Loading sheet {i}/{len(sheet_names)}: '{sheet_name}'")
            try:
                sheet_df = pd.read_excel(excel_file, sheet_name=sheet_name)
                logger.debug(f"Sheet '{sheet_name}' shape: ({sheet_df.shape[0]:,} rows × {sheet_df.shape[1]} columns)")
                
                if sheet_df.empty:
                    logger.warning(f"Skipping empty sheet: {sheet_name}")
                    continue
                
                data_type = identifier.identify_data_type_from_dataframe(sheet_df)
                logger.info(f"Sheet data type: {data_type}")
                
                if data_type == 'invalid':
                    logger.warning(f"Invalid data type for sheet: {sheet_name}")
                    continue
                
                processor = get_processor(rate_type, data_type)
                if not processor:
                    logger.error(f"No processor available for rate_type '{rate_type}' and data_type '{data_type}'")
                    continue
                
                logger.info(f"Using processor: {get_processor_name(rate_type, data_type)}")
                
                if hasattr(processor, 'process_excel_sheet'):
                    result_df = processor.process_excel_sheet(sheet_df, sheet_name)
                else:
                    result_df = processor.process_dataframe(sheet_df)
                
                if result_df is None or result_df.empty:
                    logger.warning(f"No data generated for sheet: {sheet_name}")
                    continue
                
                logger.info(f"Generated {len(result_df):,} output records from sheet: {sheet_name}")
                
                base_name = os.path.splitext(file_name)[0]
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                output_key = f"{OUTPUT_PREFIX}{base_name}_{sheet_name}_processed_{data_type}_{timestamp}.csv"
                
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
                logger.info(f"Uploaded to: {output_key}")
                
                return {
                    'status': 'success',
                    'structured_data': {
                        'tab or csv': sheet_name,
                        'processor_used': get_processor_name(rate_type, data_type),
                        's3_processed_path': output_s3_path
                    }
                }
                
            except Exception as sheet_error:
                logger.error(f"Error processing sheet '{sheet_name}': {str(sheet_error)}", exc_info=True)
                continue
        
        logger.error("No sheets could be processed successfully")
        return {
            'status': 'error',
            'error': 'No sheets could be processed successfully'
        }
        
    except Exception as e:
        logger.error(f"Sheet processing error: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'error': f'Failed to process {rate_type} iteratively: {str(e)}'
        }

def process_csv_file_new_format(file_content: str, file_name: str, s3_path: str, uuid: str, rate_type: str = 'age_duration') -> Dict[str, Any]:
    """
    Process a CSV file with new output format
    """
    try:
        logger.info(f"Processing CSV: {file_name} (rate_type: {rate_type})")
        
        # For now, CSV processing only supports age_duration
        if rate_type != 'age_duration':
            return {
                'status': 'error',
                'error': f'CSV processing currently only supports age_duration rate_type, got: {rate_type}'
            }
        
        # Create DataFrame from file content
        df = pd.read_csv(io.StringIO(file_content))
        logger.debug(f"Data shape: {df.shape[0]:,} rows × {df.shape[1]} columns")
        
        # Initialize data type identifier
        identifier = get_identifier()
        data_type = identifier.identify_data_type_from_dataframe(df)
        
        logger.info(f"Identified data type: {data_type}")
        
        if data_type == 'invalid':
            return {
                'status': 'error',
                'error': 'Invalid data type detected'
            }
        
        # Process data based on type
        processor = get_processor('age_duration', data_type)
        if not processor:
            return {
                'status': 'error',
                'error': f'No processor available for data type: {data_type}'
            }
        
        logger.info(f"Using processor: {get_processor_name('age_duration', data_type)}")
        
        # Process the data
        result_df = processor.process_dataframe(df)
        
        if result_df is None or result_df.empty:
            return {
                'status': 'error',
                'error': 'No data generated during processing'
            }
        
        logger.info(f"Generated {len(result_df):,} output records")
        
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
        logger.info(f"Uploaded to: {output_key}")
        
        return {
            'status': 'success',
            'structured_data': {
                'tab or csv': file_name,
                'processor_used': get_processor_name('age_duration', data_type),
                's3_processed_path': output_s3_path
            }
        }
        
    except Exception as e:
        logger.error(f"CSV processing error: {str(e)}", exc_info=True)
        return {
            'status': 'error',
            'error': f'Failed to process CSV file: {str(e)}'
        }

def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    """
    AWS Lambda handler function
    """
    start_time = datetime.now()
    
    try:
        logger.info(f"Lambda function started at {start_time.isoformat()}")
        
        # Handle API Gateway event format vs direct payload
        if 'body' in event and 'requestContext' in event:
            # This is an API Gateway event
            logger.info("Processing API Gateway event")
            try:
                # Parse the JSON body
                if isinstance(event['body'], str):
                    payload = json.loads(event['body'])
                else:
                    payload = event['body']
            except json.JSONDecodeError as e:
                raise ValueError(f"Invalid JSON in request body: {e}")
        else:
            # Direct lambda invocation
            logger.info("Processing direct Lambda invocation")
            payload = event
        
        # Parse and validate input from payload
        if not payload:
            raise ValueError("Empty payload received")
            
        uuid = payload.get('uuid', '')
        s3_paths = payload.get('s3_paths', [])
        action = payload.get('action', 'RateExtraction')
        client = payload.get('client', 'PathPRO')
        rate_type = payload.get('rate_type', 'age_duration')  # Default to age_duration for backwards compatibility
        issue_year = payload.get('issue_year')
        
        logger.info(f"Request - UUID: {uuid}, Client: {client}, Action: {action}, Rate Type: {rate_type}, Issue Year: {issue_year}")
        logger.info(f"Number of S3 paths to process: {len(s3_paths)}")
        
        if not s3_paths:
            raise ValueError("No s3_paths provided in payload")
            
        if not isinstance(s3_paths, list):
            raise ValueError("s3_paths must be a list")
            
        # Validate rate_type
        if rate_type not in ['age_duration', 'attained_age', 'issue_age', 'age_duration_mortality']:
            raise ValueError(f"Invalid rate_type: {rate_type}")
        
        # Convert HTTPS S3 URLs to s3:// format if needed - optimized version
        converted_s3_paths = []
        for path in s3_paths:
            if path.startswith('https://') and '.s3.' in path and '.amazonaws.com/' in path:
                # Extract bucket and key from HTTPS URL
                # Format: https://bucket.s3.region.amazonaws.com/key
                parts = path.replace('https://', '').split('.s3.')
                if len(parts) == 2:
                    bucket = parts[0]
                    key_part = parts[1].split('.amazonaws.com/', 1)
                    if len(key_part) == 2:
                        key = key_part[1]
                        converted_s3_paths.append(f"s3://{bucket}/{key}")
                        continue
            converted_s3_paths.append(path)
        
        s3_paths = converted_s3_paths
        
        results = []
        successful_count = 0
        failed_count = 0
        
        # Process each S3 path
        for i, s3_path in enumerate(s3_paths, 1):
            file_start_time = datetime.now()
            logger.info(f"Processing file {i}/{len(s3_paths)}: {s3_path}")
            
            try:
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
                
                logger.info(f"  File: {file_name}, Bucket: {bucket_name}")
                
                # Check file extension
                file_extension = object_key.lower().split('.')[-1]
                if file_extension not in ['csv', 'xlsx', 'xls']:
                    raise ValueError(f"Unsupported file type: .{file_extension}")
                
                logger.info(f"  File type: {file_extension.upper()}")
                
                # Download file from S3
                response = s3_client.get_object(Bucket=bucket_name, Key=object_key)
                file_size = response['ContentLength']
                logger.info(f"  Downloaded file size: {file_size:,} bytes")
                
                # Extra parameters for processing
                extra_params = {
                    'issue_year': issue_year
                }
                
                # Process file based on type
                if file_extension == 'csv':
                    file_content = response['Body'].read().decode('utf-8')
                    processing_result = process_csv_file_new_format(file_content, file_name, s3_path, uuid, rate_type)
                elif file_extension in ['xlsx', 'xls']:
                    file_content = response['Body'].read()
                    processing_result = process_excel_file_new_format(file_content, file_name, s3_path, uuid, rate_type, extra_params)
                
                file_processing_time = (datetime.now() - file_start_time).total_seconds()
                
                if processing_result['status'] == 'success':
                    successful_count += 1
                    logger.info(f"  ✅ SUCCESS: Processed in {file_processing_time:.2f}s")
                    logger.info(f"  Output: {processing_result['structured_data']['s3_processed_path']}")
                    results.append({
                        "file": file_name,
                        "status": "success",
                        "structured_data": processing_result['structured_data'],
                        "processing_time": file_processing_time
                    })
                else:
                    failed_count += 1
                    logger.error(f"  ❌ FAILED: {processing_result['error']} (took {file_processing_time:.2f}s)")
                    results.append({
                        "file": file_name,
                        "status": "error",
                        "error": processing_result['error'],
                        "processing_time": file_processing_time
                    })
                    
            except Exception as file_error:
                failed_count += 1
                file_processing_time = (datetime.now() - file_start_time).total_seconds()
                logger.error(f"  ❌ EXCEPTION: {str(file_error)} (took {file_processing_time:.2f}s)", exc_info=True)
                
                results.append({
                    "file": os.path.basename(s3_path) if s3_path else "unknown",
                    "status": "error", 
                    "error": str(file_error),
                    "processing_time": file_processing_time
                })
        
        # Calculate total processing time
        total_processing_time = (datetime.now() - start_time).total_seconds()
        
        logger.info(f"\n📊 PROCESSING SUMMARY:")
        logger.info(f"  Total files: {len(s3_paths)}")
        logger.info(f"  Successful: {successful_count}")
        logger.info(f"  Failed: {failed_count}")
        logger.info(f"  Total processing time: {total_processing_time:.2f}s")
        logger.info(f"  Average time per file: {total_processing_time/len(s3_paths):.2f}s")
        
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
        
        logger.info(f"Lambda function completed successfully in {total_processing_time:.2f}s")
        
        # Return success response - API Gateway requires body to be a JSON string
        return {
            "statusCode": 200,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps(response_body)
        }
        
    except Exception as e:
        total_processing_time = (datetime.now() - start_time).total_seconds()
        error_message = str(e)
        
        logger.error(f"❌ LAMBDA ERROR: {error_message}", exc_info=True)
        logger.error(f"Error occurred after {total_processing_time:.2f}s")
        
        # Return error response - API Gateway requires body to be a JSON string
        return {
            "statusCode": 500,
            "headers": {
                "Content-Type": "application/json"
            },
            "body": json.dumps({
                "results": [],
                "summary": {
                    "total": 0,
                    "successful": 0,
                    "failed": 1,
                    "processing_time": total_processing_time,
                    "timestamp": datetime.now().isoformat()
                },
                "error": error_message
            })
        }

# For local testing
if __name__ == "__main__":
    # Test event for manual execution
    test_event = {
        "uuid": "test-12345",
        "s3_paths": ["s3://gen-ai-dev-team/deepak/rates_testing/input_rates_files/HVWL_CV-Rates.xlsx"],
        "action": "RateExtraction",
        "client": "PathPRO",
        "rate_type": "age_duration"  # or "attained_age" or "issue_age"
    }
    
    result = lambda_handler(test_event, None)
    print(json.dumps(result, indent=2))
