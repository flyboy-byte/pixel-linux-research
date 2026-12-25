#!/bin/bash
# run.sh OUTDIR: the app copies and another program pastes, then the other way round. Needs wl-clipboard here, not in the image
set -u; cd "$(dirname "$0")/../.."; out=$1; export NET=none JOBS=1 SECS=25
./test-apks.sh "$out" probes/clipboard/out/clipboard.apk > "$out.txt" & log=$out/clipboard/log
sleep 3; c=; for i in $(docker ps -q); do docker inspect -f '{{range .Mounts}}{{.Source}} {{end}}' "$i" | grep -qF "$out/clipboard " && c=$i; done
[ -n "$c" ] || { echo "bad  the app did not start"; exit 1; }
for p in wl-copy wl-paste; do docker cp -q /usr/bin/$p "$c:/tmp/"; done
other() { docker exec -i -e XDG_RUNTIME_DIR=/home/b/run -e WAYLAND_DISPLAY=wayland-1 "$c" timeout ${T:-4} "$@"; }
# only a program with the keyboard's focus may use the clipboard, and this screen has no keyboard of its own
T=40 other wtype -s 2500 -k Shift_L -s 2000 -k Shift_L -s 30000 -k Shift_L & 
for _ in $(seq 60); do sleep 0.5; grep -aq READY "$log" 2>/dev/null && break; done
sleep 1; t=$(other /tmp/wl-paste -n); [ "$t" = "grün €🙂" ] && echo "ok   another program pastes it" || echo "bad  another program pastes: $t"
t=$(other /tmp/wl-paste -n -t text/html); [ "$t" = "<b>grün</b>" ] && echo "ok   and as HTML" || echo "bad  as HTML: $t"
printf 'from outside' | other /tmp/wl-copy; sleep 1; other /tmp/wl-copy -c; sleep 1; printf 'again' | other /tmp/wl-copy; wait
tr -d '\0' < "$log" | grep -aE 'PROBE|FATAL|JNI DET' | sed 's/.*): //'; cat "$out.txt"
