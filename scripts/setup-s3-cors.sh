#!/usr/bin/env bash
# Apply the required CORS policy to the gen-ai-dev-team S3 bucket so that
# browser presigned PUT uploads from localhost:3000 are not blocked.
# Run once per bucket, and again if the bucket is ever recreated.
# Without this, browser uploads silently fail with "Failed to fetch".

set -euo pipefail

BUCKET="${S3_BUCKET:-gen-ai-dev-team}"

CORS_JSON='{
  "CORSRules": [
    {
      "AllowedOrigins": ["http://localhost:3000"],
      "AllowedMethods": ["PUT", "GET"],
      "AllowedHeaders": ["*"],
      "MaxAgeSeconds": 3000
    }
  ]
}'

echo "Applying CORS policy to bucket: $BUCKET ..."
aws s3api put-bucket-cors \
  --bucket "$BUCKET" \
  --cors-configuration "$CORS_JSON" \
  --no-verify-ssl

echo "Verifying applied policy ..."
RESULT=$(aws s3api get-bucket-cors --bucket "$BUCKET" --no-verify-ssl 2>&1)

if echo "$RESULT" | grep -q "localhost:3000"; then
  echo "SUCCESS: CORS policy applied. AllowedOrigins includes http://localhost:3000"
else
  echo "WARNING: Could not confirm policy. Response:"
  echo "$RESULT"
  echo ""
  echo "If you see SSL errors, ensure --no-verify-ssl is accepted by your AWS CLI version."
  exit 1
fi
