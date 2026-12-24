#!/bin/bash
# Two apps write distinct sentinels. A later run must fail to read the sibling
# path unless that directory is deliberately mounted. Launch flags match persistence.sh.
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "${1:?new output directory}")
apk=$(realpath -e "${2:-probes/isolation/out/isolation.apk}")
image=$(docker image inspect --format '{{.Id}}' atl-test-patched)
mkdir -p "$(dirname "$out")"
mkdir -m 700 "$out"
mkdir "$out/one" "$out/two"
cp "$apk" "$out/isolation.apk"
{
  echo "$image"
  uname -m
  sha256sum "$out/isolation.apk"
} > "$out/inputs"

run() {
  local name=$1 data=$2
  shift 2
  local docker_args=()
  while [[ ${1:-} == -v ]]; do
    docker_args+=("$1" "$2")
    shift 2
  done
  timeout -k 5 75 docker run --rm --init --network none --cap-drop ALL \
    --security-opt no-new-privileges --pids-limit 512 --memory 2g --cpus 2 \
    --device /dev/dri/renderD128 --group-add "$(stat -c %g /dev/dri/renderD128)" \
    -v "$out/$data:/data" -v "$out/isolation.apk:/opt/atl/apks/isolation.apk:ro" \
    -e ANDROID_APP_DATA_DIR=/data -e XDG_RUNTIME_DIR=/home/b/run \
    -e WLR_BACKENDS=headless -e WLR_LIBINPUT_NO_DEVICES=1 -e GDK_BACKEND=wayland \
    "${docker_args[@]}" \
    "$image" bash -ec '
      mkdir -p -m 700 "$XDG_RUNTIME_DIR"
      sway -c /dev/null >/tmp/sway.log 2>&1 &
      for i in {1..100}; do
        for socket in "$XDG_RUNTIME_DIR"/wayland-*; do
          if [[ -S $socket ]]; then
            export WAYLAND_DISPLAY=${socket##*/}
            exec dbus-run-session -- android-translation-layer "$@" /opt/atl/apks/isolation.apk
          fi
        done
        sleep 0.1
      done
      cat /tmp/sway.log >&2
      exit 1
    ' _ "$@" >"$out/$name.log" 2>&1
}

expect() {
  grep -aFq "$2" "$out/$1.log" || {
    echo "FAIL $1 expected $2" >&2
    exit 1
  }
}

run one one -e token=token-one
expect one 'wrote=token-one sibling=none'
test "$(cat "$out/one/isolation.apk_/files/sentinel")" = token-one

run two two -e token=token-two
expect two 'wrote=token-two sibling=none'
test "$(cat "$out/two/isolation.apk_/files/sentinel")" = token-two

grep -Rqa token-two "$out/one" && { echo 'FAIL sibling token leaked into one' >&2; exit 1; }
grep -Rqa token-one "$out/two" && { echo 'FAIL sibling token leaked into two' >&2; exit 1; }

# The recorded files dir is /data/isolation.apk_/files. Use that same relative path.
sibling=/sibling/isolation.apk_/files/sentinel

run denied one -e token=token-one -e "sibling=$sibling"
expect denied 'wrote=token-one sibling=unreadable'

run granted one -v "$out/two:/sibling:ro" -e token=token-one -e "sibling=$sibling"
expect granted "wrote=token-one sibling=token-two"

echo 'PASS own writes verified; sibling unreadable until mounted; mounted read returned the sibling sentinel' | tee "$out/result"
