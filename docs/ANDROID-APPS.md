# Track: Android apps

As of 2026-12-30. **[AHL](https://github.com/Jimbambuli/ahl) is the target** (Logan): Android's own framework on Linux, no VM, Waydroid or root. The question now is how far it can go: speed, memory, battery, upkeep, being able to build it, and fitting into the phone.

**ATL is frozen:** no fixes, patches or upkeep until Logan reopens it. Everything is kept. Answering people upstream is fine. A mix of the two stays possible, so keep `android-app` able to drive both; don't build the mix.

## Where it stands
| | |
|---|---|
| **On the 7a** | AHL 1.0 Beta 1 in `~/Applications`, ten apps in the launcher, kernel `45-ahl` |
| **Our additions** | `phone-lockhint` (AHL goes quiet when locked), `ahl-idle` (stops AHL after 10 idle minutes), `android-app` (install, list, open, remove) |
| **Works** | First screens of 10 of 10 apps in 1.1 to 1.6 s; 812 app switches in an hour without a failure; rotation |
| **Not tried** | Typing, Back, sound, notifications, file picking, sleep and battery draw |

## Measured 2026-12-30
- **Hidden apps keep drawing.** AHL marks a window on a hidden workspace as away but leaves the app running: 1.6 cores for an animating app. Stopping that task by hand (`ahl shell cmd ahl.desktop_tasks to-back ID`, in our patched copy) gave **0.38**, and it came back drawing. The automatic version doesn't trigger yet; whether music and downloads survive is untested.
- **Locked:** 0.25 cores with two apps (1.6 before `phone-lockhint`).
- **Idle memory:** about 560 MB private across 138 processes with no app open; the biggest is one `app_process64` at 310 MB. Two Bluetooth processes, telephony, calendar provider and settings (about 125 MB) look removable; none tried.
- **Cold start** 11 s, warm 1.3 s. Stopped, it holds nothing, but sends no notifications.

## Next
1. Make the automatic stop work and measure it; check that music and calls go on. Handoff: `private/tmp/ahl-check/HANDOFF.md`.
2. Use it by hand: touch, keyboard, Back, sound, sleep and wake.
3. Cut idle memory.
4. Offer what holds up to AHL ([#1](https://github.com/Jimbambuli/ahl/issues/1); posting more needs Logan's word).

## Building AHL
A full build wants 250 GB and 32 GB of memory, which we don't have. What works on our laptop (found 2026-12-30):
- The released Beta 1's Java broker can be edited without Android's sources (baksmali/smali) and swapped into an unpacked copy.
- Beta 2's Linux side (Rust), bubblewrap and virglrenderer build natively; much of it cross-compiles to arm64 without a sysroot.
- Not without the full build: the composer (C++).

Details and the patcher are local, unpushed: `upstream/ahl-build/ours/build/`; the stop patch is in `upstream/ahl-integ/ours/phone-idle/`.

## More
- Ready to show Omamobile? [AHL-READY](AHL-READY.md).
- ATL, frozen: branch `atl/probe` (`git show atl/probe:docs/ATL-DIRECTION.md`).
