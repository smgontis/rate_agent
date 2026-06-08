#!/usr/bin/env bash
# Build the Lambda function ZIP (code only — no deps, those are in the Layer).
# Run from the lambda/ directory.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$SCRIPT_DIR"

rm -rf package function.zip
mkdir -p package/parser

cp server.py handler.py package/
cp "$REPO_ROOT/backend/src/parser/pdf_parser.py" package/parser/pdf_parser.py
cp "$REPO_ROOT/backend/src/parser/__init__.py" package/parser/__init__.py

cd package && zip -r ../function.zip . && cd ..
rm -rf package

SIZE=$(du -sh function.zip | cut -f1)
echo "function.zip built: $SIZE"
unzip -l function.zip | grep pdf_parser
