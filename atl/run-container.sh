#!/bin/bash
# Opens an APK with ATL in the container: Wayland window, GPU, no network. App data stays in results/data between runs.
#   ./run-container.sh [ATL options] [-- file.apk]     default: the probe
#   ./run-container.sh -e "auto=lynx 42"               the probe fills in, adds twice, saves and closes by itself
# The long mount folder is needed: ATL r1396 aborts when the whole APK path is under 17 characters.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
opts=(); while (($#)) && [[ $1 != -- ]]; do opts+=("$1"); shift; done
apk=$(realpath "${2:-$here/probe/out/probe.apk}")
data=${ATL_DATA:-data}; mkdir -p "$here/results/$data" "$here/results/cache"
exec docker run --rm --network none --device /dev/dri \
  -v "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY:/tmp/wayland-0" -e WAYLAND_DISPLAY=wayland-0 -e XDG_RUNTIME_DIR=/tmp -e GDK_BACKEND=wayland \
  -e ANDROID_APP_DATA_DIR="/results/$data" -v "$here/results:/results" -v "$here/results/cache:/home/b/.cache" \
  -v "$apk:/opt/atl/apks/$(basename "$apk"):ro" atl-dev dbus-run-session -- android-translation-layer "${opts[@]}" "/opt/atl/apks/$(basename "$apk")"
