#!/bin/bash
# Builds the minimal AudioTrack.addOnRoutingChangedListener reproducer APK.
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
jar=$(ls -d "$sdk"/platforms/android-*/android.jar | sort -V | tail -1)
javac=${JAVAC:-/usr/lib/jvm/java-21-openjdk/bin/javac}

rm -rf out && mkdir -p out/res/drawable out/classes out/dex
python3 - <<'PY'
import struct, zlib
def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
w, h = 16, 16
raw = b''.join(b'\x00' + b'\xc0\x40\x30' * w for _ in range(h))
ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
open('out/res/drawable/icon.png', 'wb').write(png)
PY

if [[ ! -f out/debug.keystore ]]; then
  keytool -genkeypair -keystore out/debug.keystore -storepass android -keypass android \
    -alias repro -keyalg RSA -keysize 2048 -validity 3650 -dname CN=audiorouting-repro >/dev/null 2>&1
fi

"$javac" --release 8 -nowarn -cp "$jar" -d out/classes src/repro/audiorouting/MainActivity.java
"$bt/d8" --min-api 24 --lib "$jar" --output out/dex $(find out/classes -name '*.class')
"$bt/aapt2" compile --dir out/res -o out/res.zip
"$bt/aapt2" link --manifest AndroidManifest.xml -I "$jar" -o out/unaligned.apk out/res.zip
(cd out/dex && zip -q ../unaligned.apk classes.dex)
"$bt/zipalign" -f 4 out/unaligned.apk out/repro-audio-routing.apk
"$bt/apksigner" sign --ks out/debug.keystore --ks-key-alias repro --ks-pass pass:android out/repro-audio-routing.apk
"$bt/apksigner" verify out/repro-audio-routing.apk
ls -lh out/repro-audio-routing.apk
