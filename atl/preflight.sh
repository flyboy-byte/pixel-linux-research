#!/bin/bash
# Local checks only. Do not label a stale or unusable test image ready.
set -euo pipefail
arch=$(uname -m)
case $arch in
  x86_64) target=amd64 ;;
  aarch64) target=arm64 ;;
  *) echo "Unsupported host $arch" >&2; exit 1 ;;
esac
node=/dev/dri/renderD128
[[ -c $node ]] || { echo "Missing $node" >&2; exit 1; }
for tag in atl-dev atl-test atl-test-patched; do
  id=$(docker image inspect --format '{{.Id}}' "$tag")
  actual=$(docker image inspect --format '{{.Architecture}}' "$id")
  [[ $actual == "$target" ]] || { echo "$tag is $actual, expected $target" >&2; exit 1; }
  echo "$tag $id $actual"
  docker run --rm --pull never --network none --cap-drop ALL --security-opt no-new-privileges \
    --device "$node" --group-add "$(stat -c %g "$node")" "$id" bash -ec '
      [[ $(id -u) != 0 && -d $HOME && -w $HOME ]] || { echo "Check runtime user and HOME" >&2; exit 1; }
      mkdir -p "$HOME/.cache" "$HOME/run"
      touch "$HOME/.cache/preflight"
      [[ -r /dev/dri/renderD128 && -w /dev/dri/renderD128 ]]
      command -v android-translation-layer dbus-run-session >/dev/null
      if [[ $1 != atl-dev ]]; then
        command -v sway grim wtype vmouse pulseaudio parecord >/dev/null
      fi
      test -s /usr/lib/java/dex/android_translation_layer/api-impl.jar
      sha256sum /usr/lib/java/dex/android_translation_layer/api-impl.jar
    ' _ "$tag"
done
echo 'PASS local image prerequisites only'
