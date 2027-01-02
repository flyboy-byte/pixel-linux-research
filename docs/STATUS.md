# Status: start here

As of **2027-01-01**. Where it is all going: [GOALS.md](GOALS.md). Change lines in place; history is in [archive/](archive/README.md).

## Now
- **The phone:** Pixel 7a on our kernel and packages of 2027-01-01 (unplugged since that evening).
- **Main target:** Android apps with AHL: how far can it go? ([track](ANDROID-APPS.md), Logan's direction.)
- **Frozen:** ATL. No work on it unless Logan reopens it.
- **Upstream:** 29 of our requests merged in Omamobile's repositories, 7 open. Merged isn't released: the newest image is from 2026-11-24.

## Next
The order is Claude's proposal; one word from Logan changes it. Logan 2027-01-01: close things, deep sleep, AHL; no helpers this session.

**Without the phone**
1. Answer upstream: `scripts/phone upstream`, and the AHL threads.
2. [Deep sleep](SLEEP.md) (job B): after the first phone read of `modules/flexpmu-dbg`, idle states below C2 and SICD behind switches.
3. AHL, when its next version is out (not yet 2027-01-01): install; redo idle wakeups (#7) and hidden apps (#1); typing after a resize (#4); Mali without our driver (#3); the alarm that wakes the computer; microphone; the package split. Report in the existing threads. [Track](ANDROID-APPS.md#next).

4. **Browser scaling** (Logan, 2027-01-01: very usable, a little small). Today `omamobile-browser-setup` starts Chromium and Electron apps with `--force-device-scale-factor` of screen width / 578 (at most 0.83), which shrinks text and buttons along with the layout. Find out what looks wrong on the 7a, compare factors and page zoom on the same pages, and send the better default upstream.

**Ideas from use** (Logan, 2027-01-01)
- Desktop browsers on a phone: separate button size (browser factor) from text size (page zoom); try Firefox with postmarketOS's `mobile-config-firefox`; an Android browser through AHL; patching Chromium is not worth it.
- Long press as right click: Chromium-family browsers have it (`omamobile-longpress-menu`); see where else it is missing.
- A better clipboard: Omarchy's history is already a Quick Settings tile (Clipboard). If that is too far away, put a way to it on the keyboard (see omamobile#977, a Copy key).

**With the phone, in this order**
1. `scripts/phone test`, then `scripts/phone setup` (the fixed `ahl-idle`).
2. Install the eight packages built 2027-01-01 22:18 (`upstream/ours-os/out/lynx/repo`, tonight's upstream plus our recipe), test.
3. `insmod` the [sleep record module](../modules/flexpmu-dbg/README.md) on kernel 47; read it before and after sleeps.
4. `scripts/ahl-mem.py --stop`: the first comparable AHL memory figures.
5. By hand, Logan or on request: a real twist and a walk (torch, steps), a call with the Speaker button, the pick-up follow-up.

The phone last ran kernel `47-ours-aoc` with the afternoon's packages, every check passing (2027-01-01); the AHL there is 0003 with our fixed Mali driver (original: `/root/libvulkan_panfrost.so.orig`). Do not restart `omamobile-sitd` by hand with data up: reboot.

**Builds** work from a fresh clone (recipes hold the patches and the conflict solutions; checked 2027-01-01 on packages). Still needs an Android NDK only when `omamobile-gnss`'s Android sources change.

**Saved, unsent** (`recipes/pending/`): the pick-up follow-up (#1682, needs a real pick-up); the ath11k resume series (7 commits, for the mailing lists once Logan says); a change to the dictation panel never finished (`native-groq-voice.diff`). Old experiment branches in `upstream/kernel-tonight` stay local.

**Later:** a clean install on a stranger's 7a ([what is missing](HARDWARE.md#what-a-strangers-7a-lacks-today); erases the phone's Linux, needs Logan's yes).

| Ready to send | Where | First |
|---|---|---|
| Twist for the light, then steps | `twist-torch.patch`, `steps.patch` in `recipes/packages` | Steps need a real walk |
| Volume key or turning over silences a call | `silence-ring.patch` | omatel #22 is merged |
| Wi-Fi link rests while the modem is on | `wifi-link-rests-lynx.patch` | [Kernel #510](https://github.com/omamobile/linux-omamobile/pull/510) merges |
| Gestures page in Settings | `settings-gestures.patch` | #1682 is merged; try the page on the phone |

## Waiting on others
| What | Waits for |
|---|---|
| [#1766](https://github.com/omamobile/omamobile/pull/1766) sound, [#1737](https://github.com/omamobile/omamobile/pull/1737) modem at boot, [#1780](https://github.com/omamobile/omamobile/pull/1780) PanVK | All approved 2027-01-01. Derek merges; sound waits for the next kernel release |
| [#1770](https://github.com/omamobile/omamobile/pull/1770), covered windows are suspended | Derek tries it on a 7 Pro first |
| [#1782](https://github.com/omamobile/omamobile/pull/1782), lock hint | Derek chooses between it and #1145 and asks for **no more work until then** (flaky test #1781 merged) |
| Wi-Fi out of the box: [kernel #473](https://github.com/omamobile/linux-omamobile/pull/473), [#1643](https://github.com/omamobile/omamobile/pull/1643) (draft) | [kernel #254](https://github.com/omamobile/linux-omamobile/pull/254), then an answer on the memory limit (kernel #255) |
| [kernel #429](https://github.com/omamobile/linux-omamobile/pull/429), USB stays up | Approved: push nothing |
| [kernel #510](https://github.com/omamobile/linux-omamobile/pull/510) | Review |
| AHL [#1](https://github.com/Jimbambuli/ahl/issues/1), [#2](https://github.com/Jimbambuli/ahl/issues/2), [#3](https://github.com/Jimbambuli/ahl/issues/3) (Mali crash), [#4](https://github.com/Jimbambuli/ahl/issues/4) (keyboard resize loses typed text; the author will fix it), our [#5](https://github.com/Jimbambuli/ahl/pull/5) and [#6](https://github.com/Jimbambuli/ahl/pull/6) merged 2027-01-01; sound plays and the sink suspends after, microphone untested | Its author |
| [ATL !411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) | Answer if asked; no new work |

When #254 gets its fix, test it that day. When something of ours merges, delete its line in `recipes/*.list` (`pr 1276` and `pr 1679` clash with upstream in test files only; `git rerere` on the laptop solves it).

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
