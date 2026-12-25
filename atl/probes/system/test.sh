#!/bin/bash
# test.sh OUT: runs the probe, then its player with the desktop's media keys pressed over D-Bus
#   env: IMAGE (speech needs one with a voice: pacman -S espeak-ng)
set -u; out=$(realpath -m "${1:?output directory}"); cd "$(dirname "$0")/../.." || exit 1; mkdir -p "$out"
export IMAGE=${IMAGE:-atl-test-patched} NET=none JOBS=1 GMS=
SECS=36 ./test-apks.sh "$out/parts" probes/system/out/system.apk >/dev/null 2>&1
tr -d '\0' <"$out/parts/system/log" | grep -a PROBE | cut -d: -f2-
n=$(tr -d '\0' <"$out/parts/system/log" | grep -ac 'from markup due') # the text above has & and <; GTK complains if it is given it as markup
[[ $n == 0 ]] && echo "ok   & and < are drawn as they are" || echo "bad  text with & or < was taken for markup, $n times"
SECS=18 ATL_ARGS="--sdk-int=29 -e keys=1" ./test-apks.sh "$out/keys" probes/system/out/system.apk >/dev/null 2>&1 & run=$!
for ((i = 0; i < 60; i++)); do c=$(docker ps -q --filter "ancestor=$IMAGE" --filter "volume=$out/keys/system" | head -1); [[ $c ]] && break; sleep 0.3; done
docker exec "$c" bash -c 'for i in $(seq 40); do p=$(pgrep -f "^android-translation-layer" | head -1); [ "$p" ] && export "$(tr "\0" "\n" </proc/$p/environ | grep ^DBUS_SESSION)" && busctl --user --list 2>/dev/null | grep -q mpris && break; sleep 0.4; done
  n=$(busctl --user --list | grep -o "org.mpris[^ ]*" | head -1); echo "     player: $n"
  P="$n /org/mpris/MediaPlayer2 org.mpris.MediaPlayer2.Player"
  busctl --user get-property $P Metadata PlaybackStatus Position
  for k in Play PlayPause Next Previous; do busctl --user call $P $k; sleep 0.4; busctl --user get-property $P PlaybackStatus; done
  busctl --user call $P Seek x 5000000; sleep 0.4; busctl --user call $P SetPosition ox /org/mpris/MediaPlayer2/Track/0 42000000; sleep 0.4; busctl --user get-property $P Position'
wait $run
got=$(tr -d '\0' <"$out/keys/system/log" | grep -aoP 'key: \K.*' | paste -sd,); want='play,pause,next,previous,seek 25000,seek 42000'
[[ $got == "$want" ]] && echo "ok   media keys: $got" || echo "bad  media keys: $got (wanted $want)"
