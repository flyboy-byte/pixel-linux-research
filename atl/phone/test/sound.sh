#!/bin/bash
# The play-only sound socket on this computer: an app plays, but can't record, change volumes or load modules. Silent.
set -u; cd "$(dirname "$0")/.."; r=$XDG_RUNTIME_DIR/pulse; bad=0; real=unix:$r/native; def=$(pactl get-default-sink)
[ -S "$r/atl-sound" ] || { pipewire -c "$PWD/atl-sound.conf" 2>/dev/null & p=$!; sleep 1.5; }
m=$(pactl load-module module-null-sink sink_name=atltest)
ok() { if [ "$2" "$3" "$4" ]; then echo "ok   $1"; else echo "bad  $1 ($2)"; bad=1; fi; }
heard() { PULSE_SERVER=$1 timeout 4 parec -d atltest.monitor --latency-msec=50 --raw 2>/dev/null | wc -c; }
app() { PULSE_SERVER=unix:$r/atl-sound "$@" >/dev/null 2>&1; }
app timeout 11 pacat -d atltest --raw /dev/zero & sleep 1
ok "an app plays" "$(pw-link -l | grep -c pacat)" -gt 0
ok "a recorder of the user's gets sound (control)" "$(heard "$real")" -gt 0
ok "a recorder of the app gets nothing" "$(heard "unix:$r/atl-sound")" -eq 0
app pactl set-sink-volume atltest 40%; ok "volume stays" "$(pactl get-sink-volume atltest | grep -o '[0-9]*%' | head -1 | tr -d %)" -eq 100
now=$(pactl get-default-sink); app pactl set-default-sink atltest; ok "default output stays" "$(pactl get-default-sink)" = "$now"
app pactl load-module module-null-sink sink_name=atlapp; ok "no modules" "$(pactl list short modules | grep -c atlapp)" -eq 0
sleep 1; pactl unload-module "$m"; [ "$(pactl get-default-sink)" = "$def" ] || pactl set-default-sink "$def"
[ -z "${p:-}" ] || kill "$p"; exit $bad
