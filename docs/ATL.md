# Track 5: Android apps without an Android system (ATL)

Status: 2026-12-23. Branch `atl/probe`. No kernel work and no flashing needed.

## Goal
Open one APK beside Linux apps on the laptop (x86_64) and on the 7a (arm64), with no Android userspace image, and later map it to system services (notifications, audio, Bluetooth, location). Keep it usable outside Omamobile.

## Where it stands
| Claim | Evidence |
|---|---|
| Omamobile's Android app support is Waydroid; nothing in its tree mentions ATL | upstream `docs/ANDROID_APPS.md`, searched 2026-12-23 |
| ATL has AUR packages listing x86_64 and aarch64 (`android_translation_layer-git`, `art_standalone-git`, `bionic_translation-git`) | PKGBUILDs read 2026-12-23; not built here |
| **The probe saves and recovers its state on the laptop** (x86_64): "lynx 42" and count 2 came back in a new process | PASSED 2026-12-23, driven by the probe's self-test (`-e auto=`), in the container. APK `a990577b`, ATL r1396.2db81583, ART r233.381138f5, bionic r131.764bd6c |
| Real keyboard and mouse input on the laptop; background and resume; anything on the 7a | UNTESTED |
| An APK without an icon aborts at start: GDK "Unable to create shared memory pool". 4 of 4 runs; never with an icon | observed 2026-12-23, ATL r1396.2db81583; not reported, not searched for duplicates |
| An APK whose full path is under 17 characters aborts: `std::out_of_range`, `basic_string::compare` position -3 for a 14-character path. The same file works from a longer path | observed 2026-12-23, same versions; the code line not located; not reported |

ATL reimplements Android APIs, so it runs fewer apps than Waydroid. Waydroid stays the fallback and doesn't count as an ATL pass.

## Steps
1. ~~ATL on the laptop~~ DONE 2026-12-23, in a container (`atl/Dockerfile`, image `atl-dev`). Not on the host: ATL needs `wolfssl-jni` (libwolfssl.so.47), and KiCad (through nng) and QEMU (through vde2) need the host's libwolfssl.so.46.
2. ~~Save and reopen, self-test~~ PASSED. Still to do by hand: `atl/run-container.sh`, type, add twice, Save, close, open again.
3. JNI fixture: one APK with x86_64 and arm64-v8a libraries returning a fixed value.
4. Upstream GLES sample: first frame, resize, repeated redraw, renderer name.
5. Same APK hashes on the 7a, with ATL built for arm64. Then a minimal React Native release app, then Disc Tracker with test data.

System services come after step 5, one experiment each. Before running third-party APKs: isolate the process (ATL itself gives no security boundary).

## Each result records
Date, host, architecture, page size, kernel, ATL/ART/bionic versions, APK hash, action, expected, observed, exit status, first real error. Passed, failed, blocked and untested are written as such.
