#!/bin/bash
# Exercise SharedPreferences across two clean processes and a fresh-data control.
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "${1:?new output directory}")
apk=$(realpath -e "${2:-probe/out/probe.apk}")
jar=$(realpath -e "${3:?matching unfilled api-impl.jar}")
image=$(docker image inspect --format '{{.Id}}' atl-test-patched)
mkdir -p "$(dirname "$out")"
mkdir -m 700 "$out"
mkdir "$out/shared" "$out/fresh"
cp "$jar" "$out/unfilled.jar"
cp "$apk" "$out/probe.apk"
token=$(od -An -N8 -tx1 /dev/urandom | tr -d ' ')
{
  echo "$image"
  uname -m
  sha256sum "$out/probe.apk" "$out/unfilled.jar"
} > "$out/inputs"
run() {
  local name=$1 data=$2 value=$3
  timeout -k 5 75 docker run --rm --init --network none --cap-drop ALL \
    --security-opt no-new-privileges --pids-limit 512 --memory 2g --cpus 2 \
    --device /dev/dri/renderD128 --group-add "$(stat -c %g /dev/dri/renderD128)" \
    -v "$out/$data:/data" -v "$out/probe.apk:/opt/atl/apks/probe.apk:ro" \
    -v "$out/unfilled.jar:/usr/lib/java/dex/android_translation_layer/api-impl.jar:ro" \
    -e ANDROID_APP_DATA_DIR=/data -e XDG_RUNTIME_DIR=/home/b/run \
    -e WLR_BACKENDS=headless -e WLR_LIBINPUT_NO_DEVICES=1 -e GDK_BACKEND=wayland \
    "$image" bash -ec '
      mkdir -p -m 700 "$XDG_RUNTIME_DIR"
      sway -c /dev/null >/tmp/sway.log 2>&1 &
      for i in {1..100}; do
        for socket in "$XDG_RUNTIME_DIR"/wayland-*; do
          if [[ -S $socket ]]; then
            export WAYLAND_DISPLAY=${socket##*/}
            exec dbus-run-session -- android-translation-layer -e "auto=$1" /opt/atl/apks/probe.apk
          fi
        done
        sleep 0.1
      done
      cat /tmp/sway.log >&2
      exit 1
    ' _ "$value" >"$out/$name.log" 2>&1
  if grep -aqF ATL-FILL "$out/$name.log"; then echo "Unexpected placeholder" >&2; exit 1; fi
}
expect() {
  grep -aEq "ATLPROBE.*$2([^0-9]|$)" "$out/$1.log" || {
    echo "FAIL $1 expected $2" >&2
    exit 1
  }
}
run write shared "$token"
expect write 'create loaded text= count=0'
expect write "save ok=true text=$token count=2"
run read shared second
expect read "create loaded text=$token count=2"
expect read 'save ok=true text=second count=4'
run control fresh control
expect control 'create loaded text= count=0'
expect control 'save ok=true text=control count=2'
echo 'PASS persisted token and counter, fresh control started empty' | tee "$out/result"
