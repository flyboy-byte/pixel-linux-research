#!/bin/bash
# One-command durability suite runner. Builds disposable test APKs, runs host atl-app/atl-open
# tests and in-container ATL durability tests, and fails if either fails or ran zero tests.
set -u
cd "$(dirname "$0")"
export TMPDIR="${TMPDIR:-$HOME/.cache/atl-gem-durability}"
export IMAGE="${IMAGE:-atl-test-lc}"
mkdir -p "$TMPDIR"
overall=0

run_part() {
  local label="$1" script="$2" pattern="$3"
  local log
  log=$(mktemp "$TMPDIR/part.XXXXXX")
  python3 "$script" 2>&1 | tee "$log"
  local rc=${PIPESTATUS[0]}
  local total
  total=$(grep -E "$pattern" "$log" | tail -1 | sed -n 's/.*(\([0-9][0-9]*\) total).*/\1/p')
  rm -f "$log"
  if [[ $rc -ne 0 ]]; then
    echo "FAIL  $label (exit $rc)"
    overall=1
  elif [[ -z "$total" || "$total" -eq 0 ]]; then
    echo "FAIL  $label (ran 0 tests or missing summary)"
    overall=1
  fi
}

../stamp.sh "$IMAGE" || overall=1

echo ""
echo "=== 1. Build disposable durability test APKs ==="
if ! ./build.sh; then
  echo "FAIL  build"
  exit 1
fi

echo ""
echo "=== 2. Host atl-app / atl-open durability tests ==="
run_part "host" "./test_atl_app.py" "^SUMMARY atl-app/atl-open:"

echo ""
echo "=== 3. In-container ATL durability tests ($IMAGE) ==="
run_part "container" "./test_container.py" "^SUMMARY container:"

echo ""
if [[ $overall -eq 0 ]]; then
  echo "OVERALL: PASS"
else
  echo "OVERALL: FAIL (see findings above)"
fi
exit $overall
