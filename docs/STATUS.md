# Status: start here

As of **2026-12-31**. Where it is all going: [GOALS.md](GOALS.md). Change lines in place; history is in [archive/](archive/README.md).

## Now
- **The phone:** Pixel 7a on our kernel `45-ahl` and our packages of 2026-12-29. Every check passed on 2026-12-31.
- **Main target:** Android apps with AHL: how far can it go? ([track](ANDROID-APPS.md), Logan's direction.)
- **Frozen:** ATL. No work on it unless Logan reopens it.
- **Upstream:** 26 of our requests merged in Omamobile's repositories, 10 open. Merged isn't released: the newest image is from 2026-11-24.

## Next
The order is Claude's proposal; one word from Logan changes it.

1. **Answer upstream** first, whatever is new: `scripts/phone upstream`, and the AHL threads.
2. **Deep sleep** ([Sleep](SLEEP.md), job B): the modem costs nothing asleep, so this is what's left. Start from [the 9a plan](https://github.com/omamobile/omamobile/issues/988) with a read-only look at what our power firmware does.
2b. **Lock hint (omamobile#1782):** replace the polling with a `hyprland-lock-notify-v1` client (reviewer, 2027-01-01), run it on the phone, push.
2a. **When AHL's next version is out** (the author, 2026-12-31: our #5 and #6, the typed-text fix, maybe the idle vsync): install it and test each on the phone. Until then nothing new to them. The phone runs 0003 with our fixed Mali driver put in by hand (`pacman` overwrites it; original at `/root/libvulkan_panfrost.so.orig`). [Track](ANDROID-APPS.md#next).
3. **The follow-up Derek asked for** (#1682): branch `pickup-settle` in `upstream/wt-pickup-settle`, tests pass, installed on the phone 2026-12-30 (by hand). Send after a real pick-up shows it works.
4. **Send what is ready,** at most three at once: the table below.
5. **A stranger's 7a:** a clean install to prove [what is missing](HARDWARE.md#what-a-strangers-7a-lacks-today). Needs Logan's yes (it erases the phone's Linux).
6. **Battery:** [the modem's share, then real deep sleep](SLEEP.md).

| Ready to send | Where | First |
|---|---|---|
| Twist for the light, then steps | `twist-torch.patch`, `steps.patch` in `recipes/packages` | Steps need a real walk |
| Volume key or turning over silences a call | `silence-ring.patch` | omatel #22 is merged |
| Wi-Fi link rests while the modem is on | `wifi-link-rests-lynx.patch` | [Kernel #510](https://github.com/omamobile/linux-omamobile/pull/510) merges |
| Gestures page in Settings | `settings-gestures.patch` | #1682 is merged; try the page on the phone |

## Waiting on others
| What | Waits for |
|---|---|
| [#1766](https://github.com/omamobile/omamobile/pull/1766), the sound card (sent 2026-12-30) | Derek: reviewed, good to go. CI red is a timing-bound `omamobile-sensors` test, not this change |
| [#1770](https://github.com/omamobile/omamobile/pull/1770), covered windows are suspended (sent 2026-12-30) | Derek |
| [#1780](https://github.com/omamobile/omamobile/pull/1780), PanVK crash fix in Mesa (sent 2026-12-31) | Derek |
| [#1781](https://github.com/omamobile/omamobile/pull/1781), our flaky sensors test; [#1782](https://github.com/omamobile/omamobile/pull/1782), lock hint (sent 2026-12-31). Delete `phone-lockhint` when it merges | Derek |
| [#1737](https://github.com/omamobile/omamobile/pull/1737), modem starts at boot | Derek. Rebased and answered 2026-12-30 |
| Wi-Fi out of the box: [kernel #473](https://github.com/omamobile/linux-omamobile/pull/473), [#1643](https://github.com/omamobile/omamobile/pull/1643) (draft) | [kernel #254](https://github.com/omamobile/linux-omamobile/pull/254), then an answer on the memory limit (kernel #255) |
| [kernel #429](https://github.com/omamobile/linux-omamobile/pull/429), USB stays up | Approved: push nothing |
| [kernel #510](https://github.com/omamobile/linux-omamobile/pull/510) | Review |
| AHL [#1](https://github.com/Jimbambuli/ahl/issues/1), [#2](https://github.com/Jimbambuli/ahl/issues/2), [#3](https://github.com/Jimbambuli/ahl/issues/3) (Mali crash), [#4](https://github.com/Jimbambuli/ahl/issues/4) (keyboard resize loses typed text; the author will fix it), our [#5](https://github.com/Jimbambuli/ahl/pull/5) and [#6](https://github.com/Jimbambuli/ahl/pull/6) merged 2027-01-01; sound plays and the sink suspends after, microphone untested | Its author |
| [ATL !411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) | Answer if asked; no new work |

When #254 gets its fix, test it that day. When something of ours merges, delete its line in `recipes/*.list` (`pr 1636` is due).

## Waiting on Logan
- A ten-minute walk with the phone locked in a pocket (Derek's last question on pick-up, and the step count). At the start: press power and lay it down at once; it should stay dark.
- Two short sounds at the ear ("ear" starts them).
- A yes to send the Wi-Fi sleep fix (kernel #474) to the kernel mailing lists; Derek asked.
- One Google sign-in on the phone.

## A work session
1. `date`; `df -h /home` (under 11 GB free: `scripts/tidy`).
2. `scripts/phone wake`, `scripts/phone test`: all ok. No answer: the phone sleeps, press power.
3. `scripts/phone upstream`, and read whole comments before answering.
4. Work. After each piece: change the line here or on the track page that changed, then look upstream again.

Fallback kernel: `phone flash 44-ours`. Each boot spends one of slot B's 3 tries: `phone tries`, `phone tries reset`.
