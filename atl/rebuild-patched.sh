#!/bin/bash
# Builds ../../atl-src/android_translation_layer (our patched ATL) and puts it in the image atl-test-patched.
# Then: IMAGE=atl-test-patched ./test-apks.sh OUTDIR app.apk
set -euo pipefail
src=$(cd "$(dirname "$0")/../../atl-src" && pwd); mkdir -p "$src/build"
docker run --rm --init --cpuset-cpus 4-9 --memory 4g -v "$src/android_translation_layer:/src" -v "$src/build:/build" atl-dev bash -c '
  set -e; export JAVA_HOME=/usr/lib/jvm/java-17-openjdk PATH=/usr/lib/jvm/java-17-openjdk/bin:$PATH; cd /src
  [ -f /build/build.ninja ] || { meson subprojects download; arch-meson . /build -Ddownload_tool_deps=true; } >/dev/null
  ninja -C /build 2>&1 | grep -E "error|FAILED|^ninja" | head -40 || true; ninja -C /build >/dev/null
  rm -rf /build/inst; DESTDIR=/build/inst meson install --no-rebuild -C /build >/dev/null'
printf 'FROM atl-test\nCOPY usr /usr\n' | docker build -q -t atl-test-patched -f - "$src/build/inst"
