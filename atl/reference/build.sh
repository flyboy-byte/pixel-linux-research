#!/bin/bash
# Builds reference probe APKs with plain Android SDK tools (no Gradle).
# Usage: ./build.sh [probe...]   (default: all probes)
set -euo pipefail
cd "$(dirname "$0")"

sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
if [[ -d "$sdk/build-tools/35.0.0" ]]; then
  bt="$sdk/build-tools/35.0.0"
else
  bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
fi
if [[ -f "$sdk/platforms/android-35/android.jar" ]]; then
  jar="$sdk/platforms/android-35/android.jar"
else
  jar=$(ls -d "$sdk"/platforms/android-*/android.jar | sort -V | tail -1)
fi
javac=${JAVAC:-/usr/lib/jvm/java-21-openjdk/bin/javac}

all_probes=(lifecycle results savedstate config bgfg)
if [[ $# -gt 0 ]]; then
  probes=("$@")
else
  probes=("${all_probes[@]}")
fi

# Generate a tiny 16x16 solid PNG icon at build time so no binary is committed.
make_icon() {
  python3 - "$1" <<'PY'
import struct, sys, zlib
path = sys.argv[1]
w, h = 16, 16
raw = b''.join(b'\x00' + b'\x3b\x82\xf6\xff' * w for _ in range(h))
def chunk(tag, data):
    return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)
png = b'\x89PNG\r\n\x1a\n'
png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
png += chunk(b'IDAT', zlib.compress(raw))
png += chunk(b'IEND', b'')
with open(path, 'wb') as f:
    f.write(png)
PY
}

# Throwaway signing key shared by reference test APKs only (gitignored).
if [[ ! -f debug.keystore ]]; then
  keytool -genkeypair -keystore debug.keystore -storepass android -keypass android \
    -alias d -keyalg RSA -validity 3650 -dname CN=refprobe >/dev/null 2>&1
fi

for p in "${probes[@]}"; do
  [[ -d "$p" ]] || { echo "unknown probe: $p" >&2; exit 1; }
  echo "==> building $p"
  out="$p/out"
  rm -rf "$out"
  mkdir -p "$out/classes" "$out/dex" "$out/gen" "$out/res/drawable"
  if [[ -d "$p/res" ]]; then
    cp -r "$p/res/"* "$out/res/"
  fi
  make_icon "$out/res/drawable/icon.png"

  "$bt/aapt2" compile --dir "$out/res" -o "$out/res.zip"
  "$bt/aapt2" link --java "$out/gen" --manifest "$p/AndroidManifest.xml" \
    -I "$jar" -o "$out/unaligned.apk" "$out/res.zip"

  mapfile -t java_files < <(find "$p/src" "$out/gen" -name '*.java' | sort)
  "$javac" --release 8 -nowarn -cp "$jar" -d "$out/classes" "${java_files[@]}"

  mapfile -t class_files < <(find "$out/classes" -name '*.class' | sort)
  "$bt/d8" --min-api 24 --lib "$jar" --output "$out/dex" "${class_files[@]}"

  (cd "$out/dex" && zip -q ../unaligned.apk classes.dex)
  "$bt/zipalign" -f 4 "$out/unaligned.apk" "$out/$p.apk"
  "$bt/apksigner" sign --ks debug.keystore --ks-pass pass:android "$out/$p.apk"
  "$bt/apksigner" verify "$out/$p.apk"
  sha256sum "$out/$p.apk"
done
