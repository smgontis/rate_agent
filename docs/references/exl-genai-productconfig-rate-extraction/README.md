# AWS Lambda Data Processing Function

This directory contains all the files needed to deploy the modular data type identification and processing functionality to AWS Lambda.

## Files Structure

```
lambda_deployment/
├── lambda_function.py          # Main Lambda handler with S3 integration
├── data_type_identifier.py     # Data type identification logic
├── processors/                 # Data processors package
│   ├── __init__.py
│   ├── hvwl_cv_processor.py    # HVWL CV data processor  
│   ├── glwb210_processor.py    # GLWB210 data processor
│   ├── glwb320_processor.py    # GLWB320 data processor
│   └── attained_age_processor.py # Attained age Excel processor
├── requirements.txt            # Python dependencies
├── aws_lmb.zip                # Deployment package
└── README.md                  # This file
```

## Features

- **Modular Rate Processing**: Supports both `age_duration` and `attained_age` rate types
- **Automatic Data Type Detection**: Identifies HVWL_CV_Codes, GLWB210, and GLWB320 formats for age_duration
- **Excel Multi-Sheet Processing**: Handles complex Excel files with attained_age rate mapping
- **S3 Integration**: Downloads from S3, processes, and uploads results back to S3
- **Cloud-Native Processing**: Optimized for AWS Lambda execution with caching
- **Comprehensive Error Handling**: Detailed logging and error reporting
- **Backward Compatible**: Defaults to age_duration for existing workflows

## Supported Processing Types

### Age Duration (`rate_type: "age_duration"`)
1. **HVWL_CV_Codes**: Contains "CLASS-BASE-SUB" pattern
2. **GLWB210**: Contains "Single Life Payout Factors by Attained Age" only  
3. **GLWB320**: Contains both "Single Life Payout Factors by Attained Age" and "Issue Age"

### Attained Age (`rate_type: "attained_age"`)
1. **Excel Multi-Sheet**: Processes Excel files with multiple sheets containing rate data
2. **Rate vs Age Distinction**: Intelligent filtering to extract rates (values < 5.0) vs age values
3. **Sheet Matching**: Finds appropriate sheets based on prefixes and patterns

## Event Structure

The Lambda function expects the following event structure:

```json
{
    "uuid": "request-12345",
    "s3_paths": [
        "s3://bucket-name/path/to/file1.xlsx",
        "s3://bucket-name/path/to/file2.csv"
    ],
    "action": "RateExtraction",
    "client": "PathPRO", 
    "rate_type": "age_duration"
}
```

### Parameters

- `uuid` (string): Unique identifier for the request
- `s3_paths` (array): List of S3 paths to process (supports both s3:// and HTTPS URLs)
- `action` (string, optional): Processing action, defaults to "RateExtraction" 
- `client` (string, optional): Client identifier, defaults to "PathPRO"
- `rate_type` (string, optional): Rate processing type, defaults to "age_duration"
  - `"age_duration"`: Process GLWB/HVWL data with data type identification
  - `"attained_age"`: Process Excel files with attained age rate mapping

## Response Structure

### Success Response:
```json
{
    "statusCode": 200,
    "headers": {
        "Content-Type": "application/json"
    },
    "body": {
        "results": [
            {
                "file": "example.xlsx",
                "status": "success",
                "structured_data": {
                    "tab or csv": "Sheet1",
                    "processor_used": "GLWB320Processor",
                    "s3_processed_path": "s3://output-bucket/processed_example_20241201_143022.csv"
                },
                "processing_time": 2.45
            }
        ],
        "summary": {
            "total": 1,
            "successful": 1,
            "failed": 0,
            "processing_time": 2.45,
            "timestamp": "2024-12-01T14:30:22.123456"
        }
    }
}
```

### Error Response:
```json
{
    "statusCode": 500,
    "headers": {
        "Content-Type": "application/json"
    }, 
    "body": {
        "results": [],
        "summary": {
            "total": 0,
            "successful": 0,
            "failed": 1,
            "processing_time": 0.15,
            "timestamp": "2024-12-01T14:30:22.123456"
        },
        "error": "No s3_paths provided in payload"
    }
}
```

## Example Usage

### Age Duration Processing
```json
{
    "uuid": "glwb320-test-001",
    "s3_paths": ["s3://input-bucket/glwb320-rates.xlsx"],
    "rate_type": "age_duration"
}
```

### Attained Age Processing  
```json
{
    "uuid": "attained-age-test-001",
    "s3_paths": ["s3://input-bucket/rate-mapping.xlsx"],
    "rate_type": "attained_age"
}
```

## Environment Variables

- `OUTPUT_BUCKET`: S3 bucket for processed files (default: "gen-ai-dev-team")
- `OUTPUT_PREFIX`: S3 key prefix for output files (default: "deepak/rates_testing/output_rates_files/")

## Local Testing

Test the Lambda function locally:

```python
python lambda_function.py
```

This runs the test event defined at the bottom of `lambda_function.py`.

## Deployment

### Prerequisites

1. AWS CLI installed and configured
2. AWS Lambda execution role with S3 read/write permissions
3. Python 3.9+ environment
4. Dependencies: `boto3`, `pandas`, `openpyxl`, `polars`

### Deployment Package

The `aws_lmb.zip` file contains the complete deployment package including all dependencies.

### Manual Deployment Steps

1. **Create deployment package:**
```bash
# Install dependencies
pip install -r requirements.txt -t .

# Create ZIP package (excluding unnecessary files)
zip -r aws_lmb.zip . -x "*.git*" "*.pyc" "__pycache__/*" "test_*" "*.md" "deploy.*"
```

2. **Deploy to AWS Lambda:**
```bash
# Update function code
aws lambda update-function-code \
    --function-name your-lambda-function-name \
    --zip-file fileb://aws_lmb.zip

# Or create new function
aws lambda create-function \
    --function-name data-processor-lambda \
    --runtime python3.9 \
    --role arn:aws:iam::account-id:role/lambda-execution-role \
    --handler lambda_function.lambda_handler \
    --zip-file fileb://aws_lmb.zip \
    --timeout 300 \
    --memory-size 1024
```

### Required IAM Permissions

```json
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject"
            ],
            "Resource": [
                "arn:aws:s3:::input-bucket/*",
                "arn:aws:s3:::output-bucket/*"
            ]
        },
        {
            "Effect": "Allow",
            "Action": [
                "logs:CreateLogGroup",
                "logs:CreateLogStream", 
                "logs:PutLogEvents"
            ],
            "Resource": "arn:aws:logs:*:*:*"
        }
    ]
}
```

## Architecture

The Lambda function follows a modular processor pattern:

1. **Event Processing**: Parses input payload and extracts parameters
2. **S3 Integration**: Downloads files from S3 input paths
3. **Rate Type Routing**: Routes to appropriate processing based on `rate_type`
4. **Data Type Identification**: For age_duration, identifies specific data format
5. **Processor Selection**: Chooses and caches appropriate processor instance
6. **Data Processing**: Transforms data according to processor logic
7. **S3 Upload**: Uploads processed results back to S3 output location

## Performance Considerations

- **Processor Caching**: Processors are cached to avoid recreation overhead
- **Memory Management**: Optimized for Lambda memory constraints
- **Cold Start Optimization**: Minimal imports and lazy loading where possible
- **Error Isolation**: File-level error handling prevents batch failures

## Troubleshooting

### Common Issues

1. **ImportError**: Ensure all dependencies are included in deployment package
2. **S3 Access Denied**: Verify IAM permissions for input/output buckets
3. **Timeout**: Increase Lambda timeout for large file processing
4. **Memory Limit**: Increase memory allocation for Excel processing

### Debugging

Enable detailed logging by checking CloudWatch logs for the Lambda function. The function provides comprehensive logging at each processing stage.

3. Deploy to AWS Lambda:
```bash
aws lambda create-function \
    --function-name data-type-processor \
    --runtime python3.9 \
    --role arn:aws:iam::YOUR_ACCOUNT_ID:role/lambda-execution-role \
    --handler lambda_function.lambda_handler \
    --zip-file fileb://lambda-deployment.zip \
    --timeout 300 \
    --memory-size 512
```

## Configuration

### Lambda Settings

- **Runtime**: Python 3.9
- **Memory**: 512 MB (adjust based on file sizes)
- **Timeout**: 5 minutes (adjust based on processing needs)
- **Handler**: `lambda_function.lambda_handler`

### IAM Permissions

The Lambda execution role needs the following permissions:
- `logs:CreateLogGroup`
- `logs:CreateLogStream`
- `logs:PutLogEvents`

## Usage Examples

### Process HVWL CV Data

```python
import json
import boto3

lambda_client = boto3.client('lambda')

event = {
    'file_content': 'CLASS-BASE-SUB,Col1,Col2\nIssue Age 25,0.001,0.002',
    'file_name': 'hvwl_data.csv',
    'output_format': 'json'
}

response = lambda_client.invoke(
    FunctionName='data-type-processor',
    Payload=json.dumps(event)
)
```

### Process GLWB210 Data

```python
event = {
    'file_content': 'Single Life Payout Factors by Attained Age\nEffective Date,55,60,65\n1/1/2023,0.05,0.06,0.07',
    'file_name': 'glwb210_data.csv',
    'output_format': 'csv'
}
```

## Monitoring

Monitor the function using:
- CloudWatch Logs for execution logs
- CloudWatch Metrics for performance metrics
- X-Ray for distributed tracing (if enabled)

## Troubleshooting

Common issues:

1. **Memory errors**: Increase Lambda memory allocation
2. **Timeout errors**: Increase Lambda timeout setting
3. **Import errors**: Ensure all dependencies are in the deployment package
4. **Permission errors**: Verify IAM role permissions

## Performance Optimization

- Use appropriate memory allocation based on file sizes
- Consider using Lambda layers for large dependencies
- Implement caching for repeated processing patterns
- Monitor cold start times and optimize imports

## Security Considerations

- Validate input data before processing
- Implement rate limiting if needed
- Use VPC configuration for secure network access
- Monitor for unusual activity patterns
