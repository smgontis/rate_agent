#!/usr/bin/env bash
# Idempotent deploy: Lambda Layer + Lambda function + API Gateway HTTP API.
# Run from the lambda/ directory. function.zip must already exist.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

REGION="${AWS_DEFAULT_REGION:-us-east-1}"
FUNCTION_NAME="exl-genai-rate-extraction-mcp-lambda"
LAYER_NAME="exl-genai-rate-extraction-mcp-layer"
API_NAME="exl-genai-rate-extraction-mcp-api"
BUCKET_NAME="${BUCKET_NAME:-gen-ai-dev-team}"
MEMORY=1024
TIMEOUT=60
ROLE_ARN="arn:aws:iam::585390368961:role/GenAILambdaExec"
NO_SSL="--no-verify-ssl"

# VPC config — main GenAI VPC (vpc-07968522aa2be7010)
VPC_SUBNET_IDS="subnet-05947b110fdc6123d,subnet-0b7d5d70b059df64b"
VPC_SG_IDS="sg-09383a9fa6e4b734b"

LAYER_S3_KEY="lambda-deploy/requests-layer.zip"

# ---- Layer ------------------------------------------------------------
echo "Publishing Lambda Layer from s3://$BUCKET_NAME/$LAYER_S3_KEY"
LAYER_ARN=$(aws lambda publish-layer-version \
  --layer-name "$LAYER_NAME" \
  --content "S3Bucket=$BUCKET_NAME,S3Key=$LAYER_S3_KEY" \
  --compatible-runtimes python3.14 \
  --region "$REGION" \
  --query LayerVersionArn \
  --output text $NO_SSL)
echo "Layer ARN: $LAYER_ARN"

# ---- Lambda function --------------------------------------------------
echo "Deploying Lambda function..."
if aws lambda get-function --function-name "$FUNCTION_NAME" --region "$REGION" $NO_SSL &>/dev/null; then
  aws lambda update-function-code \
    --function-name "$FUNCTION_NAME" \
    --zip-file fileb://function.zip \
    --region "$REGION" \
    --query FunctionArn \
    --output text $NO_SSL

  aws lambda wait function-updated \
    --function-name "$FUNCTION_NAME" \
    --region "$REGION" $NO_SSL

  aws lambda update-function-configuration \
    --function-name "$FUNCTION_NAME" \
    --layers "$LAYER_ARN" \
    --memory-size $MEMORY \
    --timeout $TIMEOUT \
    --environment "Variables={BUCKET_NAME=$BUCKET_NAME}" \
    --vpc-config "SubnetIds=$VPC_SUBNET_IDS,SecurityGroupIds=$VPC_SG_IDS" \
    --region "$REGION" \
    --query FunctionArn \
    --output text $NO_SSL
else
  aws lambda create-function \
    --function-name "$FUNCTION_NAME" \
    --runtime python3.14 \
    --architecture x86_64 \
    --role "$ROLE_ARN" \
    --handler handler.lambda_handler \
    --zip-file fileb://function.zip \
    --layers "$LAYER_ARN" \
    --memory-size $MEMORY \
    --timeout $TIMEOUT \
    --environment "Variables={BUCKET_NAME=$BUCKET_NAME}" \
    --vpc-config "SubnetIds=$VPC_SUBNET_IDS,SecurityGroupIds=$VPC_SG_IDS" \
    --region "$REGION" \
    --query FunctionArn \
    --output text $NO_SSL
fi

FUNCTION_ARN=$(aws lambda get-function \
  --function-name "$FUNCTION_NAME" \
  --region "$REGION" \
  --query Configuration.FunctionArn \
  --output text $NO_SSL)
echo "Function ARN: $FUNCTION_ARN"

# ---- API Gateway HTTP API --------------------------------------------
echo "Setting up API Gateway HTTP API..."
EXISTING_API=$(aws apigatewayv2 get-apis \
  --region "$REGION" \
  --query "Items[?Name=='$API_NAME'].ApiId" \
  --output text $NO_SSL)

if [ -z "$EXISTING_API" ]; then
  API_ID=$(aws apigatewayv2 create-api \
    --name "$API_NAME" \
    --protocol-type HTTP \
    --region "$REGION" \
    --query ApiId \
    --output text $NO_SSL)
  echo "Created API: $API_ID"
else
  API_ID="$EXISTING_API"
  echo "Using existing API: $API_ID"
fi

# Lambda integration
INTEGRATION_ID=$(aws apigatewayv2 create-integration \
  --api-id "$API_ID" \
  --integration-type AWS_PROXY \
  --integration-uri "$FUNCTION_ARN" \
  --payload-format-version 2.0 \
  --region "$REGION" \
  --query IntegrationId \
  --output text $NO_SSL 2>/dev/null || \
  aws apigatewayv2 get-integrations \
    --api-id "$API_ID" \
    --region "$REGION" \
    --query "Items[0].IntegrationId" \
    --output text $NO_SSL)

# Routes
for METHOD in POST GET; do
  aws apigatewayv2 create-route \
    --api-id "$API_ID" \
    --route-key "$METHOD /mcp" \
    --target "integrations/$INTEGRATION_ID" \
    --region "$REGION" $NO_SSL &>/dev/null || true
done

# Auto-deploy default stage
aws apigatewayv2 create-stage \
  --api-id "$API_ID" \
  --stage-name '$default' \
  --auto-deploy \
  --region "$REGION" $NO_SSL &>/dev/null || true

# Lambda permission for API GW
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text $NO_SSL)
aws lambda add-permission \
  --function-name "$FUNCTION_NAME" \
  --statement-id "apigateway-invoke-$(date +%s)" \
  --action lambda:InvokeFunction \
  --principal apigateway.amazonaws.com \
  --source-arn "arn:aws:execute-api:$REGION:$ACCOUNT_ID:$API_ID/*/*" \
  --region "$REGION" $NO_SSL &>/dev/null || true

MCP_URL="https://${API_ID}.execute-api.${REGION}.amazonaws.com/mcp"
echo ""
echo "Deployed successfully."
echo "LAMBDA_MCP_URL=$MCP_URL"
echo ""
echo "Smoke test:"
echo "  curl -X POST $MCP_URL -H 'Content-Type: application/json' -d '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\",\"params\":{}}'"
