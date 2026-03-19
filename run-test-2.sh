#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [[ -z "${GEMINI_API_KEY:-}" ]]; then
  echo "Error: GEMINI_API_KEY environment variable is not set." >&2
  exit 2
fi

PDF_PATH="./test-2.pdf"
EXPECTED_PATH="./test-2.txt"
OUT_JSON="./idp-test-2-last-response.json"

if [[ ! -f "$PDF_PATH" ]]; then
  echo "Error: PDF not found: $PDF_PATH" >&2
  exit 2
fi

if [[ ! -f "$EXPECTED_PATH" ]]; then
  echo "Error: Expected file not found: $EXPECTED_PATH" >&2
  exit 2
fi

python ./idp-gemini-test.py \
  --pdf "$PDF_PATH" \
  --expected "$EXPECTED_PATH" \
  --out-json "$OUT_JSON" \
  --temperature 0.0 \
  ${IDP_MODEL:+--model "$IDP_MODEL"}

echo "PASS/FAIL is determined by idp-gemini-test.py exit code."

