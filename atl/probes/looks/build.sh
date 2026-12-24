#!/bin/bash
# Builds out/probe.apk with the plain SDK tools (no Gradle). Same APK for desktop and phone.
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
jar=$(ls -d "$sdk"/platforms/android-*/android.jar | sort -V | tail -1)
javac=${JAVAC:-/usr/lib/jvm/java-21-openjdk/bin/javac}
rm -rf out && mkdir -p out/classes out/dex
# fonts that no one can confuse; only copied, not kept in git. The family: serif as regular, monospace as its bold
f=/usr/share/fonts/Adwaita; cp $f/AdwaitaMono-Regular.ttf res/font/plain.ttf; cp $f/AdwaitaMono-Bold.ttf res/font/heavy.ttf
cp "${SERIF:-$(fc-match -f "%{file}" "serif:fontformat=TrueType")}" res/font/regular.ttf
"$javac" --release 8 -nowarn -cp "$jar" -d out/classes src/probe/looks/*.java
"$bt/d8" --min-api 24 --lib "$jar" --output out/dex $(find out/classes -name '*.class')
"$bt/aapt2" compile --dir res -o out/res.zip
"$bt/aapt2" link --manifest AndroidManifest.xml -I "$jar" -o out/unaligned.apk out/res.zip
(cd out/dex && zip -q ../unaligned.apk classes.dex)
"$bt/zipalign" -f 4 out/unaligned.apk out/looks.apk
# A throwaway key: this APK is only a test fixture
[[ -f debug.keystore ]] || keytool -genkeypair -keystore debug.keystore -storepass android -keypass android -alias d -keyalg RSA -validity 3650 -dname CN=probe >/dev/null 2>&1
"$bt/apksigner" sign --ks debug.keystore --ks-pass pass:android out/looks.apk
"$bt/apksigner" verify out/looks.apk
sha256sum out/looks.apk
