# Status: start here

As of **2027-01-01**. Where it is all going: [GOALS.md](GOALS.md). Change lines in place; history is in [archive/](archive/README.md).

## Now
- **The phone:** Pixel 7a on our kernel `47-ours-aoc` and our packages of 2027-01-01. Every check passed on 2027-01-01.
- **Main target:** Android apps with AHL: how far can it go? ([track](ANDROID-APPS.md), Logan's direction.)
- **Frozen:** ATL. No work on it unless Logan reopens it.
- **Upstream:** 26 of our requests merged in Omamobile's repositories, 10 open. Merged isn't released: the newest image is from 2026-11-24.

## Next
The order is Claude's proposal; one word from Logan changes it. Upstream swept 2027-01-01.

**Without the phone (now)**
1. Answer upstream: `scripts/phone upstream`, and the AHL threads.
2. Lock hint (omamobile#1782): an event-driven `hyprland-lock-notify-v1` client (`upstream/wt-locknotify`). Push after it has run on the phone.
3. Torch twist and steps: ported to the merged pick-up code (2027-01-01) and in `recipes/packages`, which applies again; not built or run on the phone.
4. Built 2027-01-01, not flashed: kernel `46-ours` (that day's upstream plus our recipe) and `47-ours-aoc` (the same plus [kernel #546](https://github.com/omamobile/linux-omamobile/pull/546)).
5. [Deep sleep](SLEEP.md) (job B): read [the 9a plan](https://github.com/omamobile/omamobile/issues/988) and the driver code; write what to read from the power firmware.

**With the phone**
- Done 2027-01-01, all checks pass: kernels `46-ours` and `47-ours-aoc` flashed (the phone now runs **47**); [#1794](https://github.com/omamobile/omamobile/pull/1794) (two sleeps), [kernel #546](https://github.com/omamobile/linux-omamobile/pull/546) (restart with sound playing; not compared without it) and our new lock hint ([#1782](https://github.com/omamobile/omamobile/pull/1782), pushed) work on the 7a.
- Packages from 2027-01-01's upstream plus our recipe are installed (old `omamobile-gnss` kept: its prebuilt shim is missing in the build tree). Twist and steps start; a real twist and a walk are untested. The Speaker button ([#1276](https://github.com/omamobile/omamobile/pull/1276)) is back, its test clash solved in the laptop's `git rerere`; not tried on a call. Do not restart `omamobile-sitd` by hand with data up: reboot.
- Next by hand: the lock cards [#1816](https://github.com/omamobile/omamobile/pull/1816) / [#1809](https://github.com/omamobile/omamobile/pull/1809) and PIN pad [#1808](https://github.com/omamobile/omamobile/pull/1808).
- Not run: [#1814](https://github.com/omamobile/omamobile/pull/1814) (needs a restart inside a few seconds of boot), [#1800](https://github.com/omamobile/omamobile/pull/1800) (`pacman -Syu` would also overwrite our patched Hyprland).
- The pick-up follow-up (`upstream/wt-pickup-settle`) needs a real pick-up.

**AHL, when its next version is out** (announced in its repository, not released 2027-01-01)
1. Install; redo the idle wakeups (#7) and the hidden-window drawing with "Pause hidden apps" (#1).
2. Keyboard typing after a resize (#4); start on Mali without our driver (#3: it was only tried with a stand-in).
3. The new alarm that wakes the computer, asleep on the phone; sound and microphone.
4. The package split (`ahl-linux`, `ahl-core`, ...) on Arch Linux ARM.
5. Report in the existing threads. Nothing new until then.
The phone runs 0003 with our fixed Mali driver (original: `/root/libvulkan_panfrost.so.orig`). [Track](ANDROID-APPS.md#next).

**After upstream merges**
- #1800, then our #1770 needs a rebase to `0.57.0-3.10`. #1805 or #1759 and our #1780 share a Mesa number: the maintainer renumbers.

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
