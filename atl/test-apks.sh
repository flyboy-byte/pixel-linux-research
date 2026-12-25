#!/bin/bash
# Runs APKs under ATL on an off-screen display and records the outcome. Usage: test-apks.sh OUTDIR file.apk...
#   env: NET=bridge for internet (default none), SECS=20 before the screenshot, JOBS=3 at a time, IMAGE=atl-test
#        TAPS="x,y,wait t:some_text,,wait k:Return,,wait" clicks, types or presses a key after the first screenshot,
#        m:x:y:x2:y2,,wait drags with the mouse,
#        with a picture after each (screen is 540x1100). v:some_text,MAX,wait waits up to MAX s for exactly that text,
#        then clicks it (seen texts: OUTDIR/*/labels; d:,,2 logs the whole view tree; ATL counts the 20 px window shadow in positions, so that is taken off). s:BYTES,,MAX waits until the picture is that big: a drawn screen
#        q:,,1 closes the window as a person would and waits up to 10 s for the app to end (state "closed")
#        MEDIA=DIR uses its Music, Pictures and Videos folders (and its user-dirs.dirs) as the user's
#        SYSBUS=SOCKET is the system bus the app sees (sensors, battery); default none.
#        ONEBUS=1: it is also the session bus (vibration), and there are no file windows
#        MONITOR=portal takes the network state from the desktop portal, as atl-open does
#        KEEP_DATA=1 keeps the app's data folder
#        SCREEN="1080x2400 scale 3" sets another screen; RESIZE="44 88" shrinks the window by so many px just after it opens
#        ATL_ARGS= options for ATL; default --sdk-int=29 (Android 10, what our placeholders cover). Empty: the oldest version the app supports
# up = still running at the screenshot. Colours in the screenshot: 1 or 2 means a blank window. Look at the pictures too.
set -u
here=$(cd "$(dirname "$0")" && pwd); out=$(realpath -m "$1"); shift; mkdir -p "$out" "$here/results/cache${IMAGE#atl-test}"
mkdir -p "$out"; case $(uname -m) in aarch64) ABI=arm64-v8a;; *) ABI=x86_64;; esac; # the phone's kernel has no CPU quota (CFS_BANDWIDTH), and docker refuses --cpus there
[[ -e $(echo /sys/fs/cgroup/*.slice/cpu.max | cut -d' ' -f1) ]] && CPULIMIT='--cpus 3' || CPULIMIT=; export CPULIMIT ABI NET=${NET:-none} here out SECS=${SECS:-20} IMAGE=${IMAGE:-atl-test} RGID=$(stat -c %g /dev/dri/renderD128)
one() {
  apk=$(realpath "$1"); n=$(basename "$apk" .apk); d="$out/$n"; mkdir -p "$d/data"; rm -f "$d/shot.png" "$d/state"
  # GMS=microg.apk: install it as Play Services for this run
  [[ -n ${GMS:-} ]] && { mkdir -p "$d/data/_installed_apks_"; cp "$GMS" "$d/data/_installed_apks_/com.google.android.gms.apk"; mkdir -p "$d/data/com.google.android.gms_/lib"; unzip -qoj "$GMS" "lib/$ABI/*" -d "$d/data/com.google.android.gms_/lib"; chmod -R a+rwX "$d/data"; }
  docker run --rm --init --network ${NET:-none} --memory 2g $CPULIMIT --device /dev/dri --group-add "$RGID" \
    -e XDG_RUNTIME_DIR=/home/b/run -e PULSE_LATENCY_MSEC=60 -e SECRET_BACKEND=file -e SECRET_FILE_TEST_PATH=/out/data/test.keyring -e SECRET_FILE_TEST_PASSWORD=test -e WLR_BACKENDS=headless -e GIO_USE_NETWORK_MONITOR=${MONITOR:-netlink} ${MONITOR:+-e GIO_USE_PORTALS=1} -e WLR_LIBINPUT_NO_DEVICES=1 -e SECS -e ATL_DEBUG_KEEP_OPEN -e ATL_DISABLE_WINDOW_DECORATIONS -e ATL_DEBUG_MOUSE_BACK_SWIPE -e ATL_DEBUG_VIEWS -e ATL_DEBUG_BINDER -e ATL_DEBUG_WEBVIEW=1 -e WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS=1 -e GDK_DISABLE -e GDK_DEBUG -e ATL_DEBUG_LABELS=/out/labels -e SOUND -e JDB="${JDB:-}" ${JDB:+-e JDWP_LISTEN=8000} -e LINKER_DIE_AT_RUNTIME=1 -e TAPS="${TAPS:-}" -e SCREEN="${SCREEN:-}" -e RESIZE="${RESIZE:-}" -e ATL_ARGS="${ATL_ARGS---sdk-int=29}" -e N="$n" \
    -e ANDROID_APP_DATA_DIR=/out/data -v "$d:/out" -v "$here/results/cache${IMAGE#atl-test}:/home/b/.cache" ${SYSBUS:+-v "$SYSBUS:/opt/sysbus" -e DBUS_SYSTEM_BUS_ADDRESS=unix:path=/opt/sysbus} -e ONEBUS ${FONTS:+-v "$FONTS:/home/b/.local/share/fonts:ro"} ${MEDIA:+-v "$MEDIA/Music:/home/b/Music:ro" -v "$MEDIA/Pictures:/home/b/Pictures:ro" -v "$MEDIA/Videos:/home/b/Videos:ro" -v "$MEDIA/user-dirs.dirs:/opt/user-dirs.dirs:ro"} -v "$apk:/opt/atl/apks/$n.apk:ro" "$IMAGE" \
    bash -c 'mkdir -p -m 700 $XDG_RUNTIME_DIR; [ -f /opt/user-dirs.dirs ] && mkdir -p ~/.config && cp /opt/user-dirs.dirs ~/.config/; echo "output HEADLESS-1 resolution ${SCREEN:-540x1100}
default_border none" > /tmp/c
      sway -c /tmp/c >/out/sway.log 2>&1 & sleep 2
      [ -z "$RESIZE" ] || (export SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc* | head -1); for i in $(seq 200); do swaymsg -t get_tree | grep -q "\"app_id\": \"" && break; sleep 0.05; done; for g in $RESIZE; do swaymsg gaps bottom all set $g; sleep 0.04; done) >/out/resize.log 2>&1 &
      export WAYLAND_DISPLAY=$(ls $XDG_RUNTIME_DIR | grep -m1 "^wayland-[0-9]*$") GDK_BACKEND=wayland
      mkfifo /tmp/m; S=${SCREEN:-540x1100}; vmouse ${S%x*} ${S#*x} </tmp/m 2>/dev/null & exec 3>/tmp/m; sleep 0.5
      # a virtual sound card; whatever plays is recorded to sound.wav unless SOUND=no
      if [ "$SOUND" != no ]; then pulseaudio -n -D --exit-idle-time=-1 -L module-native-protocol-unix -L "module-null-sink sink_name=out" 2>/dev/null
        printf "pcm.!default { type pulse }\nctl.!default { type pulse }\n" > ~/.asoundrc; sleep 0.5; parecord -d out.monitor --file-format=wav /out/sound.wav 2>/dev/null & fi
      R="dbus-run-session --"; [ -n "${ONEBUS:-}" ] && { R=; export DBUS_SESSION_BUS_ADDRESS=$DBUS_SYSTEM_BUS_ADDRESS; }
      $R android-translation-layer ${ATL_ARGS:-} /opt/atl/apks/$N.apk >/out/log 2>&1 & p=$!
      [ -n "$JDB" ] && { sleep 3; (for c in $JDB; do case $c in *.*\(*|*:*) echo "stop in ${c/:/.}";; *) echo "catch $c";; esac; done; sleep 1; echo run; echo cont; for ((j=0;j<SECS*2+30;j++)); do sleep 0.5; echo where; echo cont; done) | /usr/lib/jvm/java-17-openjdk/bin/jdb -attach 8000 >/out/jdb.log 2>&1 & }
      for ((i=0;i<SECS;i++)); do kill -0 $p 2>/dev/null || break; grep -aqE "JNI DETECTED ERROR|Runtime aborting|ABORTING" /out/log && { sleep 2; kill -9 $p; break; }; sleep 1; done
      if kill -0 $p 2>/dev/null; then grim /out/shot.png; echo up >/out/state
        k=0; for t in $TAPS; do IFS=, read -r x y w <<<"$t"; k=$((k+1)); case $x in v:*) x=${x#v:}; x=${x//_/ }; hit=; was=; n=0; for ((j=0;j<${y:-25}*2;j++)); do hit=$(awk -v t="$x" "{l=\$0; sub(/^[^ ]+ [^ ]+ /,\"\",l); if (l==t) {print \$1-20, \$2-20; exit}}" /out/labels 2>/dev/null); [ -n "$hit" ] && [ "$hit" = "$was" ] && n=$((n+1)) || n=0; [ $n = 3 ] && break; was=$hit; sleep 0.5; done
          [ -n "$hit" ] || { grim /out/tap$k.png; echo "text \"$x\" never appeared" >/out/state; break; }; echo "$k $x: $hit" >>/out/clicks; echo "$hit" >&3;; s:*) for ((j=0;j<${w:-20}*2;j++)); do grim /out/tap$k.png; [ $(stat -c %s /out/tap$k.png) -ge ${x#s:} ] && break; sleep 0.5; done; w=1;; d:*) touch /out/labels.dump;; q:*) SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc* | head -1) swaymsg kill >/dev/null; for ((j=0;j<20;j++)); do kill -0 $p 2>/dev/null || { echo "closed" >/out/state; break 2; }; sleep 0.5; done;; m:*) x=${x#m:}; echo "${x//:/ }" >&3;; t:*) x=${x#t:}; wtype -s 300 -d 60 "${x//_/ }";; k:*) wtype -s 300 -k "${x#k:}";; *) echo "$x $y" >&3;; esac; sleep ${w:-2}; grim /out/tap$k.png; kill -0 $p 2>/dev/null || { echo "stopped after tap $k" >/out/state; break; }; done; else wait $p; echo "exit $? at ${i}s" >/out/state; fi
      # a crashed app can hang instead of exiting
      grep -aqE "JNI DETECTED ERROR|Runtime aborting|Fatal signal" /out/log && echo "crashed ($(cat /out/state))" >/out/state' >/dev/null 2>&1
  [[ -n ${KEEP_DATA:-} ]] || rm -rf "$d/data" # 240 MB a run with microG
  c=-; [[ -f $d/shot.png ]] && c=$(magick identify -format %k "$d/shot.png")
  e=$(grep -aE "Caused by|Exception:|Error:|what\(\)|Gdk-ERROR|JNI DETECTED" "$d/log" | grep -av portal | head -1 | sed 's/^ *//' | cut -c1-130)
  printf '%s\t%s\tcolours %s\t%s\t%s\n' "$n" "$(cat "$d/state" 2>/dev/null || echo 'no result')" "$c" "$(sha256sum "$apk" | cut -c1-8)" "$e"
}
export -f one
printf '%s\n' "$@" | xargs -P "${JOBS:-3}" -I{} bash -c 'one "{}"' | sort | tee "$out/summary.tsv"
