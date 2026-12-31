# Android apps on our Pixel 7a: where we are, for an outside review (2026-12-30)

> A snapshot written for an outside review. The review is done: its outcome is the [direction of 2026-12-30](DIRECTION-2026-12-30.md). Current: [the Android track](../ANDROID-APPS.md).

**The question:** which should run Android apps on [Omamobile](https://github.com/omamobile/omamobile) (mobile Linux, Hyprland):
[AHL](https://github.com/Jimbambuli/ahl) (Android 16's real framework, no VM, no root), our ATL work
([android_translation_layer](https://gitlab.com/android_translation_layer/android_translation_layer) plus 115 patches), or both?

## Claude's recommendation
**AHL as the only runtime for daily use. Keep ATL frozen in the repository, not maintained.** Not yet proven enough to show Omamobile.

## Measured
| | AHL 1.0 Beta 1 | ATL (our build) |
|---|---|---|
| First screen, 7a | 10 of 10 apps, unpatched | 11 of 25 chosen apps did their job after 115 patches (2026-12-24, same phone, different list) |
| Matches real Android 35 (laptop) | 4 of 4 behaviour probes, 20 of 20 data checks, 13 config probes apart from its window bar | the probes were written for ATL: matches but two density cases |
| Start, two apps on the 7a | 11.9 s cold, 1.3 to 2.8 s once running | 1.9 and 1.7 s |
| Memory, two apps | 983 MB (about 690 MB is held with no app open) | 546 MB; 339 MB when started beside a running AHL |
| Stability, 7a | 812 app switches in an hour: no failed start, no crash, memory flat | several one-hour runs passed earlier |
| Upkeep for us | no patches | 115 patches, one of which is offered upstream |

The memory figures are one run each, from the phone's "available" figure: read them as rough. Once AHL is running, ATL saves little or nothing.

**Real tasks, on the laptop** (run by a helper agent, its screenshots not yet checked by Claude; `atl/apps/qualify` on branch `atl/probe`):
AHL passed 6 of 7 (Aegis, KeePassDX and Markor keep their data over a reopen; Element, Mastodon and Organic Maps reach their first real step).
ATL passed less: Element "SSL Error", KeePassDX fails at saving, Markor saves an empty note, Organic Maps stays on its splash.
Fennec failed on both: only an ARM build was at hand.

## What we fixed or built today
- Kernel option `CONFIG_UDMABUF` (Beta 1 needs it; AHL's newest code no longer asks).
- AHL goes quiet behind the lock screen: Omarchy never set logind's `LockedHint`; a small service does. 1.6 cores busy to 0.25.
- AHL stops after 10 minutes with no app window and no sound, and gives all its memory back.
- `android-app`: one command to install, list, open and remove apps on either runtime (tried on the 7a with AHL; ATL only in a container).

## Weak spots
- **Hidden apps keep running** when unlocked: an animating one costs about 1.6 cores. AHL does this by design ([issue #1](https://github.com/Jimbambuli/ahl/issues/1)).
- **Stopping AHL when idle means no notifications** from apps until it is started again.
- **One developer, a project some weeks old.** Developed with AI help. No reply to our issues yet ([#2](https://github.com/Jimbambuli/ahl/issues/2)).
- We cannot build AHL's Android side (250 GB disk, 32 GB memory). The Linux side we can.

## Not tested
Typing, Back, sound, camera, notifications, file picking, real sleep and battery draw, signing in to anything, Play services,
a clean install on upstream's image, safety of the sandbox. The readiness checklist is at 1 of 9: [AHL-READY](../AHL-READY.md).

## What would change the recommendation
- AHL fails in hand use (input, sound, sleep) in ways the author will not fix: go back to ATL for the apps it runs.
- Sleep draw with AHL running is clearly worse than without: stop-on-lock, or ATL for background apps.
- The project stalls for a month: decide whether to carry a fork we cannot build here.

## Decisions for Logan
1. AHL only, both, or wait for hand-testing first?
2. Is "stop when idle, no notifications meanwhile" acceptable, or should AHL stay running (about 690 MB)?
3. How much to put into helping AHL's author, against other phone work (Wi-Fi for everyone, deep sleep)?
