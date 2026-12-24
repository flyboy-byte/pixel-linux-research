#!/bin/bash
# Builds only the wolfSSL part of ART (../../atl-src/art_standalone/external/wolfssljni, with our patch) into ../../atl-src/wolf-out.
# rebuild-patched.sh then adds it to the image. Needs the image atl-dev and Android build tools (d8, runs on the laptop).
# The machine code is for the machine this runs on; for the phone, build there (the jar is the same).
set -euo pipefail
src=$(cd "$(dirname "$0")/../../atl-src" && pwd); w=$src/art_standalone/external/wolfssljni; out=$src/wolf-out; mkdir -p "$out"
docker run --rm -v "$w:/src:ro" -v "$src/art_standalone/libnativehelper/include/nativehelper:/jni:ro" -v "$out:/out" atl-dev bash -c '
  set -e; cd /src; rm -rf /out/*; mkdir -p /out/c /out/usr/lib/java/dex/art/natives; J=/usr/lib/jvm/java-17-openjdk/bin
  flags=$(grep "^LOCAL_CFLAGS:= -D__ANDROID__" Android.mk | cut -d= -f2-)
  gcc -shared -fPIC -g $flags -I/jni -Inative native/com_wolfssl_wolfcrypt_{ECC,EccKey,RSA}.c native/com_wolfssl_WolfSSL*.c -lwolfssl -o /out/usr/lib/java/dex/art/natives/libwolfssljni.so
  $J/javac -nowarn --release 8 -d /out/c $(find src/java -name "*.java" ! -name WolfSSLJDK8Helper.java) 2>&1 | grep -E "error" || true'
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
if [ -d "$sdk/build-tools" ]; then
  "$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)/d8" --min-api 26 --lib "$(ls -d "$sdk"/platforms/android-3[0-9] | sort -V | tail -1)/android.jar" \
    --output "$out/usr/lib/java/dex/art/wolfssljni-hostdex.jar" $(find "$out/c" -name '*.class') 2>/dev/null
fi
ls -l "$out"/usr/lib/java/dex/art "$out"/usr/lib/java/dex/art/natives
