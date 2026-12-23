# Track 5: Android apps without an Android system (ATL)

Status: 2026-12-23. Branch `atl/probe`. No kernel work and no flashing needed.

## Goal (Logan, 2026-12-23)
**Android apps on Omamobile through ATL**: each app a native window started from the launcher, with no Android system underneath, then mapped to the phone's own services (notifications, audio, Bluetooth, location). The work goes to Omamobile. ATL is used as released, plus a small patch only where the phone needs one; there is no fork of our own. Sending patches to ATL is optional and needs Logan's word.

## Where it stands
| Claim | Evidence |
|---|---|
| Omamobile's Android app support is Waydroid; nothing in its tree mentions ATL | upstream `docs/ANDROID_APPS.md`, searched 2026-12-23 |
| ATL has AUR packages listing x86_64 and aarch64 (`android_translation_layer-git`, `art_standalone-git`, `bionic_translation-git`) | PKGBUILDs read 2026-12-23; not built here |
| **The probe saves and recovers its state on the laptop** (x86_64): "lynx 42" and count 2 came back in a new process | PASSED 2026-12-23, driven by the probe's self-test (`-e auto=`), in the container. APK `a990577b`, ATL r1396.2db81583, ART r233.381138f5, bionic r131.764bd6c |
| Real keyboard and mouse input on the laptop; background and resume; anything on the 7a | UNTESTED |
| An APK without an icon aborts at start: GDK "Unable to create shared memory pool". 4 of 4 runs; never with an icon | observed 2026-12-23, ATL r1396.2db81583; not reported, not searched for duplicates |
| An APK whose full path is under 17 characters aborts: `std::out_of_range`, `basic_string::compare` position -3 for a 14-character path. The same file works from a longer path | observed 2026-12-23, same versions; the code line not located; not reported |

| 8 of ATL's 14 sample apps draw correctly on the laptop, one of them OpenGL ES 3 from native code | off-screen run 2026-12-23, `atl/test-apks.sh`, screenshots looked at; table below |
| The probe's button labels are not visible (blank white bars) | seen in the same run; cause not known |

### Sample apps, 2026-12-23 (x86_64, ATL r1396.2db81583, 18 s, no touch input)
| Result | Apps |
|---|---|
| Draws | AdaptiveIconDemo, accelerometerdemo, multitouch.test, compose_demo_app, demo_app, gles3jni, glmark2 (menu only), Gravity Defied |
| Blank | endless_tunnel (native activity; linker error), flower_finder (known upstream, ATL #131) |
| Quits or crashes | gl2hittestOXR and gl2tri3dOXR (VR, no headset runtime; ATL #129), sample_sdl2_app, sample_unity_app (causes not looked into) |

## Why, next to Waydroid on these phones
From Omamobile's `docs/ANDROID_APPS.md` section 6 and issue #767 (read 2026-12-23). The ATL column is what to prove; only "today" is known.
| Waydroid on Omamobile today | With ATL | Tested? |
|---|---|---|
| Android's display service crashed 6 times in about an hour, closing every Android window | one process per app, so one crash closes one app | no |
| Apps open small, in the middle | an ordinary window | no |
| Omamobile's on-screen keyboard doesn't open | GTK text fields | no |
| The back gesture doesn't reach the app | ATL draws its own back button | no |
| Runs a whole Android; costs battery even frozen | nothing runs when no app is open | no |
| **Runs most ordinary apps** | **far fewer; each missing API can stop an app** | 8 of 14 samples |

Both stay useful: ATL for the apps that work in it, Waydroid for the rest. Neither passes Play Integrity checks.

## Plan
| # | Step | Done when |
|---|---|---|
| 1 | ~~ATL on the laptop; probe saves and reopens~~ | DONE 2026-12-23, in a container (`atl/Dockerfile`). Not on the host: ATL needs `wolfssl-jni` (libwolfssl.so.47); KiCad (nng) and QEMU (vde2) need the host's .so.46 |
| 2 | ~~Repeatable off-screen app test~~ | DONE 2026-12-23: `atl/test-apks.sh OUTDIR app.apk...` |
| 3 | ARM build: the same packages for Arch Linux ARM | the probe APK `a990577b` passes on the 7a |
| 4 | The table above, row by row on the 7a: window size, on-screen keyboard, touch, back, sleep and wake, memory and battery next to Waydroid | every "no" has a result |
| 5 | Real apps, FOSS first (F-Droid), then Disc Tracker with test data | a list of what works, with versions |
| 6 | `omamobile-atl` package: install an APK, launcher entry, sandbox (own files only, network by choice), keep Waydroid's as is | installs and removes cleanly on the 7a |
| 7 | Propose it on Omamobile with steps 3 to 6 as evidence (Logan's word first; nobody has raised ATL there, searched 2026-12-23) | maintainer's answer |
| 8 | System services, one experiment each: notifications, audio, share/open links, location, Bluetooth | |

Open questions: does wolfssl-jni clash with anything on the phone, as it does on the laptop; the installed size on the phone; 4 KiB or 16 KiB pages.

## If a patch goes to ATL
Their maintainers accept AI help (julianwi, ATL #32, 2026-10-08) but want small fixes tested with a real app, no bulk AI patches (!337), and **commit messages written by a person** (!375, 2026-12-18). About 45 merge requests were open on 2026-12-23. So Logan writes the message. Two crashes are located and unreported:
- No usable app icon: `src/main-executable/main.c:708` puts a NULL texture in the icon list.
- APK path under 17 characters: `art_standalone/art/runtime/oat_file_assistant.cc:209` subtracts the length of "framework-res.apk" without checking the size.

## Each result records
Date, host, architecture, page size, kernel, ATL/ART/bionic versions, APK hash, action, expected, observed, exit status, first real error. Passed, failed, blocked and untested are written as such.
