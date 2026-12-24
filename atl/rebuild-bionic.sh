#!/bin/bash
# Builds our bionic_translation (../../atl-src/bionic_translation: the bridge from Android's C library to Linux's).
# rebuild-patched.sh puts the result in the image.
set -euo pipefail
src=$(cd "$(dirname "$0")/../../atl-src" && pwd); mkdir -p "$src/bionic-out"
docker run --rm --network none -u "$(id -u)" -e HOME=/tmp -v "$src/bionic_translation:/s:ro" -v "$src/bionic-out:/o" atl-dev bash -c '
  meson setup /tmp/b /s --prefix=/usr --buildtype=release >/tmp/log && ninja -C /tmp/b >>/tmp/log 2>&1 && DESTDIR=/tmp/i meson install -C /tmp/b >>/tmp/log 2>&1 || { tail -30 /tmp/log; exit 1; }
  mkdir -p /o/usr/lib; cp -a /tmp/i/usr/lib/libc_bio.so* /o/usr/lib/; ls /o/usr/lib'
