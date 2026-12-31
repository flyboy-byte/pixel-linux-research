# Track: Android apps

As of 2026-12-30. State: **[AHL](https://github.com/Jimbambuli/ahl) is the target** (Logan, 2026-12-30). It runs Android's own framework without Waydroid, a VM or root.

**ATL is frozen: no fixes, no new patches, no upkeep, until Logan reopens it.** Everything stays (branch `atl/probe`, patch series, builds, tests, the install on the 7a). Answering people upstream is fine. It is a pause in strategy, not a goodbye: keep `android-app` able to drive both, and don't build things that rule out a mix later. Don't build the mix now.

**Now:** find out how far AHL can go: speed, memory and battery, upkeep, being able to build it, and fitting into the phone.

| | |
|---|---|
| **On the 7a** | Kernel `45-ahl` (udmabuf), AHL Beta 1 in `~/Applications`, ten apps in the launcher; `phone-lockhint` tells AHL when the screen is locked |
| **Measured** | First screens in 1.1 to 1.6 s; rotation works; locked, 0.25 cores busy with two apps (1.6 before the fix) |
| **Worst problem** | Unlocked, an animating app keeps drawing while hidden: up to 1.9 cores |
| **ATL** | Paused, still installed on the 7a. [!411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) waits there; what is left is in [ATL-DIRECTION](https://github.com/flyboy-byte/pixel-linux-research/blob/atl/probe/docs/ATL-DIRECTION.md) |

**Stopped here 2026-12-30** for an outside review: [the page for it](ANDROID-AUDIT-2026-12-30.md).

## Next
**Memory with no app open, measured 2026-12-30:** 138 processes, about 560 MB of private memory (the rest of the ~1 GB they map is file cache the system can take back). Biggest: one `app_process64` at 310 MB. Services that look removable on a phone desktop, none tried: two Bluetooth processes, telephony, calendar provider, settings (about 125 MB together).

1. Use it by hand: touch, keyboard, Back, sound, sleep and wake.
2. Stop hidden apps drawing (Hyprland never tells AHL they are away).
3. Sleep and battery draw.
4. Answer AHL's author on [#1](https://github.com/Jimbambuli/ahl/issues/1) and [#2](https://github.com/Jimbambuli/ahl/issues/2). If it holds: offer linux-omamobile the locked flag (and the kernel option, if the next AHL still needs it).

The checklist before anything goes to Omamobile: [AHL-READY](AHL-READY.md).

## Where it lives
Branch `atl/probe` of this repository: `docs/ATL.md` (how it works), `docs/ATL-APPS.md` (which apps), `docs/ATL-READY.md` (the 8 checks).
Read them without another checkout: `git show atl/probe:docs/ATL-READY.md`.
