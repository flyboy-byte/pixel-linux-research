# Working plan

Status: 2026-12-25. Rewritten that day; the detail behind every P number is in [PLAN-HISTORY.md](PLAN-HISTORY.md).

**Aim:** the phone's main functions work and can be switched on and off in one app, Android apps keep improving, packages and kernel stay current, and what works well goes upstream.

**Safety gate, before and after every update, kernel or upstream test:** `phone test` must be no worse. USB never breaks (`scripts/build-set` refuses a kernel without it). Anything worse: put the old package or kernel back first, then look. Slot B and `userdata` only.

## Scoreboard (2026-12-25)
Logan asked for goals with numbers that move both this phone and upstream, and for less spending per result. The goals and targets are **PROPOSED (Claude)**.

| # | Goal | Counted as | Now | Target |
|---|---|---|---|---|
| G1 | Our call fixes reach upstream | fixes in `phone-fixes` with no PR or issue upstream | **1** (earpiece allowed: needs upstream's sound checklist, two steps by ear). Offered 2026-12-25: fingerprint while ringing, volume keys | 0 |
| G2 | Wi-Fi on a 7a with nothing built by hand | the maintainer's four steps (Track A) | 1 of 4 done; 2 and 3 wait on upstream | **Step 4 is up as a draft 2026-12-25:** omamobile [#1643](https://github.com/omamobile/omamobile/pull/1643), with its firmware tool ready for review as [#1642](https://github.com/omamobile/omamobile/pull/1642) |
| G3 | The main switches just work | Wi-Fi, Bluetooth, mobile data, sound, microphone: off and on, 20 times each on the phone, by script | **Done 2026-12-25: 20 of 20 for each** (`phone-switchtest 20`). Slowest: Wi-Fi 12.9 s until online, the others under 1.5 s | 20 of 20 for each |
| G4 | Android apps good enough to show | lines of ATL-READY that pass | 4 of 8 (line 7, one installable package, passed 2026-12-25) | 5 of 8: next is the comparison with Waydroid (line 5) |

To spend less: one goal at a time, in this order; ATL gets only what G4 needs; one test hour per finished build, not per fix; a report when a goal's number moves.

## Where the 7a stands

| Works | Works, but by hand or with a gap | Open |
|---|---|---|
| USB, Wi-Fi, Bluetooth audio, speakers, microphone, fingerprint, mobile data with its limits, the controls page | Calls both ways, Speaker button, volume keys in a call, screen off at the ear, sleep with cellular on, 11 Android apps | A day on battery, a clean install, ATL as a package |

## Rule for new work (Logan, 2026-12-25)
Small items (a couple of tests, about 10 minutes) are done on the spot. Everything bigger goes in this plan and on the directions page first. All finished work that upstream lacks gets a pull request.

**Offered 2026-12-25:** 4 waiting on main, plus #1642 and #1643; 3 on the kernel. The Contacts page fix is up in the phone app as [omaphone #12](https://github.com/omamobile/omaphone/pull/12), checked on the 7a with and without it. **Finished, waits for Logan:** the ATL dialog fix, the earpiece (two sounds by ear).

**Bigger items, not started:** earpiece on the 7a (sound checklist, two steps by ear); ATL against Waydroid; the ear sensor; running other people's untested fixes on the 7a, the direction proposed on the page.

## 1. Can be done without Logan, in this order

| # | Item | Done when | State |
|---|---|---|---|
| H1 | ATL: does what worked still work with the newest build? | `atl/baseline.sh` 11 of 11, twice in a row, on the 7a | **Done** 2026-12-25: 11 of 11 twice for the newest build, `731747a` |
| H2 | ATL: does it stay up? | one hour of switching between apps; a crash closes only that app | **Done** 2026-12-25: four hours, three without a crash. The newest is without placeholders (`bd99376`): 978 switches, no crash. Clock's growth is explained and fixed: no closed dialog was ever freed. The 11-app baseline passes twice on the 7a with `f9008d5` |
| H3 | ATL: is it better than Waydroid at something? | start time, memory and idle processor use, same phone, same apps | not measured |
| H4 | ATL: cut our one patch into pieces that each say what they fix | builds from the pieces with the same result | 38 of our changes apply alone to upstream's code; 28 of the 31 small ones also compile alone (list: ATL-SPLIT.md on `atl/probe`). Next: one run each with a real app. The patch builds without our placeholder generator now |
| H5 | ATL: one package that installs, opens an APK file and removes cleanly | done on the 7a, Waydroid untouched | **Works on the 7a** 2026-12-25: two packages, 53 MB plus WebKit instead of a second 3.2 GB system; installed, restarted, removed and put back cleanly; Waydroid untouched. It is built without our placeholder generator since then, so nothing of Google's SDK is in it. Left before anyone else gets it: a licence check |
| H6 | Package the call fixes: earpiece allowed, Speaker button, volume keys, fingerprint held while ringing, screen off at the ear | they survive a package update and a restart | **Done** 2026-12-25: `phone-fixes` survived a package update and a restart; `phone test` all good after both |
| H7 | Tune the ear sensor | a passing hand doesn't switch the screen off | Prototype improved: screen off only after 0.4 s near, and not while a finger is on the screen. Logan saw some false switching on 2026-12-24 |
| H8 | The two unexplained call bugs: calls hung up by the phone itself after 14 s and 8 s; the lock screen that stopped drawing once | cause found, or seen again with a recorder running | not seen since |
| H9 | Weekly: upstream's packages and kernel | gate no worse | kernel base 2026-12-23 |

## 2. Needs Logan

| # | Item | What it takes |
|---|---|---|
| L1 | Sleep with cellular on: 20 in a row, then longer (P8) | being near the phone: if one doesn't wake, somebody holds Power for 30 s. 12 of 12 woke on 2026-12-24 |
| L2 | A day of normal use on battery (P8) | later, by Logan's choice |
| L3 | One call after H6: Mute, how clear the 7a sounds, the ear sensor | a few minutes |
| L4 | ATL: five apps by hand (its line 3) | touch, keyboard, Back, scrolling, sound |
| L5 | Text out, GPS outdoors, Authenticator sign-in, a walk through the house on Wi-Fi | in person |
| L6 | Anything first in a new project (ATL, Quickshell, Omarchy), kernel sign-offs, script pushes | a yes |

## 3. Waiting on upstream

| Item | Where |
|---|---|
| Wi-Fi: board node, sleep fix, memory limit (tracks A and B below) | linux-omamobile [#473](https://github.com/omamobile/linux-omamobile/pull/473), [#474](https://github.com/omamobile/linux-omamobile/pull/474), #254, #255 |
| Our settings in upstream's app (P11): Services page, data limit | omamobile [#1618](https://github.com/omamobile/omamobile/pull/1618), [#1617](https://github.com/omamobile/omamobile/issues/1617) |
| Modem starts by itself on the 7a | omamobile [#1615](https://github.com/omamobile/omamobile/pull/1615) |
| Fixes we run by hand until merged; a package update can undo them | #1264 (clean modem stop), #1458 (modem hears that the screen is off), #1276 and #1338 (speakerphone), #864 (modem settings capture) |
| `libdisplay-info` and `mpv` held back | #1611 |

## Done
P0 safety gate, P1 controls page, P2 old Start buttons, P3 Wi-Fi after the update, P4 Bluetooth audio, P5 package update, P6 sound and microphone, P9 kernel base, P10 Android apps (closed at 11 of 25), P13 fingerprint. P14, the home screen crash, has a fix installed that the original error hasn't proven yet.

---

# Plan: Wi-Fi on the Pixel 7a

Status: 2026-12-24. This is the one current page and checklist; tick items here. Device B has set `32-wifi-keep` (`7.3.0-rc6-omamobile-push1-g0143943b812e`), which is set `31-wifi-recovery` plus the fix of S9. Set 31 is set `28-wifi-all` (the board node, the per-pool limit and the resume retry on upstream's `omamobile` of 2026-12-23), one line that stops a sleep hang, and the Wi-Fi recovery fixes of S6. Background and history: [STATUS.md](STATUS.md). Older test results: [TESTS.md](TESTS.md).

## The goal (Logan, 2026-12-23)
Daily driving this phone is no longer the aim. The aim is to move the project forward and own a part of it: **Wi-Fi on the Pixel 7a**. The maintainer (derekross) set the target on kernel #255: someone installs Omamobile, picks a network, is online, still online after a sleep, with nothing built by hand, and Linux gives the Wi-Fi chip buffers only from a pool of its own. (He first wrote that the chip "can reach only the memory we give it" and corrected that on #473 on 2026-12-24: the pool keeps driver bugs away from other memory; the chip's firmware can still reach it.) There is no formal maintainer title for the 7a upstream (a CODEOWNERS file exists since 2026-12, without an entry for `lynx`); the role is earned by delivering these.

Upstream moved to `github.com/omamobile/` (was `derekross/`).

## Track A: the maintainer's four steps
| # | Step | State | Done when |
|---|---|---|---|
| A1 | Boot #254's three commits alone on a 7a, on today's `omamobile`; report on #254, link on #255 | **DONE 2026-12-23.** Booted on `omamobile` `29616956e`, [reported on #254](https://github.com/omamobile/linux-omamobile/pull/254#issuecomment-8015145009). Next is the maintainer's Pixel 7 Pro run. #251 and #252 waited for the same thing and are reported too | It boots, USB and modem-link unchanged, reported |
| A2 | The board node (#255), per the maintainer's list | **Both boots PASS 2026-12-23** (`23-board-plain`, `24-board-bench`), exactly as the maintainer predicted. Branch `lynx-wifi-board-v2` on today's base; PR [#473](https://github.com/omamobile/linux-omamobile/pull/473) open since 2026-12-23, waits for #254 | Plain boot: PCIe off, nothing reserved, Bluetooth as before. Bench boot: pool assigned to `ath11k_pci` (it is expected to stop at the allocation limit). Then Logan's Signed-off-by, push, new PR pointing at #255 |
| A3 | The memory limit: a confined pool gives 256 KiB per allocation, ath11k needs up to 2 MiB | **Prototype WORKS 2026-12-23** (set `25-wifi-poollimit`): Wi-Fi online from the pool, global limit unchanged, 20 of 20 downloads at 39 to 162 Mbit/s, 10 of 10 sleeps of 30 s, 27512 of 32768 slots used. The shape is proposed to the maintainer on #255 (a property on the pool node); no PR before the answer. **Repeated 2026-12-24 with everything in one kernel** (set `28-wifi-all`): 20 of 20 reconnects, 77 of 77 downloads in 10 min with Bluetooth on (3 to 87 Mbit/s), 20 of 20 sleeps of 30 s, peak 27577 of 32768 slots, no driver errors | Wi-Fi works from the pool with the global limit unchanged; design agreed with the maintainer before any PR |
| A4 | Turn it on: our start script in the 7a package, longer sleeps, a day on battery | **Package written and running on the 7a 2026-12-24** (local branch `lynx-wifi-package`, no PR yet): the Pixel 7's audio-chip start, a Wi-Fi start with its own guard, and `tools/extract-vendor-firmware -d lynx` taking the files from the stock image. 10 of 10 restarts came up online with speakers and Bluetooth. The PR waits on A2, A3 and #251 to #253. Settled 2026-12-23: the package needs all four Wi-Fi files from stock, `linux-firmware`'s crash on the 7a's board file ([RADIOS.md](RADIOS.md)) | Online after a plain boot with nothing by hand |

### A3 design notes (for the conversation with the maintainer)
- Today `IO_TLB_SEGSIZE` (128 slots of 2 KiB) is one global number. Our test builds raised it to 2048 for every pool on every phone; that is not mergeable.
- Prototype: `segsize` becomes a field of the pool; restricted pools may ask for more through a device-tree property (`max-contiguous-size`); everything else keeps 128.
- Open questions: a device-tree property for a software limit may be refused by the DT maintainers (alternative: derive it from the pool size); it changes core DMA code, so it may belong on the mainline list; search cost grows with segment size, so measure throughput.
- Ruled out 2026-12-23: confining Wi-Fi with the `pcie_1` System MMU instead. `pcie-gs201-sysmmu.c` upstream records that the PCIe and UFS masters share VID 0, so it cannot fence Wi-Fi without also fencing storage.
- Smaller ath11k requests alone don't work: the link descriptor banks are capped at 8, so shrinking each bank cannot hold the total.

## Track B: the other gates upstream lists as unproven (`device/lynx/AOC-WIFI-PLAN.md`)
| # | Test | Command | Pass | State |
|---|---|---|---|---|
| B1 | Reconnect | `phone test wifi reconnect 20` | 20 of 20, no new driver errors | **PASS on set 20, 2026-12-23**: 20 of 20, back online in 0 to 5 s, 0 new driver errors |
| B2 | Repeated cold starts | `phone test wifi boots 10` | 10 of 10 | **PASS on set 20, 2026-12-23**: 10 of 10, kernel `7.3.0-rc6-omamobile-push1-g2b4ead647c76` |
| B3 | Sustained traffic with Bluetooth on | `phone test wifi traffic 30` | every download complete, no errors | **PASS on set 20, 2026-12-23**: 30 min from the laptop, 373 of 373 downloads, 0 new driver errors, 12 to 125 Mbit/s |
| B4 | Suspend and resume | `phone test sleep 50 60`, then `phone test sleep result` | 50 of 50. Another 7a saw 3 resets in a few dozen sleeps (js-surya, #36) | **PASS 2026-12-23** with the patched drivers (S4) |
| B5 | Sleep on battery, cable out | needs a person | no reset | not run |
| B6 | Bluetooth audio while Wi-Fi transfers | needs earbuds | no dropouts | **PASS by ear 2026-12-23**, set 20: YouTube in Chromium over Wi-Fi to Bluetooth headphones, "solid" (Logan). Short, not timed. The log has two A2DP links ending unexpectedly that evening, while a test was cycling Wi-Fi and sleep; cause not checked |

Run B1 to B4 on set 20 first (the working stack), then on set 25. Post results with `uname -r` and package versions.

### B4: why a wake can kill the phone, and the fix (2026-12-23)
What js-surya's report (#36) and the source of our running kernel say:
- In sleep, ath11k switches the Wi-Fi chip off; on wake it loads the firmware again. If that load fails, `ath11k_core_resume_default()` still waits up to 20 s for a restart that cannot come, and it never tries again. On js-surya's phone the last kernel line is in that wait, then a watchdog reset.
- On our phone nothing uses the hardware watchdog, so a real hang would stay dark until someone holds the buttons.

| # | Step | Done when | State |
|---|---|---|---|
| S1 | Turn on the hardware watchdog (systemd) and prove it brings a hung phone back to Linux | one forced hang, back by itself | **DONE 2026-12-23**: watchdog left unfed, phone back by itself in 65 s. `RuntimeWatchdogSec=30` is now on |
| S2 | Driver fix: power-cycle the chip and retry, 3 tries in all; if it still fails, don't wait | branch `lynx-ath11k-resume` (mhi and ath11k, 10 files) | **Running on the 7a** since 2026-12-23 (includes a test-only fail switch, off by default) |
| S3 | Force the failure once, then three times in one wake | once: Wi-Fi back; three times: phone awake, Wi-Fi off, no hang | **PASS 2026-12-23**: one forced failure, Wi-Fi back after 4 s; three, phone woke with Wi-Fi off and did not hang |
| S4 | The sleep test, 50 of 60 s, crash log kept | 50 of 50 | **PASS 2026-12-23**: 50 of 50 on the cable, set 20 + patched drivers, 0 real failed starts, so the fix was not exercised by a natural failure |
| S9 | The pool full on the last of the three tries, then a normal sleep; and the same sleeps with the retry taken out | no crash, Wi-Fi back once there is room; the second tells whether the retry is still needed | Asked by the maintainer on #474, 2026-12-24. **First half PASS 2026-12-24** on set 34 (pool filled to the last 4 KiB, all three tries fail): the phone wakes, and Wi-Fi is back 5 s after the next ordinary sleep; set 32 hung here. **Second half PASS 2026-12-24** on set 35 with one try only: 3 of 3 ordinary sleeps and 3 of 3 with every free 512 KiB piece of the pool held. So keeping the buffers is what fixes it; the retry is a safety net |
| S6 | A normal sleep after a wake with three failures (asked by a reviewer on #474) | Wi-Fi back on the next wake | **FAILED, then FIXED 2026-12-24.** Before: Wi-Fi stayed off, that wake took 22 s, the driver hit a NULL pointer and the phone reset. Cause: `ath11k_pcic_ce_irqs_disable()` switches the interrupts off a second time and the next start switches them on once. After the fix: 8 of 8 cases as wanted, Wi-Fi back in 5 to 6 s after one or two failed wakes, then 10 of 10 ordinary sleeps. A failure slower than 5 s is no longer retried. Local branch `ath11k-resume-v4` (four commits); waits for Logan's sign-off |
| S7 | Long sleeps | 12 of 12 | **PASS 2026-12-24**: 12 of 12 sleeps of 15 min on set 30, on the cable. 6 of 6 of 4 min on set 31, then the next wake failed: S9 |
| S8 | Restart the chip twice in a row while awake (a forced crash, then another) | Wi-Fi back both times | **FAILS, cause unknown.** After a first restart that fails, asking for the second one resets the phone, with no kernel trace even with `panic_on_oops=0`. A fix for the driver's ring table did not change it, so that fix is unproven and stays out of the PR (branch `ath11k-ring-table-unproven`). **Repeated on set 35, still resets the phone, 2026-12-24.** With markers in the driver: it dies within moments of the first restart being failed by the test, while the second one is still waiting its turn, so "asking for the second one" was the wrong reading. The test fails a restart whose firmware is in fact running, and the driver then frees memory that firmware still uses (read from the code, not proven to be the cause). Parked: only reached by forcing it; never seen in normal use |
| S9 | Wi-Fi gone after an ordinary wake, nothing forced (2026-12-24 08:41 on the phone's clock, set 31) | Cause found, and the same test fails without the fix and passes with it | **CAUSE FOUND AND FIXED 2026-12-24.** For sleep the driver gives back 21 pieces of 512 KiB (firmware, crash dump, first boot stage) and asks for them again on waking, while the receive buffers still fill the 64 MiB pool. The firmware needed 11 pieces and 9 were left, so all three retries had to fail; nothing was printed. Fix: keep those buffers through sleep. With pieces of the pool held during sleep: without the fix Wi-Fi was lost at 16 held, with it Wi-Fi came back with every free piece held. 15 of 15 short sleeps after downloads with the fix, 6 of 6 without it, so a natural failure is rare. The first report on #36 has the same signs: -110 after half a second instead of 20 s, and nothing in between. **Still open:** with the pool filled down to the last 4 KiB the phone hung in the wake and needed the buttons; read from the code, the driver cleans up a structure that was never made. A second path with the same fault, on the next sleep, was found by reading the code. Both guarded in set `34-wifi-guard`, and that wake now passes (sets 34 and 35). **A driver reload after a failed wake: locked the phone up on set 34, FIXED 2026-12-24.** Found with a test driver that prints before each step: `mhi_remove()` resets the channel in a device context that is gone, with a lock held, a third path with the same fault that the guards had missed. With the check moved into `mhi_reset_chan()` and `mhi_deinit_chan_ctxt()` the same test unloads cleanly and Wi-Fi is back after 5 to 7 s (one run with the test driver, one with the normal driver of set 35; set `36-wifi-unload`, the same kernel with modem, GPS and fingerprint included, is now on the phone). Ordinary sleeps on set 34: 4 of 4. Branch `ath11k-resume-v5`, seven commits, signed off and pushed to #474 on 2026-12-24 |
| S5 | Send the fix to linux-omamobile, tell js-surya | Logan's sign-off | js-surya has the branch `test/ath11k-resume-retry` and two questions (#36, 2026-12-23). PR [#474](https://github.com/omamobile/linux-omamobile/pull/474) open since 2026-12-23. The bug is in mainline too, so linux-wireless is the next stop Maintainer on 2026-12-24: put the fixes that stand alone first, test a pool that is full on the last try followed by a normal sleep, sleeps on a Galaxy S20 FE before the merge, later the mainline lists. Reordered as asked (`ath11k-resume-v5`), signed off by Logan, pushed with the test results 2026-12-24; waits for the maintainer |

Both drivers are modules, so `scripts/wifi-drivers` swaps them without flashing.

### After sleep works, in this order
1. A1 (#254 test) and A2 (board node): first the promised report, then our PR.
2. A3, the memory limit: talk to the maintainer before any code.
3. Range and roaming: signal and speed in other rooms, 2.4 and 5 GHz, router restart, airplane mode, wrong password. Nothing measured yet.
4. Power: what Wi-Fi costs idle, with power save on and off.
5. A4: Wi-Fi in the 7a package, online after a plain install.

## Track C: stay current without breaking the phone
| # | Item | Now → upstream (2026-12-23) | Note |
|---|---|---|---|
| C1 | Record the installed package list and keep the old packages for rollback | | do this first |
| C2 | `omamobile-device-lynx` | 0.2.13 → 0.2.16 | read its changes first (boot marking, start units) |
| C3 | `omamobile-shell`, `-omarchy`, `-settings`, `-audio` | 0.2.181 → 0.2.185, 0.1.62 → 0.1.66, 0.1.5 → 0.1.8, ? → 0.5.23 | |
| C4 | `omamobile-modem-sit` | 0.3.56 → 0.3.57 | run `phone sim slot off` first |
| C5 | Rebase kernel branches on today's `omamobile` weekly | last: 2026-12-22 | `scripts/build-set` refuses a tree without the USB and reboot-reason commits |
After each update: `phone test`, then B1. Anything worse: put the old package back and write it here.

## Track D: other upstream items (only when A and B wait on someone)
- #429 (our USB tuning): open, waiting.
- #804 (slot marking): waits for the maintainer; use `phone tries` meanwhile.
- #1210, #767, #1457: comments wait on measurements (PDF section 7).

## Needs Logan in person (later)
1. ~~One call from the 7a: can the other side hear it?~~ Yes (reported 2026-12-25)
2. A text message in and one out.
3. ~~Fingerprint enroll~~ (works, 2026-12-24), GPS outdoors, Authenticator sign-in.
4. Range and roaming: a walk through the house with Wi-Fi on.

## Found and fixed 2026-12-24
| What | State |
|---|---|
| A sleep in the seconds between login and the desktop's start hangs for good, and a normal restart hangs behind it. The kernel switches consoles before sleep and nobody answers yet (`vt_waitactive`) | Fixed by `.vt_switch_fbdev_only = true` in `gs201_lynx_decon_data`: 3 of 3 hung without it, 1 of 1 slept with it, then 10 of 10 ordinary sleeps. Suggested on [#202](https://github.com/omamobile/linux-omamobile/pull/202#issuecomment-8028490533), where that table lives |
| The desktop (Hyprland) died and came back in its recovery mode, seen three times (2026-12-18 to 2026-12-24) | **Cause proven 2026-12-24.** Hyprland 0.57.0 asks for realtime scheduling, and that comes with a limit of 200 ms of CPU time between two waits; past it the kernel kills it. Six screenshots at once at the lowest CPU speed killed it 2 of 2 times; without realtime 7 rounds were fine. Upstream dropped realtime in 0.57.2. A small service on this phone switches it off for now; the package change (0.57.0-3.8, built with `NO_RTKIT`) is written, not built |
| Speakers missing after a restart: with the microphones' service and the speaker service both enabled, systemd drops the speaker service without a log line | Fixed by moving one `Conflicts=` line to the speaker service; 10 of 10 restarts with both still enabled. [#1571](https://github.com/omamobile/omamobile/pull/1571) merged 2026-12-24 |
| Phone app: the Contacts page is taller than the space above the on-screen keyboard | Seen on the 7a: 502 px free, the page needs 712, so the tab bar is hidden. Small fix, checked with screenshots on the laptop at the 7a's size (360 px wide). **Sent 2026-12-25:** [omaphone #12](https://github.com/omamobile/omaphone/pull/12), confirmed on the 7a |
| A restart loop without `fastboot --set-active=b` ends in stock recovery after 3 boots | Happened again 2026-12-24. Use `phone test wifi boots N`, which reselects slot B each time |

## Connections page and data limit (Logan, 2026-12-24)

Asked for: connectivity settings like Android's, with states, a working mobile data speed limit, and services that start again after a failure.

- [x] One page (Setup > Connections): Wi-Fi, Bluetooth and mobile data switches, data used this month, speed limit, monthly amount, and each service behind them with its state. Tested by touch on the 7a.
- [x] Bluetooth and the Wi-Fi sign-in service start again after a crash (both killed on purpose; Wi-Fi was connected again after 11 s). A service that stays down turns red with a Restart button. The modem's services can't start twice on one boot, so theirs says Restart phone.
- [x] The speed limit works on real mobile data by dropping packets. What is dropped on arrival was already sent, so it can still count against the plan.
- [x] The speed limit now makes packets wait (CAKE, IFB and matchall, set `37-shaping`, on the phone). For one 300 kB download on real mobile data 4 packets were dropped on arrival instead of 85, with CAKE told to be patient (`rtt 1000ms`); its default dropped 64.
- [x] The monthly amount: data went off 12 s after it was used up, doesn't start again, and the page says why.
- [ ] Untested: the Restart phone button.
- [ ] Offer it upstream: compare with the open settings work there first (#1429 eSIM page, #1109 mobile network card).

## Android apps (ATL), 2026-12-24
Runs on the 7a by touch: the official YouTube app (search and video), NewPipe, DragTree and our test apps. Details, fixes and what is still missing: branch `atl/probe`, `docs/ATL.md`.

## Rules that keep the phone reachable
1. Every kernel carries the USB tuning and the reboot-reason commit (enforced by `scripts/build-set`).
2. Slot B only; stock stays on slot A; `phone tries` before long unattended stretches.
3. Known-good sets: `32-wifi-keep` (current), `31-wifi-recovery`, `30-no-vt-switch`, `28-wifi-all` and `20-rebased` (fallbacks). Not `29-no-vt-switch`: its change is in the wrong table and does nothing: `phone flash SET`.

## Longer term (does not change the steps or order above)
From an outside review by Codex, relayed by Logan on 2026-12-23 and checked against our notes and the phone.

| # | Question | Where it stands | What would settle it |
|---|---|---|---|
| L1 | Does Linux give the Wi-Fi chip memory only from its pool? | Wi-Fi runs from the pool (A3) | Enough for A3 |
| L2 | Does the **hardware** stop the chip from reaching anything else? | **Open: no.** The pool only limits what Linux hands out. MEASURED 2026-12-23: neither the chip nor its PCIe port has an IOMMU group. Wi-Fi and storage share one bus ID, so the guard can't tell them apart (DOCUMENTED on the 7 Pro, INFERRED here) | Point the chip at an address outside its pool; the hardware blocks it, logs a fault, and that memory is unchanged. Needs a guard first: [WIFI-MEMORY.md](WIFI-MEMORY.md) step 2 is a proposal that narrows the reach without fully fencing it |
| L3 | Does Wi-Fi work on a clean install? | Not tested. Today it needs our local kernel branches, patched drivers, start scripts and files from the phone's stock image | A fresh install with nothing added by hand, then a second person repeating it |

The pool does not limit what the chip itself can reach. Only an IOMMU could, and L2 is about that.
