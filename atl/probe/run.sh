#!/bin/bash
# Runs the probe twice under ATL with a fresh data folder. Press the buttons, Save, close, check run 2 shows the values.
set -u
cd "$(dirname "$0")"
command -v android-translation-layer >/dev/null || { echo "ATL is not installed"; exit 1; }
root=$(mktemp -d); mkdir "$root/data"
echo "results in $root ($(uname -m), page size $(getconf PAGESIZE))"
for run in 1 2; do
  ANDROID_APP_DATA_DIR="$root/data" android-translation-layer out/probe.apk >"$root/run-$run.log" 2>&1
  echo "run $run exit $?"; grep ATLPROBE "$root/run-$run.log"
done
find "$root/data" -type f
