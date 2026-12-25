#!/bin/bash
# run.sh OUTDIR: every kind of alarm; then the app is killed and started again, and must hear what it left.
# Last, the same with a start in the background: no window, and it ends by itself; with an alarm that opens a screen; and opened by hand
set -u; cd "$(dirname "$0")/../.."; export NET=none JOBS=1
show() { tr -d '\0' < "$1/alarms/log" | grep -aE 'PROBE|FATAL|nothing left|alarms from' | sed 's/.*): //'; }
rm -rf "$1/alarms/data"
for run in 1 2; do
  SECS=$((run * 9 - 1)) KEEP_DATA=1 ./test-apks.sh "$1" probes/alarms/out/alarms.apk >/dev/null
  show "$1"
done
back() { b=$1/$2; rm -rf "$b/alarms/data"; SECS=6 KEEP_DATA=1 ./test-apks.sh "$b" probes/alarms/out/alarms.apk >/dev/null
  [ "$2" != background-screen ] || touch "$b/alarms/data/alarms.apk_/show"
  [ "$2" != background-opened ] || { sleep 9; : > "$b/alarms/data/alarms.apk_/atl-show"; } &   # opened by hand meanwhile
  { echo "== $2"; ATL_ARGS="--sdk-int=29 --background" SECS=24 KEEP_DATA=1 ./test-apks.sh "$b" probes/alarms/out/alarms.apk | cut -f1-3; show "$b"; } > "$b/said"; }
back "$1" background & back "$1" background-screen & back "$1" background-opened & wait; cat "$1"/background*/said
