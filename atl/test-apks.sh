#!/bin/bash
# Runs APKs under ATL on an off-screen display and records the outcome. Usage: test-apks.sh OUTDIR file.apk...
#   env: NET=bridge for internet (default none), SECS=20 before the screenshot, JOBS=3 at a time, IMAGE=atl-test
# up = still running at the screenshot. Colours in the screenshot: 1 or 2 means a blank window. Look at the pictures too.
set -u
here=$(cd "$(dirname "$0")" && pwd); out=$(realpath -m "$1"); shift; mkdir -p "$out" "$here/results/cache${IMAGE#atl-test}"
mkdir -p "$out"; export NET=${NET:-none} here out SECS=${SECS:-20} IMAGE=${IMAGE:-atl-test} RGID=$(stat -c %g /dev/dri/renderD128)
one() {
  apk=$(realpath "$1"); n=$(basename "$apk" .apk); d="$out/$n"; mkdir -p "$d/data"; rm -f "$d/shot.png" "$d/state"
  docker run --rm --init --network ${NET:-none} --memory 2g --cpus 3 --device /dev/dri --group-add "$RGID" \
    -e XDG_RUNTIME_DIR=/home/b/run -e WLR_BACKENDS=headless -e WLR_LIBINPUT_NO_DEVICES=1 -e SECS -e N="$n" \
    -e ANDROID_APP_DATA_DIR=/out/data -v "$d:/out" -v "$here/results/cache${IMAGE#atl-test}:/home/b/.cache" -v "$apk:/opt/atl/apks/$n.apk:ro" "$IMAGE" \
    bash -c 'mkdir -p -m 700 $XDG_RUNTIME_DIR; echo "output HEADLESS-1 resolution 540x1100
default_border none" > /tmp/c
      sway -c /tmp/c >/out/sway.log 2>&1 & sleep 2
      export WAYLAND_DISPLAY=$(ls $XDG_RUNTIME_DIR | grep -m1 "^wayland-[0-9]*$") GDK_BACKEND=wayland
      dbus-run-session -- android-translation-layer /opt/atl/apks/$N.apk >/out/log 2>&1 & p=$!
      for ((i=0;i<SECS;i++)); do kill -0 $p 2>/dev/null || break; sleep 1; done
      if kill -0 $p 2>/dev/null; then grim /out/shot.png; echo up >/out/state; else wait $p; echo "exit $? at ${i}s" >/out/state; fi' >/dev/null 2>&1
  c=-; [[ -f $d/shot.png ]] && c=$(magick identify -format %k "$d/shot.png")
  e=$(grep -aE "Caused by|Exception:|Error:|what\(\)|Gdk-ERROR|JNI DETECTED" "$d/log" | grep -av portal | head -1 | sed 's/^ *//' | cut -c1-130)
  printf '%s\t%s\tcolours %s\t%s\t%s\n' "$n" "$(cat "$d/state" 2>/dev/null || echo 'no result')" "$c" "$(sha256sum "$apk" | cut -c1-8)" "$e"
}
export -f one
printf '%s\n' "$@" | xargs -P "${JOBS:-3}" -I{} bash -c 'one "{}"' | sort | tee "$out/summary.tsv"
