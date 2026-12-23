#!/bin/bash
# Runs APKs under ATL on an off-screen display and records the outcome. Usage: test-apks.sh OUTDIR file.apk...
#   env: NET=bridge for internet (default none), SECS=20 before the screenshot, JOBS=3 at a time, IMAGE=atl-test
#        TAPS="x,y,wait t:some_text,,wait k:Return,,wait" clicks, types or presses a key after the first screenshot,
#        with a picture after each (screen is 540x1100)
# up = still running at the screenshot. Colours in the screenshot: 1 or 2 means a blank window. Look at the pictures too.
set -u
here=$(cd "$(dirname "$0")" && pwd); out=$(realpath -m "$1"); shift; mkdir -p "$out" "$here/results/cache${IMAGE#atl-test}"
mkdir -p "$out"; export NET=${NET:-none} here out SECS=${SECS:-20} IMAGE=${IMAGE:-atl-test} RGID=$(stat -c %g /dev/dri/renderD128)
one() {
  apk=$(realpath "$1"); n=$(basename "$apk" .apk); d="$out/$n"; mkdir -p "$d/data"; rm -f "$d/shot.png" "$d/state"
  # GMS=microg.apk: install it as Play Services for this run
  [[ -n ${GMS:-} ]] && { mkdir -p "$d/data/_installed_apks_"; cp "$GMS" "$d/data/_installed_apks_/com.google.android.gms.apk"; mkdir -p "$d/data/com.google.android.gms_/lib"; unzip -qoj "$GMS" "lib/x86_64/*" -d "$d/data/com.google.android.gms_/lib"; chmod -R a+rwX "$d/data"; }
  docker run --rm --init --network ${NET:-none} --memory 2g --cpus 3 --device /dev/dri --group-add "$RGID" \
    -e XDG_RUNTIME_DIR=/home/b/run -e WLR_BACKENDS=headless -e WLR_LIBINPUT_NO_DEVICES=1 -e SECS -e ATL_DEBUG_KEEP_OPEN -e ATL_DEBUG_VIEWS -e JDB="${JDB:-}" ${JDB:+-e JDWP_LISTEN=8000} -e LINKER_DIE_AT_RUNTIME=1 -e TAPS="${TAPS:-}" -e ATL_ARGS="${ATL_ARGS:-}" -e N="$n" \
    -e ANDROID_APP_DATA_DIR=/out/data -v "$d:/out" -v "$here/results/cache${IMAGE#atl-test}:/home/b/.cache" -v "$apk:/opt/atl/apks/$n.apk:ro" "$IMAGE" \
    bash -c 'mkdir -p -m 700 $XDG_RUNTIME_DIR; echo "output HEADLESS-1 resolution 540x1100
default_border none" > /tmp/c
      sway -c /tmp/c >/out/sway.log 2>&1 & sleep 2
      export WAYLAND_DISPLAY=$(ls $XDG_RUNTIME_DIR | grep -m1 "^wayland-[0-9]*$") GDK_BACKEND=wayland
      mkfifo /tmp/m; vmouse 540 1100 </tmp/m 2>/dev/null & exec 3>/tmp/m; sleep 0.5
      dbus-run-session -- android-translation-layer ${ATL_ARGS:-} /opt/atl/apks/$N.apk >/out/log 2>&1 & p=$!
      [ -n "$JDB" ] && { sleep 3; (for c in $JDB; do case $c in *.*\(*|*:*) echo "stop in ${c/:/.}";; *) echo "catch $c";; esac; done; sleep 1; echo run; echo cont; for ((j=0;j<SECS*2;j++)); do sleep 0.5; echo where; echo cont; done) | /usr/lib/jvm/java-17-openjdk/bin/jdb -attach 8000 >/out/jdb.log 2>&1 & }
      for ((i=0;i<SECS;i++)); do kill -0 $p 2>/dev/null || break; grep -aqE "JNI DETECTED ERROR|Runtime aborting|ABORTING" /out/log && { sleep 2; kill -9 $p; break; }; sleep 1; done
      if kill -0 $p 2>/dev/null; then grim /out/shot.png; echo up >/out/state
        k=0; for t in $TAPS; do IFS=, read -r x y w <<<"$t"; k=$((k+1)); case $x in t:*) x=${x#t:}; wtype -s 300 -d 60 "${x//_/ }";; k:*) wtype -s 300 -k "${x#k:}";; *) echo "$x $y" >&3;; esac; sleep ${w:-2}; grim /out/tap$k.png; kill -0 $p 2>/dev/null || { echo "stopped after tap $k" >/out/state; break; }; done; else wait $p; echo "exit $? at ${i}s" >/out/state; fi' >/dev/null 2>&1
  c=-; [[ -f $d/shot.png ]] && c=$(magick identify -format %k "$d/shot.png")
  e=$(grep -aE "Caused by|Exception:|Error:|what\(\)|Gdk-ERROR|JNI DETECTED" "$d/log" | grep -av portal | head -1 | sed 's/^ *//' | cut -c1-130)
  printf '%s\t%s\tcolours %s\t%s\t%s\n' "$n" "$(cat "$d/state" 2>/dev/null || echo 'no result')" "$c" "$(sha256sum "$apk" | cut -c1-8)" "$e"
}
export -f one
printf '%s\n' "$@" | xargs -P "${JOBS:-3}" -I{} bash -c 'one "{}"' | sort | tee "$out/summary.tsv"
