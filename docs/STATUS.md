# Hardware status and game plan

**Current state and next steps: [PLAN.md](PLAN.md); if this page disagrees with it, PLAN wins.** On 2026-12-23 Device B runs set `20-rebased` (`7.3.0-rc6-omamobile-push1-g2b4ead647c76`) with our patched `ath11k` and `mhi` drivers. The rest of this page is the record from 2026-12-16 and later additions.

Page last revised as a whole 2026-12-16 (late night). **Whole picture on one page: [PICTURE.md](PICTURE.md).** **Next session: [TONIGHT.md](TONIGHT.md). Tests: [TESTS.md](TESTS.md). Upstream: [CONTRIBUTIONS.md](CONTRIBUTIONS.md). Next kernel list: [NEXT-BUILD.md](NEXT-BUILD.md).** Evidence: [experiment log](../experiments/2026-12-15-device-b-first-install.md).
Daily commands: [DEV-LOOP.md](DEV-LOOP.md). Why we are doing this: [GOALS.md](GOALS.md). Lessons to reuse: [LESSONS.md](LESSONS.md).

- **Device A**, Pixel 7 (`panther`): OEM unlocking grayed out. Nothing done on it; the investigation was closed on 2026-12-17 by the owner (stock reference only, see DEVICES-AND-UNLOCK.md).
- **Device B**, Pixel 7a (`lynx`): **slot B; on 2026-12-16 its kernel was `6-pool4m` (`7.3.0-rc6-omamobile-push1-g8e30c79116fb`; now `20-rebased`, see above).** Works:
  USB, graphics (panthor, 60 Hz), built-in buzz (ROM), microphones (muffled), **Wi-Fi from a 64 MiB restricted pool**,
  hands-off restart to the bootloader, timed sleep and wake (13 of 13). **Starts by itself since 2026-12-16** (`scripts/on-phone/boot/`, upstream's
  own services adapted); nothing to type after a restart.
  Stock `CP4A.261205.008.B2` on slot A, bootloader `lynx-17.0-16466937` on both slots.
- **Dictation: native Voxtype + Groq, built by Codex, deployed 2026-12-16** (see `docs/KEYBOARD-ASSESSMENT.md`). Codex had
  it for one stretch only; either agent may work on it after checking the other is not mid-edit.
- **Upstream, 2026-12-16:** pool results posted on linux-omamobile#255; short Pixel 7a reports on omamobile #887 and #1150.
  #429 (USB tuning) approved, waiting for merge.

## What we know (MEASURED on Device B, unless tagged)

| Topic | Result |
| --- | --- |
| Boot on the CP4A bootloader | Works, though our images carry an older rollback index (1783209600) than stock (1796428800) |
| Screen, touch, login, terminal | Work |
| USB link | **Fixed by the 7a's own signal values**: over 10 minutes with 0 drops, against 3 drops in seconds with the old ones |
| USB under heavy load | Pings stall and some reads retry during a 750 MB copy. Cause UNKNOWN |
| Bluetooth audio | **Works**: music to JLab JBuds Lux ANC headphones, sounded right (2026-12-16) |
| Bluetooth | Pairs and connects with a Pixel 9 (REPORTED by Logan), then falls back to "paired"; reconnects by itself after a boot. File sharing works from the laptop (RFCOMM module plus `phone-receive`); Pixel 9 and headset calls untested |
| `tools/phone-smoke` | Required checks pass |
| Radio backup | 7 partitions, checksums verified, in gitignored `private/`. Never share it |
| Vibration | Driver runs with the owner's extracted firmware. The built-in version (no file) buzzed too (2026-12-16) |
| Mic, Wi-Fi, GPU | All work on `6-pool4m`. FlorencioJP had Wi-Fi, mic and speakers on another 7a before us (omamobile#36) |
| Marking slot B good | Refused every boot (`devinfo` 3.19; upstream #804), so each boot spends one of 3 tries |

## Until slot B is marked

**Running out of tries can cost the install.** Upstream #252 records a phone that fell back to stock and lost its Omamobile
install to stock's first boot. Not a limit on work (Logan, 2026-12-16): fastboot resets the count. When tries run low, enter the bootloader, read `slot-retry-count:b`, run
`fastboot --set-active=b`, then boot.

## Next steps (PROPOSED by Claude, 2026-12-15)

1. ~~Finish the USB PR~~ DONE 2026-12-16: the exact branch passed its 10-minute run and is ready for review. Answer reviews.
2. **Slot marking.** Evidence is ready (`devinfo` bytes match fastboot's values). The write waits for the maintainer's word
   on #804, and Logan runs it.
3. ~~Install report on #36~~ DONE 2026-12-15. Watch #36, #804 and the PR for replies.
4. **Bluetooth**: ~~headphone audio~~ DONE 2026-12-16. Next: a kernel with RFCOMM (#1439) for calls and file sharing.
5. **Skill v1** from [LESSONS.md](LESSONS.md). Then vibration firmware, and Android apps once the 7a's GPU support lands.

~~Make USB hold~~ DONE 2026-12-15, with its control. ~~Back up the radio data~~ DONE. ~~`AUTO_WRITE=no`~~ DONE.

## Plan for 2026-12-16 (agreed with Logan)

While Logan is at work, in order:
1. ~~RFCOMM + `bluez-obex`~~ DONE, live, no flash. OBEX Object Push and Handsfree are advertised. File push laptop to 7a PASSED 2026-12-16 (300 KB, same checksum) after adding `phone-receive`: obexd refuses every file unless an agent answers, and only writes inside `~/.cache/obexd`. Tonight: send a photo from the Pixel 9.
2. ~~Mobile Linux skill, v1~~ DONE: `skills/mobile-linux/`, linked into `~/.claude/skills/`. Not yet tried from a fresh session.
3. ~~Build `reboot bootloader` support~~ BUILT, not flashed. Branch `omamobile-gs201-lynx-reboot-mode` (`9815bad35`, unsigned, not
   pushed); images with PR #429 included in `upstream/work/images-reboot-mode/`. Tonight:
   `bash upstream/work/flash-pr429.sh upstream/work/images-reboot-mode/boot.img reboot-boot-time`, then on the phone
   `systemctl reboot --reboot-argument=bootloader` and see whether fastboot appears. It writes a reboot reason into PMIC user memory.
4. ~~Turn off voice typing~~ DONE. Back on with: `systemctl --user enable --now voxtype` on the phone.
5. UI shell's 1.7 GB of RAM: measured, not an idle leak. Cause open; recheck with a GPU kernel.
6. ~~`phone` command v1~~ DONE (`scripts/phone`). status, screen and wake tested; unlock needs Logan's password, test tonight.
7. ~~Stay awake only while plugged in~~ DONE (`scripts/on-phone/`, user service `usb-stay-awake`). **Unplug test 2026-12-17/18 failed**: the USB gadget state stays `configured` after the cable is pulled, so the service held Stay awake all night and `omamobile-sleepd` refused to sleep (journal: "not sleeping: Stay awake is on"). Fixed 2026-12-18: it also requires a charger supply with `online` 1. Not yet re-tested unplugged.
8. Headphone buttons: already wired (bindings, mpv-mpris; the UI's play/pause pauses mpv). A real press on the JLabs is the only test left.
9. Internet over Bluetooth from the Pixel 9: tonight, it needs Bluetooth tethering switched on on the Pixel.
10. If there is time, read-only groundwork: memory speed scaling (#344) and the failing 384 MB reservation.

No flashing or rebooting while Logan is away. No uninstalling apps; debloating is Logan's call.

Tonight, with Logan present: flash 3 (Logan enters the bootloader once) and test a hands-off reboot into fastboot.
Later: `phone flash` once fastboot reboot works; graphics (#181 + #202); a 7a boot test for Wi-Fi PR #251.

## Sent upstream

| What | Where | State |
| --- | --- | --- |
| Pixel 7a USB high-speed tuning | https://github.com/derekross/linux-omamobile/pull/429 | Ready for review, signed |
| Slot layout evidence for `devinfo` 3.19 | https://github.com/derekross/omamobile/issues/804#issuecomment-7761924002 | Waiting for the maintainer |
| Pixel 7a install report on CP4A | https://github.com/derekross/omamobile/issues/36#issuecomment-7761924712 | Posted |

## Omamobile on the Pixel 7a, per upstream

Read on 2026-12-14 at omamobile `b101b53`. It moves daily, so recheck before choosing work.

- **No release.** 2026.11.24 covers the Pixel 7 Pro only. A 7a needs a locally built root image and boot images.
- **Install shown to work on at least two other 7a units**, with stock `CP2A.260705.006` and bootloader
  `lynx-17.0-15199429` on both slots. Omamobile goes on slot B and replaces `userdata`; stock stays on slot A.

| Part | State |
| --- | --- |
| Boot, storage, USB/SSH, touch | Work on testers' phones with the published kernel |
| Buttons, charging, torch, haptics | Worked on one tester's 7a; code accepted 2026-12-14 |
| Display | Basic framebuffer only. Real panel driver and GPU in review ([kernel #202](https://github.com/derekross/linux-omamobile/pull/202), after #181) |
| Bluetooth | Scans; pairing untested upstream (ours paired, 2026-12-15) |
| Sleep | Sleeps and wakes, but one tester measured about 500 mA average drain asleep |
| Wi-Fi | Works on local kernels only. Blocked on confining the chip's DMA ([kernel #255](https://github.com/derekross/linux-omamobile/pull/255)) |
| Cameras, fingerprint, GNSS, audio | Worked on one tester's private build; being upstreamed in pieces |
| Modem | Status probes only, no SIM. No calls, texts or data |

The website's matrix ("1 of 22 parts work") lags the notes; [#1442](https://github.com/derekross/omamobile/pull/1442) updates it.

## Candidate work

- Independent confirmation on another 7a of changes merged 2026-12-14.
- Bluetooth: a headset test and an RFCOMM kernel (#1439).
- Sleep drain with the panel driver from kernel #181/#202, which a tester named as the missing measurement.

## Where the local builds live (2026-12-16, nothing pushed)

| What | Where |
| --- | --- |
| Boot image sets, `0-undo` to `5-wifi-pool` | `upstream/work/tonight/`, with `SHA256SUMS` |
| Kernel branches | `upstream/kernel/wt-tonight`: `test/lynx-tonight` (graphics), `test/lynx-wifi` (mic and Wi-Fi sets), `test/lynx-haptics-rom`, `test/lynx-wifi-pool`, `test/lynx-usbc` (parked) |
| Overlays and build settings | `upstream/wt-omamobile-tonight`, local branch `test/lynx-tonight-overlays` |
| Wi-Fi memory research | [WIFI-MEMORY.md](WIFI-MEMORY.md) |

## Interface work without flashing (2026-12-16)

- **Dashboard app** (`scripts/on-phone/dashboard/phone-dashboard`) has three pages: Now (with a one-day battery graph), Setup
  (keyboard, voice typing, look, Bluetooth files, stay awake, previews, start mic/Wi-Fi) and Gestures. Menu > Learn > Gestures opens
  the last one. A local polkit rule lets the person at the phone start only the four units the app needs.
- **Interface previews**: nine open upstream changes run on the phone as `omamobile-shell 0.2.181-1.1` and `omamobile-settings
  0.1.5-1.1` (#887 #582 #553 #1150 #1444 #1059, #1003 #1006 #1007). `phone preview on|off` switches to the official packages and back,
  `phone preview check` shows what merged, `phone preview update` rebuilds. A newer official release outranks `-1.1` by itself.
  Branch `preview/ui` in `upstream/wt-preview` (local only).
- **Checked:** shell tests pass on the laptop, Settings tests pass on the phone, on/off/on switching works and the shell returns.
  **Not checked:** the gestures by finger, and `phone preview update` against a real upstream change.
- **Left out:** #1448 (changes requested), #1152 (conflicts), #1009/#1065 (firewall and NFC pages with a root helper), #630 (changes the PIN).
- **Haptics on the ROM firmware, tested 2026-12-16:** `phone buzz builtin` loaded our `cs40l26-vibra` module, which uses the chip's own ROM (no file loaded), and Logan felt one 200 ms buzz at quarter strength. Dmesg showed no errors and the normal driver came back. This answers the LKML doubt for the 7a (rev A1) with a real test. Still unproven: stronger effects, and the in-tree driver patch (PR candidate).


- **Finger test of the previews, 2026-12-16:** home swipe and swipe-and-hold recents work; edge back probably works; the rest is untried (see `docs/TONIGHT.md`). No test reports posted upstream yet: they wait until more is tried.
- **Flashes 1 and 2 booted, 2026-12-16:** `1-fastboot-fix` booted, the driver loaded by hand, and `phone flash 2-graphics` then reached the bootloader by itself (first hands-off restart). `2-graphics` (`gb2c336a6cf5d`) is running: panthor GPU and the DSI panel are bound, 60 Hz. dmesg shows `cma: Failed to reserve 384 MiB` and a GPU `_opp_set_regulators: no regulator (mali)` error; neither stopped the boot. Not yet checked: 120 Hz (the display driver says it needs the mif clock), and how smooth it feels.
- **Boot splash gap measured, 2026-12-16 (Logan asked for a loading logo like GrapheneOS):** Plymouth is installed with the omarchy theme but runs in text mode (no `splash` on the kernel command line, which our `VENDOR_CMDLINE` for lynx lacks; akita's has `splash plymouth.graphical`). It starts at 3.0 s after kernel start and quits at 4.2 s; Hyprland starts at 8.9 s and the shell is up at about 12 s, so about 8 s show no splash. simpledrm is up from 2.2 s. Untried: `splash quiet` plus keeping Plymouth until the shell draws.
- **Boot splash: parked by Logan (2026-12-16, "not now").** Do it with a later flash, not `3-mic`. **Groq key:** the key from Logan's key file was already the one stored on the phone (mode 0600); it answers HTTP 200 from Groq. 
- **Phone microphone works, 2026-12-16 (kernel `3-mic`, `gd7cca610a381`):** `phone mic on` starts the audio chip and the PipeWire source `alsa_input.platform-sound-aoc.HiFi__Mic__source` appears. Both channels live, room noise about -53 dB. Spoken phrase: Groq 1.6 s and correct; offline base model looped it four times. **Open:** the capture is muffled (a steep drop above 500 Hz, about -15 dB at 700 Hz and -35 dB at 1.5 kHz), which is why the first test clip was unreadable. Unknown whether that is the mic port, a filter in the audio chip's mic path, or Logan's hold on the phone. Next checks: the mixer's mic controls, a recording held near each of the phone's mics, and an offline model bigger than `base`. `phone mic test` now prints each channel's loudness and how speech-like it is.
- **Wi-Fi came up on the Pixel 7a, 2026-12-16 (kernel `4-wifi`, `gd7cca610a381`, first boot of this set).** Order: boot, `modprobe nvmem_max77759`, `phone mic on` (starts the audio chip, which the Wi-Fi power sequencer waits for), `phone wifi on`. dmesg: PCIe PHY PLL and CDR lock, link up on try 1 at Gen2 x1, endpoint `17cb:1103`, `wcn6855 hw2.1`, firmware `WLAN.HSP.2.0.c12-00244` loaded, interface renamed `wlp1s0`. `nmcli` scan lists networks on 2.4 GHz and 5 GHz channels, and Bluetooth `hci0` is present. This is the proof-of-concept build: Wi-Fi memory is not confined from storage (see `docs/WIFI-MEMORY.md`), so it is started by hand and not left on. **Not yet tried:** joining a network, throughput, suspend and resume, `5-wifi-pool` (restricted DMA pool).
- **Wi-Fi carries internet, 2026-12-16 (kernel `4-wifi`, no DMA pool):** joined Logan's 5 GHz network from Quick Settings. Link: 5240 MHz, 80 MHz wide, 2x2 HE, signal -76 dBm (weak, Logan's room), tx 216 and rx 144 Mbit/s. 0 % loss over 4 pings to 1.1.1.1, 30-75 ms. Cloudflare test file: 50 MB down at 3.3 MB/s (26 Mbit/s), 10 MB up at 0.8 MB/s (6.4 Mbit/s). Phone 46 C. No ath11k, SMMU or DMA errors in dmesg. Speeds are signal-limited and are the baseline to match on `5-wifi-pool` in the same spot. The USB route (metric 2000) stayed up beside Wi-Fi (metric 600); Wi-Fi was preferred.
- **`5-wifi-pool` first boot, 2026-12-16 (`g9dc0ae18d344`): Wi-Fi did NOT come up, but the pool works as far as the chip's firmware.** The 40 MiB restricted DMA pool was created and both the PCI device and ath11k took it ("assigned reserved memory node wifi-dma-pool"). MHI powered on, the chip entered SBL, firmware `WLAN.HSP.2.0.c12-00244` reported its version (so the 512 KiB segment change fixed the MHI blocker). Then ath11k failed `failed to setup link desc: -12` and `failed to init DP: -12`, and the firmware crashed (`MHI_CB_EE_RDDM`). Cause (read in `ath11k/dp.c`): the link descriptor banks are `dma_alloc_coherent` chunks up to `DP_LINK_DESC_ALLOC_SIZE_THRESH` 0x200000 (2 MiB, plus alignment) and `IO_TLB_SEGSIZE` 256 allows only 512 KiB at once. **Next try:** `IO_TLB_SEGSIZE` 2048 (4 MiB per allocation) and a 64 MiB pool; the slab bookkeeping grows with the pool, so check memory use. Haptics and the audio chip still work on this kernel. `4-wifi` remains the Wi-Fi kernel for daily use.
- **Next build list started, 2026-12-16:** `docs/NEXT-BUILD.md` holds the Wi-Fi pool fix, the boot logo, 120 Hz and two boot complaints. Nothing is built; Logan wants them gathered first.
- **`6-pool4m` works: Wi-Fi from the restricted DMA pool, 2026-12-16 late (kernel `g8e30c79116fb`).** The 64 MiB pool was created at boot; the PCIe controller, root port, endpoint and `ath11k_pci` all took it. No ath11k, MHI or swiotlb errors (`swiotlb buffer is full`: 0). Pool use is 27546 of 32768 slots (about 54 MiB) from bring-up and does not move: same after disconnect and reconnect (27512 while down) and after five 50 MB downloads. So about 10 MiB is spare. Speed at -77 to -84 dBm: 6.7 to 11.8 MB/s down (54 to 94 Mbit/s), 1.6 MB/s up, 0 % loss, CPU 96 % idle afterwards. One download ran at 88 KB/s while the signal was -84 dBm; the next ran at 10 MB/s, so that was the radio or the server, not the pool. Faster than `4-wifi`'s 26 Mbit/s, but the signal differed, so call it no slower.
- **What this proves:** ath11k runs entirely from a restricted pool on the 7a, which answers derekross's question on linux-omamobile#255, with two changes: the pool referenced from `&pcie_1` (his suggestion) and `IO_TLB_SEGSIZE` 2048 so one allocation can be 4 MiB (MHI's 512 KiB image and the 2 MiB link descriptor banks). **What it does not:** the chip's firmware can still reach other memory, as on the 7 Pro (see `docs/WIFI-MEMORY.md` step 2). **Open for upstream:** `IO_TLB_SEGSIZE` is global and every swiotlb user gets it; a per-pool limit is the likely upstream form. Not yet tried: suspend and resume, hours of use, Bluetooth audio at the same time.
- **Tokalot dropped, 2026-12-16 (Logan: "its not scoped and not something i want to continue").** Deleted from the phone (app, dev build, settings, history, autostart, old `phone-dictate` bridge). Dictation is Omamobile's own voice bar + Voxtype + Groq. The Groq key stays in the login keyring under the attributes `application tokalot service groq`, which `phone-voxtype` reads.

## Orientation 2026-12-18 (checked against GitHub that morning)

- **Kernel:** upstream `omamobile` is at `8f80aa0fb` (kernel-2026.11.24-126). Our test build was on `ec98bdbef` (-117) plus 39 test commits: upstream is 9 commits ahead, none for lynx hardware except a UFS UIC retry fix and the same nvmem reboot commit we carry. A merge of upstream into our test branch had no conflicts (`test/lynx-merge-8f80aa0fb`, set `15-upstream-8f80aa0fb`, built, not flashed). A rebase hit conflicts on every commit that appends to `gs201-lynx.dts`; merge is the way. Most of our 39 are other contributors' open PRs (#251-255, display, WLAN) carried as test commits.
- **Upstream reviews, all by the maintainer 2026-12-18:** #1495 approved (he merges it). #1493 changes requested: label form (done, pushed), blacklist in `omamobile-device-lynx` (done, 0.2.15), M0.3 link (done), and the modem node should live disabled in `gs201-lynx.dts` through a linux-omamobile PR (not done). #1496 asks for lynx cases in `tests/phone-provision`, gnss wording in the extractor's comment and usage, and a "bring-up only" closing hint (not done; rebase once #1495 merges).
- **Power:** corrected 2026-12-18. #867 has a OnePlus 13 at about 80 mA screen-off awake, but that is a different SoC and not a fair comparison. The fair one is the same chip: derekross/omamobile#1210 measured the Pixel 7 Pro (gs201) at 467 to 519 mA screen-off awake (median, ABAB), and our 7a read 462 mA, so it is normal for gs201. The same issue shows `gs201-mif-devfreq` saves about 52 mA awake there; our builds did not include that driver, because the omamobile checkout the builder reads (`upstream/wt-omamobile-tonight`) was 35 commits behind `main` and its config fragment lacked the line; it was merged up on 2026-12-18. Lynx also needs `&mif` enabled (overlay `mif`). Tested 2026-12-18 (set 18): the driver binds, 1352 to 2028 MHz, idles at 1352, no errors; the ABAB power comparison is still to do.

## Orientation 2026-12-22 (checked against GitHub that evening)
**Hardware:** Device B runs the rebased kernel, set 20 (`g2b4ead647c76`), slot B; all `phone test` checks pass. It looked dead because slot B's 3 boot tries ran out (nothing corrupted; `phone tries`, LESSONS.md). Device A is closed.
**Merged upstream since 12-18** (all by Logan): omamobile #1488 #1493 #1495 #1496 #1510, kernel #434 #440. **Open:** kernel #429 (USB tuning).
**Commitments we have made:**
| What | Owed to | State |
|---|---|---|
| Wi-Fi board node, kernel #255, offered to Logan 12-22 by the maintainer; Chris Gray agreed | derekross, #255 | Branch `lynx-wifi-board` built locally. **Not accepted**, by Logan's decision until the phone worked. Needs: his word, his Signed-off-by, two attended 7a boots, and #254's three commits booted alone |
| Evidence comments on #1210 (memory clock), #767 (display crashes), #1457 (USB state in sleep) | their threads | Need the tests in `TONIGHT.md` (9 to 11); nothing posted |
| Slot marking write, #804 | derekross | Waiting for his word; owner-run. Until then use `phone tries` |
| First SIT probe 30 s after ONLINE (suggested on #36) | #36 | Not run |
**New upstream facts:** js-surya (#36) saw 7a resets in s2idle with Wi-Fi up when ath11k fails to power up in resume (3 in a few dozen sleeps; ath11k unbound: 20 of 20 clean). Our 13 of 13 is a smaller sample, so a long soak is the most useful Wi-Fi evidence we can add. Newer packages exist upstream (`omamobile-device-lynx` 0.2.17, `modem-sit` 0.3.59, sitd waits for CP ONLINE in #1540); the phone has 0.2.13 and 0.3.56. The display and GPU path we carry is cx3301J's kernel #202; the EINT19 fix is FlorencioJP's #412.
**Goals (six, GOALS.md):** 1 install: done. 2 usable: Wi-Fi, audio, Bluetooth, vibration, fingerprint stack to enrollment, modem to SIM status; Android apps run, sign-in untested; no data yet (eSIM). 3 repo and skill: done and kept current. 4 contribute: seven merged. 5 frameworks: port screening and replay merged (ChatGPT branches, OnePlus 15 offline). 6 research hub: this repo.
**Needs Logan physically:** fingerprint enroll, an eSIM activation string, GPS outdoors, Authenticator sign-in.
