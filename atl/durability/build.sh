#!/bin/bash
# Builds disposable durability test APKs (v1, v2 same key, v2 different key).
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
jar=$(ls -d "$sdk"/platforms/android-*/android.jar | sort -V | tail -1)
javac=${JAVAC:-/usr/lib/jvm/java-21-openjdk/bin/javac}
if [[ ! -x "$javac" ]]; then
  echo "javac not found at $javac" >&2
  exit 1
fi

rm -rf out && mkdir -p out/res/drawable

# Tiny valid 16x16 solid PNG icon (ATL aborts on APKs without an icon)
python3 - <<'PY'
import struct, zlib
def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
w, h = 16, 16
raw = b''.join(b'\x00' + b'\x30\x70\xc0' * w for _ in range(h))
ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
open('out/res/drawable/icon.png', 'wb').write(png)
PY

if [[ ! -f out/key1.keystore ]]; then
  keytool -genkeypair -keystore out/key1.keystore -storepass android -keypass android \
    -alias k1 -keyalg RSA -keysize 2048 -validity 3650 -dname CN=durability1 >/dev/null 2>&1
fi
if [[ ! -f out/key2.keystore ]]; then
  keytool -genkeypair -keystore out/key2.keystore -storepass android -keypass android \
    -alias k2 -keyalg RSA -keysize 2048 -validity 3650 -dname CN=durability2 >/dev/null 2>&1
fi

build_one() {
  local ver=$1 name=$2 ks=$3 alias=$4
  local work="out/build-$name"
  rm -rf "$work" && mkdir -p "$work/src/durability/atl" "$work/classes" "$work/dex"
  cp src/durability/atl/MainActivity.java "$work/src/durability/atl/MainActivity.java"
  sed -e "s/@APP_VERSION@/$ver/g" src/durability/atl/AppVersion.java.in > "$work/src/durability/atl/AppVersion.java"
  "$javac" --release 8 -nowarn -cp "$jar" -d "$work/classes" "$work"/src/durability/atl/*.java
  "$bt/d8" --min-api 24 --lib "$jar" --output "$work/dex" $(find "$work/classes" -name '*.class')
  "$bt/aapt2" compile --dir out/res -o "$work/res.zip"
  "$bt/aapt2" link --manifest "AndroidManifest.v${ver}.xml" -I "$jar" -o "$work/unaligned.apk" "$work/res.zip"
  (cd "$work/dex" && zip -q ../unaligned.apk classes.dex)
  "$bt/zipalign" -f 4 "$work/unaligned.apk" "out/${name}.apk"
  "$bt/apksigner" sign --ks "$ks" --ks-key-alias "$alias" --ks-pass pass:android "out/${name}.apk"
  "$bt/apksigner" verify "out/${name}.apk"
}

build_one 1 v1 out/key1.keystore k1
build_one 2 v2 out/key1.keystore k1
build_one 2 v2-otherkey out/key2.keystore k2

sha256sum out/v1.apk out/v2.apk out/v2-otherkey.apk
