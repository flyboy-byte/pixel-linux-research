#!/bin/bash
# Builds out/probe.apk with the plain SDK tools (no Gradle). Same APK for desktop and phone.
set -euo pipefail
cd "$(dirname "$0")"
sdk=${ANDROID_HOME:-$HOME/Android/Sdk}
bt=$(ls -d "$sdk"/build-tools/* | sort -V | tail -1)
jar=$(ls -d "$sdk"/platforms/android-3[0-5]/android.jar | sort -V | tail -1)   # newer ones no longer have FingerprintManager
javac=${JAVAC:-/usr/lib/jvm/java-21-openjdk/bin/javac}
rm -rf out && mkdir -p out/classes out/dex
"$javac" --release 8 -nowarn -cp "$jar" -d out/classes src/probe/dialogs/*.java
"$bt/d8" --min-api 24 --lib "$jar" --output out/dex $(find out/classes -name '*.class')
"$bt/aapt2" link --manifest AndroidManifest.xml -I "$jar" -o out/unaligned.apk
(cd out/dex && zip -q ../unaligned.apk classes.dex)
"$bt/zipalign" -f 4 out/unaligned.apk out/dialogs.apk
# A throwaway key: this APK is only a test fixture
[[ -f debug.keystore ]] || keytool -genkeypair -keystore debug.keystore -storepass android -keypass android -alias d -keyalg RSA -validity 3650 -dname CN=probe >/dev/null 2>&1
"$bt/apksigner" sign --ks debug.keystore --ks-pass pass:android out/dialogs.apk
"$bt/apksigner" verify out/dialogs.apk
sha256sum out/dialogs.apk
