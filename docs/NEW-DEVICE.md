# Bringing up a new device

Last updated 2026-12-21. Written from the Pixel 7a (`lynx`) run, 2026-12-06 to 12-18; the Pixel-specific commands are in the
`mobile-linux` skill's `references/pixel-omamobile.md`. Another phone follows the same stages with its own upstream folder
(`device/<codename>/` in derekross/omamobile) and its own factory image. Nothing here is verified on a phone other than the 7a.

## Start offline

Use [port screening](../skills/mobile-linux/references/port-screening.md) and
the [OnePlus 15 worked example](ports/infiniti.md). Owner access and recovery
are independent of technical feasibility. Stages 0–3 below record the Pixel
bench path only. Replace them with board-specific gates for each new target.
A/B does not guarantee a spare OS, two copies of user data or a valid fallback.

## Before buying or touching anything
1. **The daily phone stays as it is.** New work goes on a second device only.
2. **Is it supported or close?** Read upstream's support matrix and the device folder. Same SoC as a supported phone is the best start: the 7a was a lightly different sibling of the 7 Pro.
3. **Can it be unlocked, legitimately?** `fastboot flashing get_unlock_ability` after a read-only look; carrier-sold phones may say no. Use only the supported route (see DEVICES-AND-UNLOCK.md; Device A's investigation is closed).
4. **Is the factory image downloadable?** The extractor and the stock device tree both come from it, and it stays on disk, never in the repo.

## Stages (each has a pass mark written down before the test)
| Stage | What | Evidence to keep |
| --- | --- | --- |
| 0 Identify | read-only fastboot and adb queries, build number, slots | the query table (no serials) |
| 1 Back up | radio and calibration partitions, hashed (`tools/nv-backup`); stock stays on slot A | hash list, not the files |
| 2 Compare | the nearest supported sibling's device tree against this phone's stock `dtbo`: panel, touch, Wi-Fi chip, haptics, GNSS | a diff list |
| 3 First boot | the verified Pixel kernel on slot B; USB networking first, so there is always a way in | `uname -r`, boot count |
| 4 Subsystems, cheap first | USB, display, touch, Wi-Fi, Bluetooth, audio, sensors, power, then radios | a stage table per subsystem |
| 5 Radios | modem (M-stages) and GPS (G-stages) as in `device/cheetah/MODEM-PLAN.md` and `GNSS-PLAN.md`: read-only first, then powered, then link, then firmware | RADIOS.md stage table |
| 6 Upstream | one PR per layer: kernel node, overlay, package, extractor, tests | PR links |

Tag each claim MEASURED, DOCUMENTED, REPORTED, INFERRED or UNKNOWN. Record negative results too.

## Lessons from the 7a that apply to any new device
- **Name things by label, not number.** Raw phandle numbers in an overlay changed between two kernels (the maintainer found two of four wrong). Use `&label`; the DTB carries `__symbols__`.
- **Device-tree nodes go in the kernel.** An overlay should only turn a node on. A bring-up overlay that adds a node is a stopgap; send the node to the kernel repo, disabled.
- **A sibling's recipe is the plan.** The 7a's modem and GPS followed the 7 Pro's runbooks stage by stage; the differences were small (a missing node, a debugfs directory called `spi0.0` not `spi5.0`).
- **Silent is not broken.** The modem was ONLINE but silent until the packet-processor overlay was added. Read upstream's list of stages for the sibling and check which overlays each one used.
- **Closed vendor files come from the owner's own factory image** (extractor profile per device) and are never committed or redistributed. Each wrapper names the file it needs.
- **Test the unplugged case.** USB gadget state stays `configured` after the cable is pulled; a service keyed on it kept the phone awake for 7 hours. Check a charger supply's `online` too.
- **Reason for refused sleep:** `journalctl | grep omamobile-sleepd` names it.
- **Many commits that append to the same file** conflict one by one in a rebase; merge upstream into the test branch instead, then keep both sides.
- **After a conflict, `grep` for markers before `git add`.** A script that failed silently let a rebase commit them once.
- **`systemctl start` on a `Type=notify` unit blocks the ssh session**; use `--no-block` and read the journal for the current boot only (`-b`).
- **A wait loop that matches the word "error" in a log will exit early.** Wait on the process.

## Never, on any device
Relock the bootloader, flash an older factory image, write bootloader, radio, calibration or verified-boot partitions, or put identifiers, vendor blobs, tracks or raw logs in the public repo. Ask the owner before each new kind of device write.
