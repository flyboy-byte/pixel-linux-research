# The whole picture

Status: 2026-12-16, late night. One page: the phone, the work, what's left. Replace it, don't append to it. Detail lives in
[STATUS.md](STATUS.md) (hardware log), [NEXT-BUILD.md](NEXT-BUILD.md) (next kernel), [WIFI-MEMORY.md](WIFI-MEMORY.md) and
[KEYBOARD-ASSESSMENT.md](KEYBOARD-ASSESSMENT.md) (dictation).

## 1. The phone as it stands (Pixel 7a, Device B, slot B)

Kernel `6-pool4m` (`7.3.0-rc6-omamobile-push1-g8e30c79116fb`), a local test kernel. Stock Android stays on slot A.

| Works | Notes |
|---|---|
| Screen, touch, GPU (panthor), 60 Hz | Smooth (Logan). 120 Hz not done |
| USB (charging, network, ssh) | PR #429 tuning. Stalls under a 750 MB copy, cause unknown |
| Wi-Fi | Restricted 64 MiB pool. 54-94 Mbit/s down. **Started by hand each boot** |
| Microphones | **Started by hand each boot.** Muffled: little energy above 500 Hz |
| Dictation | Mic key → Omamobile voice bar → Voxtype → Groq + light cleanup. "Works amazing" (Logan). Needs internet, by choice |
| Bluetooth | Music to JLab earbuds works. Phone pairing drops back to "paired" |
| Vibration | Built-in ROM buzz, no firmware file |
| Restart into the bootloader without buttons | After `modprobe nvmem_max77759` |
| Interface previews | 6 shell PRs + 3 Settings PRs, switchable with `phone preview on/off` |

| Does not work / not tried | Why |
|---|---|
| Slot B marked good | Refused (`devinfo` 3.19, #804). Each boot uses one of 3 tries; a `phone flash` resets them |
| Speakers, earpiece | Both amplifiers held muted: no speaker protection yet |
| Calls, SMS, mobile data | Not started |
| Camera, fingerprint, GPS, NFC | Not started (fingerprint: nothing that writes RPMB without Logan's yes) |
| Sleep and wake, battery life | Never tested |
| Boot logo | Plymouth runs in text mode (no `splash` on the command line). Parked |

Each boot today: `modprobe nvmem_max77759`, `phone mic on`, `phone wifi on`. Until those run by themselves, the phone needs the
cable after every boot.

## 2. Our work, by repo

| Where | What | State |
|---|---|---|
| linux-omamobile #429 | Pixel 7a USB 2.0 tuning (our PR) | **Approved**, CI green, waiting for merge |
| linux-omamobile #255 | latentoperator's lynx Wi-Fi node | Our pool test report posted 2026-12-16 |
| omamobile #887, #1150 | Home swipe, recents | Short 7a reports posted 2026-12-16 |
| omamobile #36, #804 | Lynx port thread, slot marking | Commented earlier; #804 blocks slot marking |
| Kernel, local only | `omamobile-gs201-lynx-reboot-mode` (fastboot fix) | Proven on the phone. **PR candidate; Logan signs** |
| Kernel, local only | `test/lynx-haptics-rom` (ROM buzz fallback) | Proven on the phone. **PR candidate; Logan signs** |
| Kernel, local only | `test/lynx-next` (`IO_TLB_SEGSIZE` 2048, 64 MiB pool) | Bench change. Upstream form = per-pool limit, not written |
| Kernel, local only | `test/lynx-usbc` | Parked |
| Omamobile, local only | `test/native-groq` (voice bar knows about remote speech) | Installed by hand over package files. **A package update overwrites it.** PR candidate |
| Omamobile, local only | `preview/ui`, `test/lynx-tonight-overlays` | Local test builds, not for upstream |
| This repo (public) | `b72b07a`, `49766ba` | **2 commits not pushed** |

## 3. Features left, all of them (rough order of value)

1. Start the audio chip and Wi-Fi at boot.
2. Sleep and wake.
3. Mic quality (mixer controls first; may need no kernel).
4. Slot marking (#804; the `devinfo` write is Logan's, after the maintainer agrees).
5. Speakers with protection.
6. 120 Hz.
7. Boot logo.
8. Calls and mobile data.
9. Camera.
10. Fingerprint.
11. GPS.
12. NFC.
13. USB under heavy load.
14. Bluetooth phone pairing that stays connected.
15. USB-C host (parked).
16. Upstream: a per-pool swiotlb limit.
17. Upstream: the fastboot-fix PR and the haptics PR.

## 4. Tests to run

| Test | Why | Needs |
|---|---|---|
| Overnight: unplugged, Wi-Fi on, screen off | Battery drain and whether anything dies | Logan unplugs at night; the log in `/var/log/phone-stats.csv` |
| Sleep and wake, 10 cycles | Decides whether this is a phone | Power button |
| Wi-Fi for hours, and across sleep | Pool spare is about 10 MiB | Wi-Fi on |
| Reboot tries | Confirm a normal reboot keeps slot B for 3 boots | 2 reboots |
| Dictation edge cases | Self-correction, Cancel, switching apps, no network | Logan's voice |
| Terminal key row in Foot | It should show only in a terminal | Logan |
| Edge back, shade swipe, Quick Settings, Settings pages | Preview PRs #582 #553 #1444 #1003 #1006 #1007 | Logan |
| Keyboard size after a reboot | It was found back at 1.9 tonight, cause unknown | 1 reboot |
| Earbuds call mic (#1079), Pixel 9 file send (#1424) | Upstream asked | Earbuds, Pixel 9 |

## 5. Userspace, as we go

- **Dashboard** (Now, Setup, Gestures) is installed. It uses about 230 MB while open.
- **Duplicate helpers:** after the shell restarts tonight, three `omamobile-osk-watch` and two `omamobile-call-watch` copies run. A reboot clears them; worth reporting upstream if it repeats.
- **Voxtype on-screen display:** about 230 MB (`qs`). The shell itself is about 720 MB.
- **Keyboard size:** set back to 1.0 tonight. Find what sets 1.9.
- **Voice bar patch:** goes when `omamobile-shell` updates. Upstream it, or reapply after updates.
- **Tokalot:** deleted and out of scope. The Groq key stays in the keyring (`phone-voxtype` reads it).

## What tonight did (2026-12-16)
First boots of the graphics, mic and Wi-Fi kernels. Wi-Fi works, first without a pool and then from a restricted pool, and the
results are posted upstream. Native Groq dictation replaced Tokalot. Cost: about half the night went to Tokalot, two agents
edited one script, and there were two build mistakes (wrong mount, overlays dropped).
