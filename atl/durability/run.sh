#!/bin/bash
# One-command durability suite runner. Builds disposable test APKs and runs in-container ATL durability tests, and prints PASS/FAIL.
set -u
cd "$(dirname "$0")"
export TMPDIR="${TMPDIR:-$HOME/.cache/atl-gem-durability}"
mkdir -p "$TMPDIR"
overall=0

echo "=== 1. Build disposable durability test APKs ==="
if ! ./build.sh; then
  echo "FAIL  build"
  exit 1
fi

echo ""
echo "=== 2. In-container ATL durability tests (${IMAGE:-atl-test-patched}) ==="
if ! python3 ./test_container.py; then
  overall=1
fi

echo ""
if [[ $overall -eq 0 ]]; then
  echo "OVERALL: PASS"
else
  echo "OVERALL: FAIL (see findings above)"
fi
exit $overall
