#!/bin/bash
# Builds out/probe.apk with the plain SDK tools (no Gradle). Same APK for desktop and phone.
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
jar=$(ls -d "$sdk"/platforms/android-*/android.jar | sort -V | tail -1)
javac=${JAVAC:-/usr/lib/jvm/java-21-openjdk/bin/javac}
rm -rf out && mkdir -p out/classes out/dex out/assets out/res/raw
# sounds made here: 1 s of 300 Hz; 5 s that climb by 200 Hz a second; 0.3 s of 2000 Hz
tone() { ffmpeg -v error -f lavfi -i "aevalsrc='0.4*sin(2*PI*($1)*t)':s=44100:d=$2" -ac 1 "${@:3}"; }
tone 300 1 out/assets/short.ogg; tone '400+200*floor(t)' 5 -b:a 128k out/assets/steps.mp3; tone 2000 0.3 out/res/raw/blip.wav
"$javac" --release 8 -nowarn -cp "$jar" -d out/classes src/probe/media/*.java
"$bt/d8" --min-api 24 --lib "$jar" --output out/dex $(find out/classes -name '*.class')
"$bt/aapt2" compile --dir out/res -o out/res.zip
"$bt/aapt2" link --manifest AndroidManifest.xml -I "$jar" -A out/assets -0 ogg -0 mp3 -0 wav -o out/unaligned.apk out/res.zip
(cd out/dex && zip -q ../unaligned.apk classes.dex)
"$bt/zipalign" -f 4 out/unaligned.apk out/media.apk
# A throwaway key: this APK is only a test fixture
[[ -f debug.keystore ]] || keytool -genkeypair -keystore debug.keystore -storepass android -keypass android -alias d -keyalg RSA -validity 3650 -dname CN=probe >/dev/null 2>&1
"$bt/apksigner" sign --ks debug.keystore --ks-pass pass:android out/media.apk
"$bt/apksigner" verify out/media.apk
sha256sum out/media.apk
