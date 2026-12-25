#!/bin/bash
# The desktop's word on whether the probe's window keeps the screen on, each half second while test-apks.sh runs it: watch.sh OUTDIR
# Expected: on for the flag, off, on for the wake lock, off, on 3 s for the timed one, off, on for the view, off to the end.
set -u
here=$(cd "$(dirname "$0")" && pwd); cd "$here/../.." || exit 1; mkdir -p "$1"
SECS=30 ./test-apks.sh "$1" probes/awake/out/awake.apk & t=$!
was=; s=$(date +%s%N)
while kill -0 $t 2>/dev/null; do
  c=$(docker ps -q --filter "volume=$(realpath "$1")/awake" | head -1)
  now=$([ -n "$c" ] && docker exec "$c" bash -c 'SWAYSOCK=$(ls /home/b/run/sway-ipc* | head -1) swaymsg -t get_tree' 2>/dev/null | python3 -c '
import json, sys
def walk(n):
    if n.get("idle_inhibitors"): yield n["idle_inhibitors"]["application"]
    for c in n.get("nodes", []) + n.get("floating_nodes", []): yield from walk(c)
try: print(" ".join(walk(json.load(sys.stdin))))
except ValueError: pass')
  [ "$now" = "$was" ] || echo "$(( ($(date +%s%N) - s) / 100000000 ))ds ${now:-no window}"
  was=$now; sleep 0.4
done
wait $t; tr -d '\0' < "$1/awake/log" | grep -a "STEP" | sed 's/.*STEP//'
