#!/usr/bin/env bash
# Build the Lambda Layer ZIP containing all heavy Python dependencies.
# Run from the lambda/ directory.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

rm -rf python layer.zip
mkdir -p python/lib/python3.14/site-packages

pip install -r layer-requirements.txt \
  --platform manylinux2014_x86_64 \
  --python-version 3.14 \
  --implementation cp \
  --only-binary=:all: \
  --target python/lib/python3.14/site-packages/

cd python && zip -r ../layer.zip . && cd ..
rm -rf python

SIZE=$(du -sh layer.zip | cut -f1)
echo "layer.zip built: $SIZE"
