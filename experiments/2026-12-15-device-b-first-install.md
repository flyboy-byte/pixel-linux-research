# Experiment: Device B (Pixel 7a) from stock to Omamobile

Running record, appended as we go. Absolute dates. Sanitized: no serials, IMEI, account names or raw logs.
Evidence tags: MEASURED (we ran it), DOCUMENTED (upstream says so), INFERRED, UNKNOWN.

- Device and build: Device B, Pixel 7a `lynx`. Stock `CP3A.261005.002.A1`, bootloader `lynx-17.0-15902555`, patch 2026-10-05.
- Upstream revisions: omamobile `f4d7e3c2c` and linux-omamobile `ec98bdbef` (both 2026-12-15, forks under `flyboy-byte`).
  Kernel built: `7.3.0-rc6-omamobile-push1-gec98bdbef9ba`.
- Question and hypothesis: Can a stock-current 7a (newer than any documented 7a install) take Omamobile's boot images, whose
  AVB footers use the older CP2A rollback index 1783209600? Hypothesis: yes, as the 7 Pro did (DOCUMENTED, cheetah NOTES
  2026-10-29). UNKNOWN on the 7a.
- Competing explanations if it fails: ABL rejects a lower index on this bootloader; the 7a needs the CP3A index; the root
  image or device package is the cause, not the boot images; devinfo layout differs on this bootloader.
- Approval and recovery: Logan approved erasing and reflashing slot B and `userdata` (2026-12-15). Recovery: stock Android on
  slot A (verified booting), fastboot by Volume Down + Power, `fastboot --set-active=a`. Never relock.

## Log

### 2026-12-15 stock baseline
- OEM unlocking switch available; `fastboot flashing get_unlock_ability` 1 (MEASURED).
- Unlocked with `fastboot flashing unlock` (on-phone confirm). Wiped.
- Downloaded Google's factory image for the exact build; SHA-256 matched the value on Google's page (MEASURED).
- `--set-active=a`, then Google's `flash-all.sh`: exit 0, no errors. It wrote **slot A only** (bootloader_a, radio_a, boot_a ...).
- Mistake worth recording: a search result gave a 37 KB zip named like the build. It was a Magisk "props" module, not the
  image. Real factory images are about 3.7 GB, named `lynx-<build>-factory-<hash>.zip`. Check size and checksum first.
- After flash: Android boots from slot A, unlocked, verified boot orange. Slot A `unbootable` flipped from yes to no.
  Both slots `lynx-17.0-15902555` (B read before the flash, A after).
- Stock rollback index in `vbmeta`, `boot`, `init_boot`: 1791158400 (patch 2026-10-05). The 7a descriptor uses 1783209600.

### 2026-12-15 laptop and build
- Laptop needed `qemu-user-static`, `qemu-user-static-binfmt`, `erofs-utils` (ARM containers work after: MEASURED).
- Pinned toolchain via `tools/fetch-toolchain`: 6 hashes verified, 3.5 GB. Upstream `pr-check` and `tests/all` pass on a clean clone.
- Gotcha: `bin/omamobile kernel` mounts `$WORK` (default `~/android`) into Docker, and Docker creates a missing host folder
  as root. Set `WORK` to a project folder you own before the first build, or `initramfs` fails with "Permission denied".
- Gotcha: the build image is not built for you. `docker build --build-arg UID=$(id -u) --build-arg GID=$(id -g) -t omamobile-build:24.04 docker`.
- Kernel build (12 cores, 14 GB RAM): about 30 minutes, no errors. `gs201-lynx.dtb` present.
- `bin/omamobile modules`, `initramfs`, `images` (DEVICE=lynx): all exit 0. `boot.img` and `init_boot.img` exactly fill the
  partitions read from the phone (0x4000000, 0x800000).

## Unknowns and next step
- Root image and device package not built yet. Whether `linux-omamobile` must be a tagged package or the tarball can be used.
- Whether the lower rollback index boots on the 7a.
- Next: signing key, published packages, device package, root image, then `tools/install-phone --dry-run`.

### 2026-12-15 packages, root image, file checks
- `tools/local-key-init lynx`, then `tools/fetch-published out/lynx/published`: 53 upstream packages (334 MB), every one signed
  by a key in upstream's keyring.
- `tools/build-packages --local lynx --import ...`: it reused upstream's published `omamobile-device-lynx 0.2.13` and signed
  the repository index with the local key. The published `linux-omamobile` there is the 2026-11-24 release kernel; our boot
  images and the root image's modules are our own newer development build.
- `KERNEL_OUT=<kernel out> tools/build-rootfs --local lynx`: 33 minutes under qemu, 3.0 GB `.img.zst`. Its own checks
  passed (no Google firmware, no per-phone state, no keys).
- `tools/install-phone --device lynx --images <out>/images --rootfs <image> --work <dir> --verify-only`: "The files check out",
  phone not contacted. It confirmed the kernel release matches the modules in the root image.
- Open risk: `install-phone` writes `AUTO_WRITE=yes` into `/etc/omamobile/boot-update.conf` by default. A later `pacman`
  kernel update would then write the published release kernel into slot B over our development kernel. Plan: set
  `AUTO_WRITE=no` on the phone after first boot (upstream says development phones keep it off).
- Installer asks for a user name, password, host name, time zone, optional Wi-Fi and an SSH key. Those are the owner's to type.

### 2026-12-15 the phone updated itself (stock Android, slot B)
- After first boot, with Wi-Fi on, stock Android downloaded and installed an over-the-air update by itself. When we looked
  again: running from **slot B**, build `CP4A.261205.008.B2` (patch 2026-12-05), bootloader `lynx-17.0-16466937`, baseband
  `g5300q-260818-261007-B-16536936`. Slot B `slot-successful` no, retry 3 (freshly written). Slot A still CP3A with
  `lynx-17.0-15902555`. So the two bootloaders now differ, and the earlier "both slots match" measurement is stale.
- Consequences (DOCUMENTED, upstream CONTRIBUTING 3.1 and install-phone): the installer refuses a phone running from slot B
  without `--reinstall`, and needs both slots' bootloaders equal. The newer bootloader also raises anti-rollback: never
  flash the older CP3A bootloader image again.
- Lesson for the framework/skill: on a phone being prepared for install, turn off automatic system updates and keep it off
  the network (or fully offline) between the factory flash and the install. An update can silently move stock to slot B.
- Plan: download the factory image for exactly `CP4A.261205.008.B2`, `--set-active=a`, `flash-all.sh`, confirm both slots read
  `lynx-17.0-16466937`, then continue. Our kernel, boot images, packages and root image do not depend on the stock build.
- UNKNOWN: whether this newer ABL accepts boot images with the older rollback index 1783209600, as the 7 Pro's did.

### 2026-12-15 pre-flight for the CP4A route (checked before flashing)
- DOCUMENTED (upstream issue #1348, maintainer 2026-12-14; CONTRIBUTING 3.1): when slots differ, put one build on both slots
  with Google's own full image or OTA. Never flash a bootloader partition to force a match. Read each slot's bootloader from
  Android while that slot runs, then pass `--bootloader-slots-match`.
- MEASURED: `device/lynx` has no `factory-builds.json` (only cheetah does), and `tools/install-phone` has no build allow-list,
  so the newer build does not stop the installer by itself. Boot image sizes come from the hardware's partitions, not the build.
- MEASURED: `tools/nv-backup` reads the running Linux phone over USB SSH, so it cannot be taken from stock. This phone's modem
  data was never backed up. Take one after first Linux boot, before any modem, Trusty or PMIC work.
- Disk: install needs the 10.8 GiB root image twice plus 1 GiB. Free space was 33 GB while the 3.7 GB factory zip was
  downloading, so it needs clearing first (old unpacked CP3A folder, unused Docker images).
- To measure after the CP4A image is saved: its `boot`/`init_boot`/`vbmeta` rollback index (avbtool), vs our 1783209600.
- Do not join Wi-Fi during first setup after the flash, so no further OTA lands.

### 2026-12-15 slot A reflashed with CP4A.261205.008.B2
- Factory zip SHA-256 `af7f74a7...` matched Google's page (MEASURED). Its `boot`, `init_boot` and `vbmeta` rollback index is
  **1796428800** (patch 2026-12-05); the stock CP3A one was 1791158400. Our footers carry 1783209600, two steps lower. Unproven.
- First `flash-all.sh` attempt failed: "No space left on device" while extracting `vendor.img`. Cause: fastboot unpacks the
  image into `$TMPDIR` and `/tmp` is a 7.5 GB tmpfs (RAM disk) here; the image's `super` pieces are bigger. Fix: set
  `TMPDIR` to a folder on disk (`TMPDIR=<dir> bash flash-all.sh`). Slot B was untouched; slot A was left half-flashed with
  the phone in the bootloader. The re-run finished with exit 0.
- Lesson for the framework: check free space in `$TMPDIR` before a factory flash (about 10 GB).
- After: Android boots from slot A, build `CP4A.261205.008.B2`, `ro.bootloader` `lynx-17.0-16466937`, unlocked, verified boot
  orange. Slot B reported the same bootloader while it ran (earlier today), so both slots match (read from Android on each).
- Removed my two unpacked factory folders (re-creatable from the zips) to make room for the install's image copies.

### 2026-12-15 install dry run (nothing written to the phone)
- `tools/install-phone --dry-run --device lynx ... --bootloader-slots-match lynx-17.0-16466937`, throwaway owner answers
  (a test user and password that never reach the phone; the dry-run copy lives in the work folder): file checks passed, phone
  check passed ("lynx, unlocked, current slot a"; bootloader `lynx-17.0-16466937` on slot a, other slot confirmed by us),
  image copy converted to an 8.2 GB Android sparse image, file system checks clean.
- Exact commands it will run: `fastboot flash` of `boot_b`, `init_boot_b`, `vendor_boot_b`, `vendor_kernel_boot_b`, `dtbo_b`
  and `userdata`, then `fastboot --set-active=b` and `fastboot reboot`. Slot A, bootloader, radio, persist, efs, modem and
  devinfo are not touched.
- The dry run still stops at "Type the phone's codename" (exit 1 with no answer); that gate is the owner's.
- Note: the dev initramfs holds the builder's SSH keys ("a development build: left as built"). Fine for the owner's own
  phone, not for anything published.
- Cleanup: deleted the CP3A factory zip (the phone is on CP4A on both slots, and an older image must never be flashed back:
  anti-rollback) and the 37 KB Magisk props zip that was downloaded by mistake. Kept the CP4A factory zip: it is the restore
  path and the source for `tools/extract-vendor-firmware -d lynx`.

### 2026-12-15 first Linux boot on the 7a (MEASURED)
- `tools/install-phone` ran to the end (slot B + userdata, 225 s for the userdata write, exit 0). The phone then booted our
  kernel on the **CP4A** bootloader (`lynx-17.0-16466937`) with boot images whose rollback index (1783209600) is below stock's
  (1796428800). So this bootloader accepted the older footers, as the 7 Pro's did. This answers the open question above.
- Photo evidence (not committed; raw photos stay private): kernel log with Bluetooth `hci0` setup (WCN6855 firmware loaded
  over UART) and the Goodix touchscreen found; then Omarchy's lock screen, "Setup Wi-Fi" notice. A few red (failed) lines
  at boot, not yet read.
- Problem: the account password typed into the installer (laptop keyboard) is not accepted on the phone's lock screen. Likely
  cause: Num Lock off, so digits typed on the numpad were dropped in both entries, and the two still matched. Lesson for the
  framework: the installer cannot catch this; show the owner the length of what was typed, or tell them to avoid the numpad.
- The phone showed no USB device on the laptop at all after boot (no gadget), so SSH over USB was not available.

### 2026-12-15 reinstall, login, and two findings on the CP4A bootloader (MEASURED unless marked)
- Reinstall with `--reinstall` (slot B already held Omamobile) worked; the new password was accepted on the lock screen.
- **Finding 1, slot never marked good.** `omamobile-boot-success.service` fails on every boot with
  `omamobile-bootctl: devinfo version 3.19 is not the verified 3.15 layout; refusing to write`. The guard is correct and was
  not bypassed. Effect: slot B keeps `successful=no`, and each boot uses one retry (3 after `--set-active=b`), so the bootloader
  would fall back to Android on slot A after about three boots. Recovery: `fastboot --set-active=b` resets the retries.
  Candidate upstream work: a read-only dump of this phone's `devinfo` to check whether the slot flags sit at the same offsets
  in version 3.19. Writing it is a hardware-risk change for the maintainer to decide.
- **Finding 2, USB link flaps.** SSH to `root@172.16.42.1` works in a window of about 10 to 30 seconds after boot, then the
  link drops. The laptop's device number went from 51 to 65 in 33 s (the gadget re-enumerates about once a second), with
  `Cannot enable. Maybe the USB cable is bad?` and `unable to enumerate` after. The same cable and port flashed the phone
  fine, so it is not the cable. The phone's kernel log shows no dwc3/typec/vbus message at those moments; `usb0` loses and
  regains carrier. `omamobile-usb-rescue` logged only once per boot (`USBSW_CTRL 0x00: closing the data switch`).
  UNKNOWN cause. Untested ideas: the phone's NetworkManager and systemd-networkd both claim `usb0`; the data switch opening
  silently; a charger/role change.
- Harmless red boot lines: `cs40l26-vibra` firmware `cs40l26.wmfw` missing (vendor firmware not extracted yet), its two
  supplies on dummy regulators, `max77759-nvmem: Failed to locate of_node` (cause UNKNOWN).
- Laptop side: added the NetworkManager profile `omamobile-phone` (172.16.42.2/24, never default route) as upstream documents.
- Not done: `tools/nv-backup -d lynx` (needs a link that stays up; a read-only run was stopped before it started),
  `tools/extract-vendor-firmware -d lynx`, `tools/phone-smoke`.

### 2026-12-15 USB, second look: signal tuning (corrects Finding 2)
- Correction: "it is not the cable" was too strong. The laptop logged 112 `Device not responding to setup address` and several
  `error -71`, and connections lasted an irregular 0.1 to 14 s (MEASURED). That is a marginal electrical link. The same cable
  working in fastboot and Android does not rule it out, because those drive the pins with different tuning.
- MEASURED: the stock dtbo (all 10 board revisions, CP4A) has `hs_tune` `tx_vref` 8, `tx_res` 3, `tx_pre_emp` 1, `rx_sqrx` 5,
  `compdis` 7. Linux uses the gs101 (Pixel 6) table for every gs201 phone: 6, 1, 3, 5, 7.
- Against it: other 7a testers report stable USB on the same table (issue #36), so the tuning can be at most one part.
- HYPOTHESIS, untested: the 7a values make the link hold. Test: same kernel, three fields changed, only `boot_b` flashed.
  Pass: one connection stays up 10 minutes with no `error -71`. Fail: it still drops; then try another cable/host port and
  the UDC re-bind from #757, with the old image kept.
- Known upstream: the devinfo 3.19 slot-marking failure is issue #804 (Pixel 7 Pro); marking policy is in #252.

- MEASURED, from the phone's stored journal (one boot, 2 to 572 s): `omamobile-usb-rescue` logged only its start line, the
  kernel logged nothing after 20 s, and `usb0` changed carrier in minutes 0, 8 and 9 only. So the rescue saw nothing to fix.
- Correction: the fallback to Android is not harmless. Upstream #252 records an install lost to stock's first boot after the
  tries ran out. Reset the tries in fastboot before booting.
- The USB logger was not installed: the link dropped before its unit file was copied.

### 2026-12-15 USB tuning test (MEASURED; control still to do)
- Before: fastboot read `current-slot` a, `slot-retry-count:b` 0. The bootloader had already switched to stock. Reset with
  `--set-active=b` (3 tries), so the Omamobile install was kept.
- One `boot_b` send failed with `Protocol error` in the bootloader at 23:21, while cables and ports were being swapped, so it
  is not evidence either way. The retry on the original cable and port (laptop port 1-1) worked.
- Test kernel: same release string, three `HSPPARACON` fields changed. Phone log: `lynx HS tuning, HSPPARACON 0x81673537`.
- First 90 s after boot: one connection, no drops, no signal errors, no lost pings, login included. The 10-minute test is
  running. No claim until it ends and the old kernel has been run on the same cable and port.
- `tools/phone-smoke`: exit 0, all required checks ok. Not ok: GPU (no render node), `omamobile-boot-success`, and on the first
  boot `omamobile-power-profile`. Skipped as absent: Wi-Fi, sound, sensors, cameras.
- Bluetooth is powered, with the audio source profile registered, so a headset test is possible. No RFCOMM (upstream #1424).
- Set `AUTO_WRITE=no` in `/etc/omamobile/boot-update.conf`.
- `tools/nv-backup -d lynx`: 7 partitions, each verified against the phone, SHA256SUMS re-checked (kept in gitignored
  `private/`). 9 chunk reads failed and were re-read. One ping a second lost about 4 of 10 s while it copied; idle afterwards,
  30 of 30 answered at 2.2 ms. So the losses go with load, not with the screen (they began 22 s before it locked). The stalls
  under load are unexplained; upstream's draft linux-omamobile #225 (NCM flush) is one candidate, untested.
- Slot layout evidence for upstream #804 and #252, from the `devinfo` backup on the laptop (nothing written to the phone):
  version 3.19, bytes 0x30-0x37 `02 0a 00 00 02 04 00 00`. Decoded with the 3.15 layout: A successful, not active, 2 tries;
  B active, not successful, 2 tries. fastboot read B at 3 tries just before the one boot since, so the retry byte agrees.
  The tool's dry run on a copy plans one byte, 0x35 `04 -> 06`. Still needed: fastboot's values read again beside these bytes.

### 2026-12-15 USB tuning, control result (MEASURED, same cable and laptop port 1-1)
| Kernel | Result |
| --- | --- |
| 7a values (23:22:25 to 23:30:15) | One connection for 7 min 50 s, 0 drops, 0 signal errors, with an SSH login, smoke test and 750 MB backup over it. Ended by entering the bootloader, so short of the pre-set 10 minutes |
| gs101 values, put back (boot 23:30:37) | 3 connects, 3 disconnects, then `Cannot enable` and `unable to enumerate`, all inside 60 s. No ping answered |

- The gs101 values also failed in every earlier boot tonight. Still to do: put the 7a values back and run the full 10 minutes.
- Limits: one phone, one cable, one laptop port. Which of the three values matters is UNKNOWN.
- Slot evidence completed: fastboot read A successful yes, 2 tries; B successful no, 2 tries, before any reset. That equals
  the `devinfo` bytes decoded earlier in the same boot.

### 2026-12-15 Bluetooth pairing (REPORTED by Logan, on the gs101-values kernel)
- The 7a paired with a Pixel 9: authentication shown, both sides said paired and connected. After about a minute the 7a fell
  back to "paired". Sending a file from the Pixel 9: the 7a was not offered as a target.
- File sending cannot work on this kernel: Android's share uses OBEX over RFCOMM, and the phone logs `RFCOMM ... Protocol not
  supported` (MEASURED; upstream #1424, PR #1439).
- INFERRED: the drop is an idle disconnect, since no audio or other service was in use. Check `bluetoothd`'s journal.
- Still to test: a headset, and whether a paired device reconnects by itself.
- MEASURED, from that boot's journal: an AVRCP input device for the Pixel 9 appeared at 00:34:42, so the link and a media
  profile came up. `bluetoothd` then logged `Unable to connect Hands-Free unit: socket(STREAM, RFCOMM): Protocol not supported`
  and `error updating services`. So missing RFCOMM is on the path here; whether it caused the drop is INFERRED.
- The pairing survived the kernel swap and reboot; the Pixel 9 did not reconnect by itself within 20 s of boot.
- Small upstream bug, MEASURED: each Bluetooth connection (`hci0:1`, `hci0:3`) starts `omamobile-bt-addr@` as if it were a
  controller, and it fails with `not a controller: hci0:1`. Harmless, but leaves a failed unit.
- 7a-values kernel put back at 23:37:01, tries reset to 3; the full 10-minute USB run started at 23:37:24.
- **10-minute run passed** (pass mark set beforehand): one connection from 23:37:24 past 23:47:35, 0 drops, 0 signal errors, idle
  pings 20 of 20 at 2.5 ms.
- Sent upstream: draft kernel PR linux-omamobile #429 (binding, driver, device tree; branch `omamobile-gs201-lynx-usb-hs`,
  base ec98bdbef). `kernel-pr-check --build --merge` passes except the missing sign-off. The exact PR commits have NOT been
  booted; the runs used the test patch. Also posted: evidence on #804, install report on #36.

### 2026-12-16 the exact PR version (MEASURED)
- Overnight on the test patch: one USB connection from 23:37:24 to 06:55:36, over 7 hours, 0 drops.
- Flashed `boot_b` and `vendor_kernel_boot_b` built from PR #429's files (head `87b3ad262`), tries reset from 2 to 3. The live device
  tree has `google,gs201-lynx-usb31drd-phy`. One connection from 06:56:04, over 10 minutes, 0 drops or errors, then 750 MB
  copied clean. `phone-smoke` exit 0. Images saved in `upstream/work/images-pr429/`. PR marked ready for review.
- Bluetooth: the 7a reconnected to the Pixel 9 by itself after boot (REPORTED: Logan did nothing). Opening the audio channel timed
  out twice (AVDTP, 110) and the link was gone within about a minute. A headset or speaker test is the next step.
- Bluetooth audio: JLab JBuds Lux ANC connected as the PipeWire sink; a test tone and an MP3 in `mpv` played. REPORTED by Logan: "sounds perfect". Microphone and calls not tested.
- Disabled the `voxtype` user service on the phone (was 198 MB RSS; no working built-in mic). Undo: `systemctl --user enable --now voxtype`.
- RFCOMM without a flash: built `rfcomm.ko` (upstream PR #1439's two config lines) against the running release string, with host
  clang 23.1.7 (kernel was built with 22.0.2), `insmod` worked first try. Installed in `updates/` with `modules-load.d/rfcomm.conf`.
- Installed signed ALARM packages `bluez-obex` 5.88-1 and `libical` 4.0.9-1. After restarting bluetoothd: no RFCOMM errors;
  OBEX Object Push, OBEX File Transfer, Handsfree and Handsfree AG advertised. An actual transfer and a call are NOT tested yet.
- Found: pacman on the locally built image refuses every transaction because the `[omamobile]` repo's signing key is unknown
  (`A6522B6A...`). Worked around for this install with a temporary config without that repo; trust settings unchanged.
- UI shell memory: quickshell at 1697 MB RSS (1.46 GB anonymous), flat over 8 idle minutes with 163 fds throughout. Not an idle leak. Cause not found; compare with a GPU kernel before digging further (no GPU today, so rendering is in software).
- Added `scripts/phone` (laptop) and `scripts/on-phone/usb-stay-awake` (installed as a user service on the phone). `phone status`,
  `screen`, `wake` work; `unlock` untested. The service set stay-awake while the UDC read `configured`; the unplug path is untested.
- Media keys: Hyprland binds XF86AudioPlay/Pause/Next/Prev to the shell's media IPC, and `omarchy-shell media playPause` paused and
  resumed mpv (via mpv-mpris). A `wtype -k XF86AudioPlay` did not. Headphone button press not tested.
- pacman failure diagnosed: `A6522B6A...` is the local key from `tools/local-key-init lynx` (`keys/lynx/public.asc`). `build-rootfs --local` ships an `omamobile.db` signed by it, but the phone's pacman keyring never gets the key (first boot's `pacman-key --populate` has only the packaged keys). INFERRED: affects every contributor-built image. Fix on this phone would be adding that public key with pacman-key; not done, it is a trust change for Logan to OK.
- 2026-12-16: FlorencioJP tested PR #429 on a second 7a (USB already worked there): no regression, 625 s + 750 MiB each way. Added to the PR description. Trusted Logan's local lynx package key on the phone with `pacman-key --add` + `--lsign-key` (Logan OK'd it); pacman works.
- 2026-12-16: keyboard Mic key wired to Tokalot (scripts/on-phone/phone-dictate), end-to-end pass with a null-sink mic and the offline model. No ALSA card on the 7a; JLab HFP mic untested.
