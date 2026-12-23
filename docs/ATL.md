# Track 5: Android apps without an Android system (ATL)

Status: 2026-12-23. Branch `atl/probe`. No kernel work and no flashing needed.

## Goal
Open one APK beside Linux apps on the laptop (x86_64) and on the 7a (arm64), with no Android userspace image, and later map it to system services (notifications, audio, Bluetooth, location). Keep it usable outside Omamobile.

## Where it stands
| Claim | Evidence |
|---|---|
| Omamobile's Android app support is Waydroid; nothing in its tree mentions ATL | upstream `docs/ANDROID_APPS.md`, searched 2026-12-23 |
| ATL has AUR packages listing x86_64 and aarch64 (`android_translation_layer-git`, `art_standalone-git`, `bionic_translation-git`) | PKGBUILDs read 2026-12-23; not built here |
| The probe APK builds and is signed (`atl/probe/build.sh`) | built 2026-12-23; not run anywhere |

ATL reimplements Android APIs, so it runs fewer apps than Waydroid. Waydroid stays the fallback and doesn't count as an ATL pass.

## Steps
1. Install ATL on the laptop (needs Logan's password): `yay -S --needed art_standalone-git bionic_translation-git android_translation_layer-git`
2. `atl/probe/build.sh && atl/probe/run.sh`: type text, add twice, Save, close; the second run must show the same text and count.
3. JNI fixture: one APK with x86_64 and arm64-v8a libraries returning a fixed value.
4. Upstream GLES sample: first frame, resize, repeated redraw, renderer name.
5. Same APK hashes on the 7a, with ATL built for arm64. Then a minimal React Native release app, then Disc Tracker with test data.

System services come after step 5, one experiment each. Before running third-party APKs: isolate the process (ATL itself gives no security boundary).

## Each result records
Date, host, architecture, page size, kernel, ATL/ART/bionic versions, APK hash, action, expected, observed, exit status, first real error. Passed, failed, blocked and untested are written as such.
