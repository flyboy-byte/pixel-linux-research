#!/bin/bash
# Builds and runs the AudioTrack.addOnRoutingChangedListener reproducer under ATL.
# Exits 0 if ATL supports the method (PASS), 1 if it fails with NoSuchMethodError/Throwable (FAIL).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
atl_dir=$(cd "$here/../.." && pwd)
img=${IMAGE:-atl-test-lc}
out=${OUT:-"$here/out/run"}

"$here/build.sh"
rm -rf "$out" && mkdir -p "$out"
"$atl_dir/stamp.sh" "$img"
JOBS=1 IMAGE="$img" SECS=${SECS:-15} SOUND=no "$atl_dir/test-apks.sh" "$out" "$here/out/repro-audio-routing.apk"
echo "--- repro log ---"
tr -d '\0' < "$out/repro-audio-routing/log" | grep -a "AudioRoutingRepro" || true
if tr -d '\0' < "$out/repro-audio-routing/log" | grep -aq "AudioRoutingRepro.*PASS:"; then
  echo "RESULT: PASS"
  exit 0
fi
echo "RESULT: FAIL (reproduced)"
exit 1
