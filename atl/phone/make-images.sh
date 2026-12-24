#!/bin/bash
# On the phone, as root, after build-inside.sh: turns /home/atl-root into the Docker images the laptop's tests use, so the
# same test-apks.sh and baseline.sh run here unchanged. make-images.sh [BENCH]   (BENCH holds w/atl and atl-src)
#   atl-dev: ATL as released   atl-test: plus the off-screen display   atl-test-patched: plus our patched ATL
set -euo pipefail
B=${1:-/home/logan/atl-bench}; R=/home/atl-root
[ -e $R/usr/bin/android-translation-layer ] || { echo "ATL isn't built yet"; exit 1; }
if [ -z "$(docker images -q atl-dev)" ]; then
  tar -C $R --one-file-system --exclude=./var/cache/pacman/pkg --exclude='./home/b/*' --exclude='./proc/*' --exclude='./sys/*' --exclude='./dev/*' -c . | docker import -c 'USER b' -c 'WORKDIR /home/b' -c 'ENV HOME=/home/b' - atl-dev
fi
cd "$B/w/atl"
docker build -q -t atl-test -f Dockerfile.test vmouse
# our patched ATL, compiled here; the Java half with the placeholders comes ready-made from the laptop (it has no machine code)
mkdir -p "$B/atl-src/build"; chown -R 1000:1000 "$B/atl-src"
docker run --rm --init --cpuset-cpus 4-7 --memory 4g -v "$B/atl-src/android_translation_layer:/src" -v "$B/atl-src/build:/build" atl-dev bash -c '
  set -e; export JAVA_HOME=/usr/lib/jvm/java-17-openjdk PATH=/usr/lib/jvm/java-17-openjdk/bin:$PATH; cd /src
  [ -f /build/build.ninja ] || { meson subprojects download; arch-meson . /build -Ddownload_tool_deps=true; }
  ninja -j4 -C /build; rm -rf /build/inst; DESTDIR=/build/inst meson install --no-rebuild -C /build >/dev/null'
cp "$B/filled-api-impl.jar" "$B/atl-src/build/inst/usr/lib/java/dex/android_translation_layer/api-impl.jar"
# the C library bridge, compiled here, and the changed Java libraries from the laptop (extra/usr: no machine code but wolfSSL's, built here before)
if [ -d "$B/atl-src/bionic_translation" ]; then
  docker run --rm --init --cpuset-cpus 4-7 -v "$B/atl-src/bionic_translation:/s:ro" -v "$B/atl-src/build/inst:/i" atl-dev bash -c '
    set -e; meson setup /tmp/b /s --prefix=/usr --buildtype=release >/dev/null; ninja -C /tmp/b >/dev/null; DESTDIR=/tmp/i meson install -C /tmp/b >/dev/null; cp -a /tmp/i/usr/lib/libc_bio.so* /i/usr/lib/'
fi
[ ! -d "$B/extra/usr" ] || cp -R "$B/extra/usr" "$B/atl-src/build/inst/"
printf 'FROM atl-test\nCOPY usr /usr\n' | docker build -q -t atl-test-patched -f - "$B/atl-src/build/inst"
docker images | grep atl; df -h /home | tail -1
