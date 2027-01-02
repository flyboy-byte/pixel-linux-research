# Track: Android apps

As of 2026-12-30. **[AHL](https://github.com/Jimbambuli/ahl) is the target** (Logan): Android's own framework on Linux, no VM, Waydroid or root. The question now is how far it can go: speed, memory, battery, upkeep, being able to build it, and fitting into the phone.

**ATL is frozen:** no fixes, patches or upkeep until Logan reopens it. Everything is kept. Answering people upstream is fine. A mix of the two stays possible, so keep `android-app` able to drive both; don't build the mix.

## Where it stands
| | |
|---|---|
| **On the 7a** | AHL 1.0 Beta 1, ten apps in the launcher, kernel `45-ahl`. The launcher starts **our patched copy** (hidden apps stop) |
| **Our additions** | `phone-lockhint` (quiet when locked), `ahl-idle` (stops AHL after 10 idle minutes), `android-app` (install, list, open, remove), the hidden-app stop |
| **Works** | First screens of 10 of 10 apps in 1.1 to 1.6 s; 812 app switches in an hour without a failure; rotation; music on while hidden |
| **Not tried** | Typing, Back, sound by hand, notifications, calls and downloads while hidden, file picking, sleep and battery draw |

**The patched copy** is `~/ahl-patched` on the phone; `~/.local/share/ahl.AppImage` links into it. Back to the released one: point that link at `~/Applications/ahl-aarch64.AppImage` again, then `ahl stop`. An AHL update may move the link back by itself.

## Measured 2026-12-30
- **Hidden apps:** an animating app cost 1.86 cores shown and 1.6 hidden. With our change, **0.30 hidden**, and it comes back drawing. Sent to AHL's author on [#1](https://github.com/Jimbambuli/ahl/issues/1).
- **A covered window** (two apps on one workspace) stops too, 1.9 to 0.55 cores, with the patched Hyprland (0.57.0-3.9 on the phone, omamobile#1770, 2026-12-30).
- **Locked:** 0.25 cores with two apps (1.6 before `phone-lockhint`).
- **Idle memory:** about 560 MB private across 138 processes with no app open; the biggest is one `app_process64` at 310 MB. Two Bluetooth processes, telephony, calendar provider and settings (about 125 MB) look removable; none tried.
- **Cold start** 11 s, warm 1.3 s. Stopped, it holds nothing, but sends no notifications.

## AHL 2026.12.31-0003 (tested 2026-12-31)
Installed as `~/Applications/ahl-aarch64.AppImage`; Beta 1 is `ahl-beta1.AppImage.keep`, app data backup `~/ahl-data-beta1.tar`. Pauses hidden apps by itself, so the patched Beta 1 copy (`~/ahl-patched`) is no longer used.
- Needs the fixed `libvulkan_panfrost.so` (Mesa 26.2.x crashes, 26.3.0 doesn't; omamobile#1780, AHL#3).
- Cores busy, KeePassDX: shown 2.02, hidden 0.30, covered 0.28; locked 0.17 with `phone-lockhint`, 1.6 without.
- Works: keyboard, file picker, notifications, 300 switches. Cold start 9.7 s, warm 0.6 s. No window: 0.24 cores; memory 1026 MB PSS, 807 MB private, 153 processes (an app opened and closed 90 s before). Not comparable with the 560 MB above, whose method was not kept, so no growth is shown; measure both the same way with `scripts/ahl-mem.py`.
- Open: typed text lost on return (activity relaunches); sound not tested.

Sound (2026-12-31): a Fossify Clock preview tone reached the phone's speaker through its own PipeWire stream (recorded from the sink, peak 0.12 at 40% volume); the streams cork afterwards and the sink suspends. The microphone and calls inside Android apps are not tested.

## AHL 2027.01.02 (tested 2027-01-02)
Installed; 0003 is `~/Applications/ahl-0003.AppImage.keep`, app data backup `~/ahl-data-0003.tar`.
- Starts and draws on the **unpatched** Mesa 26.2.4 driver, 100 workspace switches, no segfault (AHL#3). Our patched driver is back in place.
- Keeps typed text across the keyboard and a workspace switch (AHL#4). Seen once: the file picker first laid out as if a hidden keyboard were up.
- No window, screen on: about 19 wakeups/s for composer, `ahl_desktop`, SurfaceFlinger and `ahl`, from about 200 (AHL#7). Hardware vsync is off.
- Memory after KeePassDX and the file picker: 160 processes, 1252 MB PSS, 995 MB private; stopping gave back 932 MB (`scripts/ahl-mem.py`). 0003 showed 807 MB private after a different sequence, so measure both the same way before calling it growth.

## Next
1. Get omamobile#1770 merged: covered windows are told they are suspended, for every app.
2. Use it by hand: touch, Back, sound, sleep and wake.
3. Cut idle memory.
4. Lock screen: hidden windows behind it are not told (AHL#1, closed; belongs in Hyprland).

## Building AHL
A full build wants 250 GB and 32 GB of memory, which we don't have. What works on our laptop (found 2026-12-30):
- The released Beta 1's Java broker can be edited without Android's sources (baksmali/smali) and swapped into an unpacked copy.
- Beta 2's Linux side (Rust), bubblewrap and virglrenderer build natively; much of it cross-compiles to arm64 without a sysroot.
- Not without the full build: the composer (C++).

Details and the patcher are local, unpushed: `upstream/ahl-build/ours/build/`; the stop patch is in `upstream/ahl-integ/ours/phone-idle/`.

## More
- Ready to show Omamobile? [AHL-READY](AHL-READY.md).
- ATL, frozen: branch `atl/probe` (`git show atl/probe:docs/ATL-DIRECTION.md`).
