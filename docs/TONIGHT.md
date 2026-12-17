# Tonight, 2026-12-16

Status: everything compiled and staged (2026-12-16 afternoon). No new kernel has booted yet.

## The checklist
Stop after any line. Say what happened and Claude checks the rest. Details for each are further down.

| | Run or do | Good result |
|---|---|---|
| 1 | Cable in, `phone internet on` | "the phone is online" |
| 2 | Hold the phone, `phone buzz builtin` | One weak buzz |
| 3 | JLabs play/pause, widget buttons, a photo from the Pixel 9 | Each one works |
| 3b | Dashboard > Gestures: try each swipe. Then flip a few switches in Setup | Each does what it says. If one feels wrong, `phone preview off` and compare |
| 4 | `phone flash 1-fastboot-fix` | Linux comes back, then it reaches the bootloader by itself | **PASSED 2026-12-16: Logan flashed 2-graphics next and it reached the bootloader with no buttons.** |
| 5 | `phone flash 2-graphics` | Smooth scrolling | **BOOTED 2026-12-16 (`gb2c336a6cf5d`): panthor GPU bound, DSI panel taken over, 1080x2400 at 60 Hz, keyboard back to 1.0. Logan: "it feels awesome". Chromium loaded Google over the USB internet share.**
| 6 | `phone flash 3-mic`, `phone mic on`, `phone mic test` | "sound came in", then try Tokalot | **PASSED 2026-12-16 (`gd7cca610a381`): audio chip started with `phone mic on`; Logan said "what up my dude" and Groq transcribed exactly that in 1.6 s. Offline (base model) heard "What up my dude?" four times, a repeat loop. The sound is muffled: only 4-7 % of its energy is above 500 Hz (speech: a third or more), so the first clip was unreadable and the second only just worked offline.**
| 7 | `phone flash 4-wifi`, `phone mic on`, `phone wifi on` | Networks listed | **WI-FI WORKS 2026-12-16 (first time ever): flashed, `phone mic on`, `phone wifi on`. PCIe link up Gen2 x1, WCN6855 hw2.1 found, firmware loaded, interface `wlp1s0`, a scan lists networks on 2.4 and 5 GHz. Joined Logan's 5 GHz network from the phone: 0 % loss, 26 Mbit/s down and 6 Mbit/s up at -76 dBm, no kernel errors. Not yet: suspend and resume.**
| 8 | `phone flash 5-wifi-pool`, then the same two commands | Same as 7 |

- **Must do first: 1, 2, 4, 5.** The rest can wait for another night. The 30-minute battery tests (steps 7 and 10 below) are optional.
- **Stuck or looping:** hold Power + Volume Down, then `phone flash 0-undo`.
- **Claude, after 4 and 5:** run `modprobe nvmem_max77759` on the phone, or the fastboot fix does nothing.

# Details

## Step 3b: interface check (no flashing, previews are already on)
Tell Claude which ones feel wrong; "fine" is a useful answer too.

| Try | Should do | Upstream change |
|---|---|---|
| Long swipe up on the bottom bar, in an app | Home, every time | #887 |
| Swipe up on the bar, hold still | Recent apps, last used first | #887, #1150 |
| Edge swipe inside Quick Settings, all apps, recent apps, Chromium | Back one step | #582 |
| Swipe up on the notification card | Shade closes | #553 |
| Open Quick Settings | Tiles show their state quickly | #1444 |
| Settings: Accessibility, Apps, Notifications | Pages open; clear the old notifications there | #1003 #1006 #1007 |
| Dashboard > Setup: keyboard size, night light, theme | Changes at once, and the switch stays right | ours |

**Result, Logan, 2026-12-16 (by finger, on the phone):**
- Long swipe up goes home: works (#887). Swipe up and hold gives recent apps: works (#887, #1150).
- Edge swipe back in Quick Settings and the app drawer: "I think works" (#582). Not sure; retest with a clear case, such as the drawer then a single edge swipe.
- Dashboard > Setup keyboard size: result was vague, so not counted.
- Not tried yet: shade swipe up (#553), Quick Settings speed (#1444), the three Settings pages, night light and theme. Do these after the graphics kernel, when the screen is smooth.
Compare with the official version: `phone preview off`, then `phone preview on`.
Afterwards Claude drafts test reports for those changes from what Logan saw.
#1059 (Settings icon) only shows on a brand new home screen, so there is nothing to try.

**Opus review: DONE 2026-12-16** (results at the end of `docs/OPUS-REVIEW.md`). Nothing found that risks a brick, but one driver the fastboot fix needs does not load by itself (below).

**One thing Claude must do in round 2:** after flash 1 (and again after flash 2) boots, run `modprobe nvmem_max77759` on the phone. The lynx package blacklists it, and without it the fastboot fix does nothing.

## Phone session, in person
In order. Stop anywhere, every row stands on its own. Have Claude open on the laptop and say what happened; it checks the rest.

### Round 1: toys (no risk)
| | You do | Pass looks like | What it gets us |
|---|---|---|---|
| 1 | Turn on the JLabs, let them connect | They connect and stay connected | Claude checks no `bt-addr@hci0:N` unit failed: that finishes our test of omamobile#1079 |
| 2 | Play a song, press play/pause on the JLabs | Music pauses | Media keys confirmed |
| 3 | Tap the status widget, press Torch, Buzz, Stay awake, Terminal | Each does its thing | Dashboard done |
| 4 | Send a photo from the Pixel 9 over Bluetooth | Notification, and it is in Downloads (laptop to 7a passed 2026-12-16) | Test report for RFCOMM (#1424) |
| 5 | `phone claude`, log in, ask it "why is my phone warm" | It answers from the sensors | Claude on the 7a |
| 5b | Hold the phone, `phone buzz builtin` | One short weak buzz, then "normal haptics driver is back" | Vibration with no closed file: a PR of its own | **PASSED 2026-12-16: felt (Logan). Chip rev 0xa1 ID 0x40a260 ran on its ROM with no firmware file, no errors.**

### Round 2: the flashes
| | You do | Pass looks like | If not |
|---|---|---|---|
| 6 | Nothing: the Opus review is done | | |
| 7 | Unplug 30 min (eat), plug in, say so | We have the "before GPU" battery number | |
| 8 | `phone flash 1-fastboot-fix`, hold Power + Volume Down | Linux comes back. Claude loads `nvmem_max77759`, checks `nvmem-reboot-mode` is bound, then reboots it to fastboot and **it gets there by itself** | `phone flash 0-undo` |
| 9 | `phone flash 2-graphics` | Desktop comes up, scrolling is smooth | `phone flash 0-undo` |
| 10 | Play with it. Unplug 30 min again | "After GPU" battery number. Set the keyboard scale back to 1.0 first: this kernel reports the real screen size, so 1.9 will be far too big | |

### Round 2b: the built-in mic, then Tokalot (added 2026-12-16)
| | You do | Pass looks like | If not |
|---|---|---|---|
| A | `phone internet on`, type the laptop password | "the phone is online" | Offline voice typing still works |
| B | `phone flash 3-mic` | Desktop comes back, same as after flash 2 | `phone flash 2-graphics` |
| C | `phone mic on` | A sound card is listed | Claude reads the log. A restart clears it: nothing starts by itself |
| D | `phone mic test`, talk for 5 seconds | "sound came in" | "silence" means the mic power or the mic list is wrong |
| E | Tap a text box, hold Mic, talk | Tokalot types it | |

`3-mic` is the graphics kernel plus the 7a startup fixes, the audio chip, sound card and amplifiers in the device tree. Speakers stay muted on purpose.
After every restart the mic needs `phone mic on` again, until it has proven itself.

**Then Wi-Fi (bench only):**
| | You do | Pass looks like | If not |
|---|---|---|---|
| F | `phone flash 4-wifi` | Desktop comes back. Bluetooth stays off until step G | `phone flash 3-mic` |
| G | `phone mic on`, then `phone wifi on` | "Wi-Fi is up. Networks in range: N" | One try per restart. Claude reads the log |
| H | Pick your network on the phone | It gets online with the cable's sharing off | |
| I | Only if H worked: `phone flash 5-wifi-pool`, then G and H again | Same result as `4-wifi` | Back to `4-wifi`. Claude reads which buffer was refused |

`5-wifi-pool` answers the maintainer's open question on linux-omamobile#255: does ath11k run from a restricted pool? See `docs/WIFI-MEMORY.md`.

Keep the cable in: an early test on another 7a lost USB when Wi-Fi stalled. If the phone freezes, hold Power + Volume Down.
`3-mic` and `4-wifi` share one kernel: the graphics kernel plus latentoperator's linux-omamobile#251, #252, #253, #255 (without its DMA pool).
The Wi-Fi chip's memory access is not confined, so this is for our own phone and not something to publish as ready.

**USB-C Ethernet: built and parked** (no adapter to test with). Images in `upstream/work/parked/`, kernel `ge5d3cba94e8e`: the 7 Pro's #376 ported to the 7a. Its drivers have to be copied to the phone again before use.

### Round 3: cash it in
| | What | Who |
|---|---|---|
| 11 | Test reports on #1079, #202, #1424 with tonight's results | Claude |
| 12 | Fastboot fix as your second kernel PR, if 8 passed | Claude writes it, you sign off |
| 13 | Commit and push this repo, after an identifier check | Claude, on your word |

### Round 4: fingerprint, only if rounds 1 to 3 went well (Logan, 2026-12-16)
Look first, touch second.
1. Claude scopes it read-only: what exactly gets written to RPMB, what stock Android already has there, what kernel work and vendor files a 7a needs, what FlorencioJP ran.
2. Decide together with that in front of us. Nothing that starts storageproxyd runs before Logan has said yes to the permanent write specifically.

**If a boot hangs or loops: hold Power + Volume Down straight away.** Three unmarked boots drop the phone to Android on slot A, which can wipe the Linux install.

### Proofed ahead of time, 2026-12-16
- `phone flash`: run against a fake fastboot in six cases (clean, write fails midway, locked bootloader, boots but USB dead, corrupt image, wrong file in folder). One bug found and fixed. No write outside slot B in any case. Not yet run on hardware.
- `0-undo`: all five images match the phone's slot B byte for byte.
- Fastboot fix: PMIC cell, offset and value are identical to cheetah's; the three modules it needs are on the phone, but one is blacklisted and has to be loaded by hand. Stock lynx DT does not describe this path (Google does it in driver code), so only the phone test proves it.
- `2-graphics`: compiled DTB decompiled; USB fix, fastboot fix, display, GPU, touch, haptics, torch, Bluetooth, fuel gauge all present.
- #1079: rule installed on the phone at `/etc/udev/rules.d/80-omamobile-bt-addr.rules` (delete it to revert). Controller half passes; connection half is step 1.

### Not tonight without a separate decision
- **Fingerprint** (omamobile#1437). It works on someone else's 7a, but it starts Trusty's storage daemon, which **writes to RPMB: permanent, shared with stock Android on slot A, not undone by reflashing or `0-undo`.** It also needs more kernel work and vendor files. Checked 2026-12-16: none of it is installed, and nothing tonight can start it.

Flashes are after the toys on purpose: everything in round 1 is tested on the kernel we know.

## What works from where

| From work (Claude can do it, laptop on, cable in) | Only in person |
|---|---|
| Run anything on the phone, install packages | Hold the bootloader buttons (until flash 1 passes) |
| See the screen, wake it, lock it | Recover if a boot doesn't come back |
| Change settings, keyboard, configs | Plug or unplug the cable |
| Read battery, usage, logs | Turn on the JLabs, talk, listen |
| Build kernels and apps, copy them over | Feel vibration, see the torch, judge smoothness |
| GitHub: PRs, issues, replies | Anything with your laptop sudo password |
| Write and test most features with fake inputs | Your kernel `Signed-off-by` |

No flashing or rebooting while you're away: a boot that fails needs a person.

## Flashes
1. **Fastboot fix.** `phone flash 1-fastboot-fix`, hold Power + Volume Down.
   - Then: `phone run systemctl reboot --reboot-argument=bootloader` (or as root on the phone). **Pass:** the bootloader screen appears by itself.
2. **Real display driver + GPU.** `phone flash 2-graphics` (hands-off entry if 1 passed).
   - Kernel `7.3.0-rc6-omamobile-push1-gb2c336a6cf5d`, modules already on the phone.
   - **Pass:** desktop on screen, `/dev/dri/renderD128` exists, USB still holds. **Then look at:** smoothness, brightness, screen off/on, the UI's RAM.
- **Something wrong?** `phone flash 0-undo` puts back the kernel from this morning (PR #429), all five images.

## Quick tests, no flash
- [ ] `phone buzz`: does it vibrate?
- [ ] `phone torch on`, then `phone torch off`: does the light come on?
- [ ] JLabs connected, song playing: does the play/pause button work?
- [ ] Unplug the cable, wait a minute: does the screen time out again? Plug in: does it stay on?
- [ ] `phone lock`, then `phone unlock` in a laptop terminal.
- [ ] `phone internet on` (laptop sudo): does the phone get online?
- [ ] Share a photo from the Pixel 9 over Bluetooth to the 7a.

## If it all works, what we can send upstream
- [ ] Fastboot fix as PR #2 (branch `omamobile-gs201-lynx-reboot-mode`, needs your sign-off)
- [ ] Our 7a result on display/GPU PR #202
- [ ] Our result on the RFCOMM PR #1439 (after the file or a call works)
- [ ] Vibration confirmed on CP4A, on #36
- [ ] Bug report: pacman is broken on contributor-built images (diagnosed)

## Bigger features, not started
- **Sound card: speakers and built-in mic.** No ALSA card at all today. It goes through the AoC: working on the 7 Pro (omamobile#1091, linux-omamobile#193),
  panther's speaker amps merged in #287, and **FlorencioJP already has speakers and mic working on a 7a** in a private build (omamobile#36, 2026-12-12). **Asked on #36 on 2026-12-16** whether the mic works with speakers muted and whether they will send it; not waiting for the answer (Logan)
- ~~USB-C host mode on the 7a, porting #376~~ built 2026-12-16, untested, parked: needs an adapter or hub
- Memory speed scaling, porting #344
- Wi-Fi boot test for #251. Wi-Fi already works on FlorencioJP's 7a with an older test tree and their own vendor files (omamobile#36); DMA confinement is what blocks it upstream
- Sleep battery drain, measured with the new display driver
- Why the UI holds 1.7 GB of RAM

## Keyboard and apps backlog (PROPOSED, Claude)
Keyboard is squeekboard. Binder is already in our kernel and upstream ships `omamobile-waydroid` (runs on the 7 Pro, open crash in #767).
- [ ] Android apps in Waydroid. Needs the GPU flash and internet
- [ ] Vibrate on keypress (upstream has a settings page open in #629; our vibration now works)
- [x] Terminal keys (already existed, made taller), keyboard size, line wrapping: `scripts/on-phone/keyboard-setup`
- [ ] Recheck keyboard size after flash 2 (screen size will report correctly, 1.9 may be too big)
- [ ] Pair a Bluetooth keyboard
- [ ] Web apps already installed (Google Messages, WhatsApp, YouTube): try them once online
- [ ] KDE Connect or similar: laptop clipboard, notifications, files
- Voice typing: **phone mic or nothing** (Logan, 2026-12-16). The Mic key no longer uses a headset. It waits for the built-in mic
- [ ] An app of our own: a "phone status" panel
- [ ] **Tokalot on the phone.** Tested 2026-12-16: the Linux app (0.24.0) cross-built for `linux-arm64` with no changes, runs from
      `~/.local/opt/Tokalot` on the 7a, and transcribed a test clip offline, word perfect, in 3.9 s on the CPU (cleanup not tested).
      Groq works too (2.2 s). Details: `docs/TOKALOT-ON-PHONE.md`. Left to do: the built-in mic, an on-screen talk button in place of Ctrl+Super, typing into apps, a phone-sized window.
      It's Logan's cousin's project: nothing pushed or posted without Logan's OK.

## Monitoring
`phone battery`, `phone usage`, `phone logs`. The phone logs battery, heat, load and RAM once a minute to `/var/log/phone-stats.csv`
(`systemctl disable --now phone-stats` to stop). No clean idle CPU number for before flash 2 yet (the 26% Hyprland reading was a lifetime average from `ps`, taken while screenshotting). UI is about 1.7 GB.
- [ ] Unplugged for 30 min before and after flash 2, compare mA

## Other people's PRs we can test on the 7a (found 2026-12-16)
| PR | What we'd check | Needs |
|---|---|---|
| omamobile#1079 Bluetooth address unit | We hit this bug (`omamobile-bt-addr@hci0:N` failing). Install, connect, see it stays clean | Remote, plus one Bluetooth connect |
| omamobile#1437 7a fingerprint profile (FlorencioJP, who tested our USB PR) | Enroll a finger, unlock with it. Read what it does to secure storage first (see #1273) | In person, review first |
| linux-omamobile#202 + omamobile#829 display and GPU | This is flash 2. Our result is the test report | Tonight |
| linux-omamobile#412 GS201 pinctrl EINT19 | Boot it, buttons and interrupts still fine | A kernel build + flash |
| linux-omamobile#251, #254, #255 Wi-Fi groundwork | Boots on a 7a, no regressions | A kernel build + flash |

## Found on our phone, not reported upstream (title search 2026-12-16, recheck before posting)
- [ ] `fbd-ledctrl` missing: torch LED error every boot
- ~~squeekboard and `mobi.phosh.OSK.service`~~ already covered by omamobile#1142 and #1291
- ~~Keyboard too flat, screen size wrong~~ reported by pgattic on linux-omamobile#202, fixed in the branch flash 2 uses
- [ ] systemd's pager chops every long line on a phone-width terminal (small PR: `SYSTEMD_LESS`)
- [ ] Terminal key row is about half the height of the letter rows (small PR)
- [ ] pacman refuses everything on images built with `--local` (local signing key never trusted)
- [ ] quickshell holds ~1.7 GB of RAM at idle (needs more evidence first; recheck after GPU)
| 9 | `phone flash 6-pool4m`, then `modprobe nvmem_max77759`, `phone mic on`, `phone wifi on` | Same as 7, and `failed to setup link desc` gone | Back to `4-wifi` |

