#!/usr/bin/env bash
set -euo pipefail

# Read the hook event JSON from stdin.
# Exit early if stop_hook_active is true to prevent infinite loops.
input=$(cat)
if echo "$input" | grep -q '"stop_hook_active":\s*true'; then
  exit 0
fi

VENV_PYTHON="/locust/.venv/bin/python"
TEST_FILE="locust/test/test_history.py"

if [ ! -f "$TEST_FILE" ]; then
  echo "No test file at $TEST_FILE — skipping." >&2
  exit 0
fi

if ! "$VENV_PYTHON" -m pytest "$TEST_FILE" -x -q 2>&1; then
  echo "Tests failed in $TEST_FILE — builder cannot finish while tests are red." >&2
  exit 2
fi
