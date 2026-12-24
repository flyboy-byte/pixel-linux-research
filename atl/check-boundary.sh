#!/bin/bash
# Disposable local container policy check. Does not start an APK or connect to a compositor.
set -euo pipefail
cd "$(dirname "$0")"
source runtime.sh
image=${1:-atl-validation:fragment-01}
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
mkdir "$root/one" "$root/two"
for app in one two; do
  docker run --rm --network none "${runtime_args[@]}" -v "$root/$app:/data" "$image" bash -ec '
    test "$(id -u)" = 1000
    grep -Eq "^NoNewPrivs:[[:space:]]+1" /proc/self/status
    grep -Eq "^CapEff:[[:space:]]+0+$" /proc/self/status
    grep -Eq "^[^ ]+ / [^ ]+ ro," /proc/mounts
    test "$(ls /sys/class/net)" = lo
    test ! -e /var/run/docker.sock
    test ! -e /usr/bin/sudo
    test ! -e /data/prior
    test ! -e /home/b/prior
    touch /data/prior /home/b/prior
  '
  test -f "$root/$app/prior"
done
echo "PASS two separate data mounts, fresh home, read-only root, no external interface, zero effective capabilities"
