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
# FILL=29 (default) adds logging placeholders for everything of that Android version that ATL lacks; FILL=0 leaves them out
if [ "${FILL:=29}" != 0 ]; then
  here=$(cd "$(dirname "$0")" && pwd); w=$src/build/fill; sdk=${ANDROID_HOME:-$HOME/Android/Sdk}; p=$(ls -d "$sdk"/platforms/android-3[0-9] | sort -V | tail -1)
  # $w/lib needs asm and asm-tree 9.x (any Gradle has them in its lib folder)
  docker run --rm --init --network none --cpuset-cpus 4-9 --memory 3g -v "$here/fill:/fill:ro" -v "$w:/w" -v "$p:/p:ro" -v "$src/build:/build:ro" atl-dev \
    /usr/lib/jvm/java-17-openjdk/bin/java -cp '/w/lib/*' /fill/Fill.java /build/src/api-impl/hax.jar /p/android.jar /p/data/api-versions.xml "$FILL" /w/filled.jar
  "$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)/d8" --min-api 29 --lib "$p/android.jar" --output "$w/api-impl.jar" "$w/filled.jar" 2>"$w/d8.log" || { tail -5 "$w/d8.log"; exit 1; }
  cp "$w/api-impl.jar" "$src/build/inst/usr/lib/java/dex/android_translation_layer/api-impl.jar"
fi
# our wolfSSL fix, when rebuild-wolfssl.sh has built it
if [ -d "$src/wolf-out/usr" ]; then cp -R "$src/wolf-out/usr" "$src/build/inst/"; fi
# our C library bridge, when rebuild-bionic.sh has built it
if [ -d "$src/bionic-out/usr" ]; then cp -a "$src/bionic-out/usr" "$src/build/inst/"; fi
# our Java library classes, when rebuild-coreoj.sh has built them
if [ -d "$src/coreoj-out/usr" ]; then cp -R "$src/coreoj-out/usr" "$src/build/inst/"; fi
old=$(docker images -q atl-test-patched:latest)
printf 'FROM atl-test\nCOPY usr /usr\n' | docker build -q -t atl-test-patched -f - "$src/build/inst"
# the image this one replaces (7 GB listed, little of it its own)
[ -z "$old" ] || [ "$old" = "$(docker images -q atl-test-patched:latest)" ] || docker rmi "$old" >/dev/null 2>&1 || echo "the old image $old is still in use: docker rmi $old later" >&2
