# Wi-Fi, then the radios we don't have yet

Status: 2026-12-17. Replace this page as things change. Tags: MEASURED (we ran it on the 7a), DOCUMENTED (upstream's own files),
REPORTED (someone else's note, not run by us), UNKNOWN.

## Wi-Fi: already as fast as the laptop
- MEASURED, same 5 GHz network (channel 48, 80 MHz), same internet download from the phone and the laptop one after the other:
  both about 95-100 Mbit/s. The internet line is the limit, not the radio. Upload about 8 against 10. Ping 28 ms against 26 ms.
- MEASURED: signal -74 dBm on the phone, -70 on the laptop in the same spot. Phone sends at 144 Mbit/s (HE-MCS 1), the laptop at 432.
  A weak signal, not a driver fault. Better antennas aren't ours to fix.
- MEASURED: power save on adds about 7 ms to ping and saves "a fraction of a watt" (upstream's words). Upstream keeps it off on purpose
  (`wifi.powersave = 2` in its NetworkManager file). We keep it off too.
- Open: the radio's board file is the generic one (`board_id 0xff`, built by `board.py`); a 7a-specific one could change transmit power.
  6 GHz is listed by the chip but we never joined one. Both UNKNOWN until tested next to a stronger access point.
- Worth doing next: a same-spot test next to the router (does -74 hide a limit?), and 6 GHz if the router has it.

## What upstream already has (DOCUMENTED, checked 2026-12-17, upstream main `eb8e5c6a`)
The Pixel 7 Pro (`cheetah`) is the reference, and its modem is the same Samsung family as the 7a's (bootloader string `g5300q`).
| Function | Upstream state on the 7 Pro | Where to read |
|---|---|---|
| Calls, texts, mobile data | works on a Verizon SIM (VoLTE, SMS, data behind Wi-Fi), on by default | `device/cheetah/MODEM-PLAN.md`, `MODEM-CLIENT.md`, packages `omamobile-modem`, `omamobile-modem-sit` |
| GPS | works: first outdoor fix 2026-10-13, through Google's GNSS stack in a chroot behind GeoClue | `GNSS-PLAN.md`, package `omamobile-gnss` |
| Fingerprint, camera, sensors, NFC | have plans and packages | `FINGERPRINT-PLAN.md`, `CAMERA-PLAN.md`, `omamobile-sensors` |

How it fits together: the phone's modem runs Google's own modem firmware, started by stock helper programs (`cbd`, `rfsd`) inside a
RAM-only chroot made from the owner's own factory image; a Python program talks to it, and ModemManager shows it to the desktop.
The modem's saved settings partitions (`efs`, `persist`, `modem_a/b` and others) are never written from Linux.

## The 7a: what exists (REPORTED, FlorencioJP's lab branch, in French, not run by us)
His branch has parts for modem, GPS, NFC, sensors and camera on a 7a, built as out-of-tree modules and device-tree add-ons. His table
shows GPU, buttons, torch, battery, USB, charging, vibration and 39 sensor entries checked on his phone; modem, GPS, NFC and camera
are not in that table. So: the pieces are started, none is proven.

## Modem on the 7a, no SIM: where we are (2026-12-17)
Same modem chip (Samsung S5300) and same control pins as the 7 Pro (MEASURED: pins and reserved memory match upstream's M0 expectations).
Logan won't buy a SIM, so this stays SIM-less: the aim is a modem that boots and answers, not calls.
| Upstream stage | What it does | 7a result |
|---|---|---|
| M0.1 partitions unchanged | six radio partitions against the backup | **Pass** (all six identical to the 12-15 backup; none mounted) |
| M0.2 memory map | reserved regions at e8000000, ea400000, f6200000 | **Pass** (same addresses) |
| M0.3 modem pins | control lines idle as inputs | **Pass** (gpa0-2/3, gpa8-2/3/4 all inputs, data 0) |
| M0.4 HSI1 pins | needs an overlay and a reboot | Overlay `modem-link-test` (upstream's, unchanged) flashed as set `10-modem-link`; pin controller status okay |
| M2.0 bind, read-only | `pcie-gs201-cp` binds the modem's PCIe controller; nothing is driven | **Pass (2026-12-17, kernel `7.3.0-rc6-omamobile-push1-gf5f293f59a1e`, set `10-modem-link`):** "modem PCIe ch0 bring-up: 2 lanes, steps disabled (allow_hw=0)"; PMU 0x3ec0 bit 0 = 0 (PHY isolated); PERST# asserted; faults 0; no link state read |
| M2.1 modem power only | drives the modem's power pins, no PCIe, no firmware (`allow_hw=1`) | **Pass (2026-12-17, same kernel, set `11-modem-lines`).** First try returned ENODEV (-19): the 7a's device tree has no `modem` node under the PCIe link, so the link driver did not own the lines. Added it with a small overlay (the 7 Pro's eleven pins; same SoC; phandles for the four banks read from the 7a's DTB; memory-region left out, CPIF will need it). Then `cp_on`: ap2cp-pda-active, pwr-on, nreset, cp-wrst, pm-wrst went 1 as expected, **cp2ap-wakeup went 1 (the modem answered)**, the other cp2ap lines stayed 0, no faults, phone stayed up for 10 s; `cp_off` + `pda_off` put every line back to 0. Evidence: MEASURED (the status lines and the kernel log; raw log kept in private/logs) |
| M2.2 link at Gen1 | first controller reads after isolation is released | **Pass on try 1 (2026-12-17, same kernel, set `11-modem-lines`, no SIM, no firmware):** PHY "PLL lock 1, CDR lock 1"; DBI ID 0xa5a5144d (Samsung 144d, device a5a5, the modem's boot ROM); "link up: Gen1 x1 (target Gen1), try 1"; LTSSM 0x11 (L0); faults 0; phone stayed up. `link_down`, `cp_off`, `pda_off` returned everything to isolated and 0. M2.3 (secure ATU through an SMC) not run. MEASURED |
| M2.3 secure ATU + endpoint ID | EL3 sets up the outbound windows (SMC), then the endpoint's ID is read | **Pass (2026-12-17):** "secure ATU SMC: 0x0", "endpoint 144d:a5a5 class 000000", faults 0. MEASURED |
| M2.4 everything off | link down, modem off, PHY isolated again | **Pass:** all eleven lines 0, PMU 0x3ec0 bit 0 = 0, PERST# asserted. The 7 Pro had left the PHY un-isolated here (fixed upstream in `c22dc53b3`); the 7a's kernel has that fix. MEASURED |
| M3 memory scope | CPIF needs the modem node's `memory-region` (IPC 8 MB at 0xea400000, MSI 4 KB at 0xf6200000, packets 32 MB at 0xe8000000) | Overlay `modem-memory` written and applied offline: the node resolves to the right three regions in the 7 Pro's order, using local labels (the base DTB has no phandles for the two cp-rmem nodes and no `__symbols__`). Sizes cover cp-shmem's regions (pktproc 0x1c00000 + pktproc-ul 0x400000 = 32 MB). Not flashed; M3 also needs the `cp-shmem` and `cpif` nodes (upstream `modem-cpif-test`, untested on lynx). INFERRED |
| M3.3-B bind CPIF (no firmware, no modem power) | the modem driver (CPIF) probes: shared memory maps three regions, 52 devices are created, the lines stay low | **Pass (2026-12-17, same kernel, set `12-modem-cpif`: modem-lines + modem-memory + upstream's `modem-cpif-test` unchanged; modules blacklisted first, as upstream's conf):** `pcie-gs201-cp` loads with allow_hw=0 and "modem lines left to the modem driver"; `shm_ipc` maps rmem 0 (0xea400000, 8 MB), rmem 1 (0xf6200000, 4 KB), rmem 2 (0xe8000000, 32 MB) and the four regions; `cpif` probe ends "cpif_probe: done"; `/dev/umts_boot0, ipc0, ipc1, rfs0` and 8 more exist, 30 rmnet; 0 cp2ap interrupts; all AP2CP lines out lo, CP2AP lines in lo, still the same after 60 s; link status unchanged (PMU 0x0, state all 0); `cpif` shows [permanent]; no oops, no UFS error handler. The modem was never powered. MEASURED |
| M3.4 prep (2026-12-17) | everything `omamobile-modem` needs, staged by hand because `phone-provision` knows only the 7 Pro and 6 Pro | **Staged, not started.** (1) Closed tree from the 7a's own factory image with upstream's `tools/extract-vendor-chroot -p modem`, after adding `-d lynx` (one-line change, local branch): 1339 files incl. `cbd` and `rfsd`; kept in gitignored `private/`, never committed. (2) `omamobile-modem` 0.1.29 and `omamobile-gnss` 0.2.12 from the phone's repo, installed with `--assume-installed omamobile-modem-policy` so the 7 Pro's device package is not pulled onto this phone (the policy is only a `provides`; the sleep policy script ships in `omamobile-modem` and keeps the sleep block for an unverified device). (3) `/etc/omamobile/modem-nv.sha256`: six lines from the 12-15 radio backup. (4) Per-phone `props.conf` (mode 600): `ro.hardware=lynx` plus this phone's board id read from its own bootconfig (not recorded here). Service is disabled and inactive; its three start conditions are met. Next: a deliberate `systemctl start omamobile-modem`, with the plan's UFS-error baseline taken first. MEASURED (files present), start behaviour UNKNOWN |
| **M3.4 modem boot (2026-12-17, kernel `7.3.0-rc6-omamobile-push1-gf5f293f59a1e`, set `12-modem-cpif`, `omamobile-modem` 0.1.29, no SIM)** | `systemctl start omamobile-modem` after a reboot: drivers load with allow_hw=1, RAM copies of five radio partitions checked against the 12-15 backup, `rfsd`, then `cbd` boots the S5300 | **Pass: CP ONLINE.** "modem_a, efs, efs_backup, modem_userdata, persist: RAM copy matches the backup"; cbd handed over the boot image and main firmware ("Complete normal bootup", "Cp boot Oneshot", cbd exit 0); rfsd "Modem is ONLINE"; kernel: `s5300 state BOOTING -> ONLINE` about 48 s after boot; link trained at **Gen3 x2**; UFS error handler 0, host resets 0, aborts 0; no oops. The service holds the sleep inhibitor (suspend with the modem up is not verified on lynx). The radio stays off, no SIT client yet, rmnet0 and up to 29 are DOWN. Not touched: the real radio partitions (**all six re-hashed read-only afterwards: identical to the backup**). Needed beyond upstream's stock tooling for the 7a: `-d lynx` in `extract-vendor-chroot`, hand-staging in place of `phone-provision`, `--assume-installed omamobile-modem-policy`. MEASURED |
| **M4.1 IPC answers (2026-12-17, set `13-modem-pktproc` = `12-modem-cpif` + upstream's `modem-cpif-pktproc` unchanged)** | after ONLINE, the SIT channel on `umts_ipc0` serves read-only requests | **Pass, and the packet processor was the missing piece on the 7a.** Without it (set 12) the modem reached ONLINE but took nothing from the FMT ring: `GET_SIM_STATUS` timed out three times, 0 bytes received, ring head moved and tail stayed 0 (the same signature as the 7 Pro's M4.1b), and `omamobile-sitd` ended "No ready USIM within 120 s (no answer)". With it (capability word AP:0x3 not 0x2; `pktproc_init` 4 DL and 2 UL queues) the same request answers at once: `SIT GET_SIM_STATUS: error=0 length=269`, then `GET_RADIO_POWER`, `GET_PS_REG_STATE`, `GET_NR_MODE`, `GET_PS_SERVICE`, `GET_SMSC_ADDR` all error 0; rings drain; link idles and powers down (`pcie_powered_on:0`); UFS error handler 0; no oops. The 7 Pro's board-id lesson held here too: cbd logs "cdt property fetched from ro.boot.cdt_hwid". **Surprise, not understood:** the SIM status reports card state 1 with application records, `GET_SMSC_ADDR` returns a stored SMSC, and the radio-power word reads 0x0a, where the 7 Pro with an empty tray read "card absent", no applications and radio state 3. So a SIM or an eSIM profile may be present on this phone. Not decoded further; nothing was sent that changes state, and `omamobile-sitd` is deliberately not running (with a ready USIM its bring-up would switch the radio on and register on a network). MEASURED (replies), INTERPRETATION UNKNOWN |
| **M4.2 first radio test (2026-12-17, set `13-modem-pktproc`, `omamobile-modem-sit` 0.3.56, kernel `7.3.0-rc6-omamobile-push1-gf5f293f59a1e`)** | `omamobile-sitd` start-up with the SIM the phone came with, which its previous owner had moved to another phone, so the carrier has it deactivated | **The radio works end to end; the network refused the SIM, as expected.** SIM detected (card state 1; USIM, ISIM and a third application, all state 5), IMSI read, the carrier database and the project's overrides chose the APNs from the SIM's home network (the typed APNs in the package default config were cleared first, original kept off-repo), data profiles 0, 2, 3, 4 accepted, radio switched on (state 0 to on), NR mode set to 0 after radio-on, then "Registration failed: domain CS+PS cause 8" (EMM cause 8: EPS and non-EPS services not allowed, the cause a deactivated SIM gets) and, 180 s later, "Modem registration deadline exceeded". The refusal means the modem found a network and talked to it. No crash, no oops, storage error handler 0, modem still ONLINE afterwards. Not tested: any service (it needs a live SIM), signal readout, data, SMS, calls. Not recorded here, per the plan: carrier, APN, numbers. MEASURED |
| M3 boot the modem | stock helpers in a chroot made from the 7a's own factory image | Not run |
| M4.1 first probe | modem answers, no SIM | Not run |
Upstream's view (derekross, issue #51, DOCUMENTED): do a physical SIM first, because eSIM adds a separate piece (a profile manager plus a path to the
eSIM chip) on top of the modem bring-up. The 7 Pro had no SIM for weeks either; "boots and answers with no SIM" was its first milestone, and its
first lines were cheap prepaid ones (a Tracfone SIM on Verizon). So no-SIM is a normal first stage, and a SIM stays optional for us.
FlorencioJP's lab has a 7a modem overlay, checked offline only (never run on a phone), so we'd be first to run it.

## FOSS line: what is closed and what we make open (Logan's rule, 2026-12-17)
We can't replace signed firmware, and nobody here is trying to. The work is the open layer around it: kernel drivers, wrappers, packages,
and a clear map of what stays closed. Tags: DOCUMENTED = upstream's files say so; INFERRED = from how it's built, not checked on the 7a.
| Function | Closed, can't be replaced | Open, ours or upstream's to make |
|---|---|---|
| Modem (calls, texts, data) | Samsung modem firmware (signed, lives in `modem_a/b`), Google's `cbd`/`rfsd` helpers, the carrier settings the modem keeps (DOCUMENTED) | kernel link driver (`cpif` port), the Python RIL client (`omamobile-modem-sit`), the ModemManager bridge, boot units, packages (DOCUMENTED) |
| GPS | Broadcom chip firmware, Google's `lhd`/`gpsd` programs run in a chroot (DOCUMENTED) | kernel driver, the GeoClue hookup, `omamobile-gnss` (DOCUMENTED) |
| Wi-Fi, Bluetooth | Qualcomm WCN6855. **Wi-Fi: the main firmware, `m3`, regulatory and antenna files come from this phone's own stock image** (MEASURED 2026-12-23: their hashes differ from `linux-firmware`'s). `linux-firmware` 20261124 has the first three, but **they don't work with the 7a's antenna file** (MEASURED 2026-12-23): its build is `WLAN.HSP.1.1`, stock's is `WLAN.HSP.2.0.c12`; it loads, crashes on the board file (`failed to load board data file: -110`) and no interface appears. All four must come from stock. Bluetooth: `linux-firmware` (DOCUMENTED) | `ath11k` driver, our boot scripts, the restricted-memory pool, board-file builder |
| Sensors, audio DSP (AoC) | Google's AoC firmware (INFERRED from the extract tool: pulled from the owner's own image) | kernel `aoc` driver, the services that start it |
| Haptics | Cirrus tuning files (INFERRED) | the driver, and our ROM fallback that works without the tuning |
| Boot chain, secure world | bootloader, TrustZone, GSA (signed; the unlock question in `DEVICES-AND-UNLOCK.md`) | nothing; we only choose the kernel in slot B |
Rules that follow: closed files are extracted from the owner's own factory image, never committed or redistributed; each wrapper should
say which closed file it needs and fail clearly if it's missing; where a function works with no closed piece (haptics ROM mode), prefer that.
Everything we write is FOSS and goes upstream. The aim per function is the smallest closed core with everything around it open.

## Order, and what each needs from Logan
1. **Radio backup: DONE 2026-12-17** (read-only, six partitions, checksums matched twice, kept in `private/nv-backup-lynx-2026-12-15-a/`). Upstream's #1380 names them.
   Nothing here writes them.
2. **Sensors (screen rotation, light).** No SIM, no radio, lowest risk. Test his `sensors` part and upstream's `omamobile-sensors`.
3. **GPS.** Needs the factory image for the chroot (we have the 7a's firmware extract under `private/`) and a sky view; no SIM.
4. **Modem, no SIM (does it boot and answer).** Same code path as the 7 Pro's first steps; risk is the saved settings, hence step 1.
5. **Modem with a SIM (calls, texts, data).** Needs a SIM and Logan's yes; the carrier changes how long it takes.
Camera and NFC wait: both depend on pieces that aren't upstream yet.

## Do not redo
- Don't write our own modem or GPS stack: upstream's is working on the 7 Pro, and the job is to port it to `lynx`.
- Don't start anything that writes `efs`, `persist` or `modem_*`.

## eSIM route: scope (2026-12-17, nothing bought or changed)

Goal: calls, texts and data on the 7a from an eSIM profile, because a physical SIM means waiting for the post. Evidence tags as above.

**What is already proven on the 7a (MEASURED):** modem boots, SIT answers, radio switches on, a network answers (see M3.4 to M4.2 above). With a deactivated SIM the network refuses, so everything up to "service" works.

**What upstream has (DOCUMENTED, derekross/omamobile):**
- The eUICC half: `packages/lpac` plus `omamobile-esim` (in `omamobile-modem-sit` 0.3.56, installed on the phone). On a Pixel 7 Pro with an empty tray a full profile lifecycle ran (download from a free test profile, enable with the refresh flag, disable, delete, notices), `device/cheetah/NOTES.md` 2026-12-07 and 12-11. Mutual authentication passed with the chip's production certificates.
- The modem half: #1207, "use the eSIM when the tray is empty (`sim_slot`)": the S5300 has two SIM stacks; the eSIM sits on `umts_ipc1`, sitd speaks only to `umts_ipc0`. The maintainer decided on 2026-12-05 to map the eSIM onto sitd's own stack (`SET_LOGICAL_TO_PHYSICAL_SLOT_MAPPING`, 0x0250), on the 7 Pro and the 10a; the PR is **still open, waiting on the author's push**. A 10a run showed the mapping answering in under a second with data flowing on an eSIM (REPORTED, on #1207).
- **Not done upstream (UNKNOWN):** sitd on an enabled eSIM profile on the 7 Pro, so no one has yet made a call or text on one.

**What the 7a still needs:**
1. `lpac` on the phone. Not in the phone's repo. The phone has `gcc`, `make`, `makepkg`; it lacks `cmake` (pacman). Build `packages/lpac` there, as a normal user, or in the laptop's ARM container (`tools/build-packages`). Small.
2. Prove the eUICC on the 7a **with a free test profile first**, as upstream did (a free speed-test profile from a production SM-DP+, no service on it): chip info, download, enable with refresh, check the USIM ready on `umts_ipc1`, disable, delete, process notices. Zero cost, and it keeps a real carrier code from being burned on a first try (carrier codes are normally single use; a failed download can need a resend). Records the 7a's chip, SGP.22 version and free memory.
   - **DONE 2026-12-23 (MEASURED).** A free test profile went through the whole cycle on the 7a: download (34 s), enable with refresh, `omamobile-sitd` moved the modem to the eSIM, USIM ready, radio on, and a real network answered the LTE registration with a refusal (cause 15; the profile has no service), then reboot, disable, delete, notices sent. The eSIM is empty again. Lessons: (1) `omamobile-esim` asks on `/dev/tty`; without a terminal it answers "no" after the server has authenticated, so our helper now stops before that. (2) The first free code was refused after that cancel (`8.2.6 / 3.8`), a second for this chip (`8.1.1 / 3.8`), a third worked. (3) Any boot into stock recovery changes the modem's stored settings by a few hundred bytes, and the modem then refuses to start until there is a new backup and checksum list.
3. The slot mapping: test #1207's branch on the 7a (or carry its change) so sitd can use the eSIM. This is the one real engineering step. Offline `tools/sit-sim` tests exist upstream. The 7a's two physical slots may differ from the 7 Pro's (read `GET_SLOT_STATUS` first: read-only).
4. Then a real profile, once: download with `omamobile-esim profile download -p` from the carrier's manual activation string (`LPA:1$<SM-DP+ address>$<code>`), enable with refresh, start sitd, check registration, then data, then SMS, then a call. Data first.

**Carrier side (REPORTED by the carrier's own pages, not verified here):**
- Prepaid carriers on the big three's networks give the eSIM as a QR code or a manual `LPA:` string in their app, with no email wait. The QR carries the same string, so a manual install works without a camera.
- The carrier may ask for the phone's IMEI and the eSIM's EID when ordering. The EID comes from `omamobile-esim chip info` (read-only, private, never committed).
- Which network is on the SIM matters: upstream proved calls, texts and data on the 7 Pro with a Verizon-network SIM, and the older working stack registered on a T-Mobile-network MVNO; the project's carrier overrides cover the T-Mobile network. IMS (voice over LTE) is the likeliest step to fail on a network nobody has proven; data stays up if it does (`ims_required = no`).
- Emergency calls are refused by the RIL on purpose. Keep another phone for them.

**Order of work, none of it needs money:** (1) build `lpac` on the phone, (2) test-profile lifecycle, (3) slot mapping, in that order. The paid eSIM is step 4 and is Logan's call.

## GPS (BCM4776 on SPI), stages from `device/cheetah/GNSS-PLAN.md` (2026-12-17)

Kernel `7.3.0-rc6-omamobile-push1-gf5f293f59a1e`, set `14-gnss` (`gnss-pmic` ours, `gnss-test` upstream's, unchanged), `omamobile-gnss` 0.2.12 from the phone's repo. The 7a's GNSS node (`gnss@0` under `spi@10940000`, kernel #414) is the same address as the 7 Pro's.

| Stage | Result |
| --- | --- |
| G1 rails | **Pass:** `vdd_gnss_core` 1.2 V, `vdd_gnss_rf` and `vdd_gnss_aux` 1.8 V registered, off at boot (set `9-gnss-pmic`) |
| G2 driver and chip handshake | **Pass:** `bcm4775x-gnss` binds ("BCM4775x GNSS on SPI, irq 182; supplies off until /dev/ttyBCM opens"), five nodes (`ttyBCM`, `bbd_control/patch/pwrstat/sensor`); `probe`: `mcu_resp: answered`, HSI_STATUS 0x00, HSI_ERROR_STATUS 0x00; powered 0 and all rails disabled afterwards. The debugfs directory is `spi0.0` here, not `spi5.0` as on the 7 Pro. MEASURED |
| (extract) | `tools/extract-vendor-chroot -p gnss -d lynx` (needs the profile allowed for lynx; local change so far): 239 files, 28 MB: `lhd`, `gpsd`, `servicemanager`, `SensorHub.patch`; kept in gitignored `private/`. MEASURED |
| G3 `lhd` alone, 60 s | **Pass:** chip powered while `/dev/ttyBCM` is open, firmware patch downloaded (944-byte frame), "ESW:READY", 2146 bytes in, 0 tx failures; powered 0, nstandby 0, three rails disabled after the stop. MEASURED |
| G3b `lhd` + `gpsd`, 90 s, indoors | **Pass:** chip identified as Broadcom BCM4776 (`chip.info`), control pipe `req_pos`, about 2900 sentences from GPS, Galileo, BeiDou and QZSS (GSA, RMC; plus Broadcom's own `PSSGR`/`PGLOR`), RMC status V (no fix) every time as expected indoors, 166k packets, 0 tx failures, clean stop, no processes left, rails off. **No GSV sentences were seen** (upstream expected them): satellites in view are not counted yet. MEASURED |
| G4 a fix outdoors | **Not run.** Needs open sky. `phone-gps start 8` runs it detached (take the phone outside unplugged), `phone-gps result` prints fix or not, time to first fix, satellites used and best HDOP, never a position. A 1-minute indoor run showed the runner works: 0 valid fixes, raw file mode 600, rails off. |

Not tried: assistance data (LTO, SUPL: needs internet and, for SUPL, the carrier), `omamobile-gnss-nmea.socket` and GeoClue (Location for apps), power behaviour, time to first fix from cold and warm.

### The modem node in the base device tree (2026-12-18, MEASURED)

Kernel `7.3.0-rc6-omamobile-push1-ge8e9d5a850e4`, set `16-modem-node`: upstream `omamobile` at `8f80aa0fb` merged into our test branch, plus one commit adding the 7 Pro's `modem` node (eleven lines, three memory regions) disabled under `&pcie_0` in `gs201-lynx.dts`. Overlays: `modem-link-test`, `modem-cpif-test`, `modem-cpif-pktproc` and the GPS/display/Wi-Fi ones; **no `modem-lines` and no `modem-memory`**. Result: `omamobile-modem` reaches CP ONLINE (rfsd "Modem is ONLINE", twelve `/dev/umts_*`), `omamobile-sitd` answers (GET_SIM_STATUS error 0, SIM card state read, data profiles accepted), no oops, rebooted clean with the modem off. This is the kernel change the maintainer asked for on #1493 (the node belongs in the kernel; overlays only enable it). Branch `lynx-modem-node` on the fork; not yet a pull request: the commit needs the owner's `Signed-off-by`.

### eSIM chip, read only (2026-12-18, MEASURED)

`lpac` 2.3.0 (upstream's `packages/lpac`, commit `2b8cfbc`) built on the phone (cmake and cjson from the phone's repo, `makepkg` as a normal user) and installed. With `omamobile-modem` up and `omamobile-sitd` stopped, `omamobile-esim chip info` and `profile list` work: the eUICC is on SIM stack 1, the channel opens (9000), the chip reports SGP.22 profile version 2.3.1, `svn` 2.3.0, firmware 66.113.0, root SM-DS `lpa.ds.gsma.com`, and **no profiles are stored**. The EID was masked and is not recorded. So the 7a's eSIM is reachable the same way as the 7 Pro's. Not tried: downloading or enabling a profile (needs a profile from an SM-DP+; none bought), sitd on an enabled eSIM profile (derekross/omamobile#1207, the `sim_slot` mapping), calls, texts and data over the eSIM.

### First SIT request after CP ONLINE is lost (MEASURED 2026-12-18, two 7a phones)
Fresh boot, kernel `7.3.0-rc6-omamobile-push1-g307c6e892976`, `omamobile-modem` 0.1.29, `omamobile-modem-sit` 0.3.56, modem node from kernel #440's commit, pktproc overlay. `systemctl start omamobile-modem` (Type=notify) reports active about 8 s before "CP ONLINE". `omamobile-sitd --probe` before ONLINE refuses ("CP is not ONLINE"); the first probe that reaches the SIT channel times out on `GET_SIM_STATUS` (20 s); the next answers with error 0 and later ones in about 0.2 s. A second 7a (FlorencioJP, issue #36) saw the same: an 8 s timeout on the first probe, two later probes fine. Not known whether the channel needs one request or the CP needs time; a first probe 30 s after ONLINE would tell. `phone sim status` waits for "CP ONLINE" and retries up to three times, and says which try answered.

### A real eSIM line on the 7a (2026-12-24, MEASURED)
With the owner's own line on the phone's eSIM: LTE registration, data, and voice plus text registration over IMS on three boots, the last on set 28.
- An outgoing call connected. An incoming call was answered and heard in the earpiece. **The other side could not hear the 7a.** On 2026-12-25 Logan was "pretty sure" the 7a could be heard on the other phone.
- The microphone order (0, 2 against stock's 0, 3, 2) was the suspected cause. **Not supported 2026-12-25:** the calls in which the 7a was heard ran without that change (branch `lynx-call-mics` was not installed). The real cause of the first silent call is unknown. Not offered upstream.
- `sim_slot = esim` could start on the empty tray's SIM when the chip answered the slot question too early. Fixed on the local branch `esim-slot-1207`: it asks again, and never goes on with another SIM.
- The modem and call service are started by hand after each restart. Emergency calls are untested and the Phone app says so. Text messages are not tested yet.

### Speakers (2026-12-23 and 24, MEASURED)
Both speakers play with the maker's protection firmware from the stock image and this phone's own calibration, at a low fixed level. After a restart they were missing once: two services excluded each other at boot. Fixed ([PLAN.md](PLAN.md), "Found and fixed").

### Stock recovery changes the modem's calibration partition (MEASURED, twice)
After the phone fell back to stock recovery, `efs` no longer matched the saved checksums and `omamobile-modem` refused to start. That guard is right. The way on is a new read-only backup with `tools/nv-backup`, compared with the old one. Better: don't run out of boot tries.
