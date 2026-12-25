# Lessons from real runs

Last updated 2026-12-15. Raw material for the mobile Linux skill and for checks other phones can reuse. Each one comes from
something that happened on Device B; the [experiment log](../../experiments/2026-12-15-device-b-first-install.md) has the evidence.

## Before the install
1. **Keep stock Android offline, with automatic system updates off, until the install is done.** Ours updated itself and
   moved to slot B, where Linux goes. Fix: flash that same build's factory image to slot A.
2. **Never flash an older factory image than the phone has run.** Anti-rollback can stop it from booting.
3. **Flash with `TMPDIR` on disk.** `/tmp` in memory was too small for the factory image.
4. **Set the password with the keyboard layout you will log in with.** Our first one was not accepted; Num Lock was the suspect.

## Boot slots
1. Each boot not marked successful spends one of 3 tries. At 0 the phone goes to slot A, and stock's first boot can wipe the
   Linux install. `fastboot --set-active=b` resets the count.
2. Read `slot-retry-count` before every boot and write it down.
3. The `devinfo` layout version changes with the bootloader. Decode a backup copy on the laptop before any write.

## Debugging a flaky link
1. **Watch from the side that can see it.** The phone logged nothing; the laptop's kernel log had the signal errors.
2. **Compare with the board's own stock device tree**, not only the chip's. Google publishes it, and the 7a's values differed
   from its siblings'.
3. **Change one thing, fix the pass mark first, then put the old version back.** The control made the result worth sending.
4. Say what is not ruled out. "Cable ruled out" was claimed too early here.
5. Lost pings are not a lost link. Check the USB log and what else is using the link.

## Checking what is switched on
1. **`systemctl is-enabled` says "disabled" for units the package itself links in** (`/usr/lib/systemd/system/*.wants/`). Use
   `systemctl show -p WantedBy <unit>` and the journal of earlier boots. We nearly "fixed" two services that already ran.
2. **A driver being installed does not mean it loads.** Check for a `blacklist` line in `modprobe.d` first.

## Candidates for reusable tools (PROPOSED, Claude)
1. A script that resets the tries, flashes one boot image, boots and checks SSH. Ours works for the 7a only.
2. A checker that compares the stock `dtbo` with what the Linux driver sets. It would have found the USB bug on paper.
3. A link test that logs drops, signal errors and pings for a set time.

## 2026-12-16
- **`bin/omamobile` builds in Docker and mounts only `KERNEL_BASE`.** With the kernel outside `~/omamobile-kernel`, set `KERNEL_BASE` to its parent, or make fails with "No rule to make target 'defconfig'".
- **Overlays come from `device/<codename>/device.conf` (`DTB_OVERLAYS`).** An exported `DEV_DTB_OVERLAYS` is overwritten. Check the "DTB overlays:" line in the images log before copying a set.
- **`images` doesn't pack modules.** Run `bin/omamobile modules`, then unpack `modules-<release>.tar.zst` into `/lib/modules` on the phone and run `depmod`. The archive is relative to `/lib/modules`.
- **A header change such as `swiotlb.h` rebuilds every module**, about 25 minutes on this laptop.
- **A restricted pool needs room for the driver's largest coherent buffer, not only the firmware loader's.** ath11k's link descriptor banks are 2 MiB. Read the counters in `/sys/kernel/debug/swiotlb/<pool>/` to size the pool; mainline ath11k keeps about 54 MiB resident.
- **Test a peer's script on the phone before installing it.** A script that passes `bash -n` can still miss its own error text.


## Making bring-up permanent (2026-12-16)
- **Look at the sibling phone's package before writing a boot service.** The Pixel 7 already had hang-safe start scripts for the same audio chip and Wi-Fi slot; ours needed only another driver name and one more step.
- **Hang-safe start:** write a marker, touch the hardware, remove the marker. A boot that hangs is skipped next time instead of looping.
- **Check the fallback still works.** The undo kernel's driver files had been cleaned off the phone. `phone flash` now installs them if missing.
- **A test that can't fail proves nothing.** The "can restart to the bootloader" check matched a folder that is always there.
- **Timed sleep needs nobody:** `rtcwake` sets the clock alarm, `systemctl suspend` sleeps through the normal path.

## Maintainer asks (keep these)
- **Every test report names the exact kernel: `uname -r` of the running kernel** (derekross on omamobile#1488, 2026-12-17), plus the package versions
  involved. It ties the result to the device-tree nodes that kernel carries. Our standing format: kernel, package versions, what ran, what it printed,
  what was not tested.
- A maintainer may push a small fix onto our PR branch; don't push over it, fetch first.
- Evidence for a modprobe or boot change that the maintainer called "exactly what I'd want": a three-way test (on, off, by hand) with the same
  kernel in each row.

## 2026-12-18: the first unplugged run (MEASURED)

- A service that watches "is a computer connected" must not trust the USB gadget state alone: `/sys/class/udc/*/state` stayed `configured` after the cable was pulled, so `usb-stay-awake` kept Stay awake on for 7 hours and the phone never suspended. Check a charger supply's `online` too.
- Without suspend (screen off, Wi-Fi up, Stay awake on) the 7a drew 490 to 550 mA and went from 100% to 16% in 6 hours, flat at about 14% an hour, and died after about 7 hours. The #867 floor run (screen off, awake) gave a median 462 mA over 12 samples, 621 interrupts/s.
- To see why sleep is refused, read `journalctl -u omamobile-sleepd` (or grep `omamobile-sleepd`): it prints the first reason ("Stay awake is on", "an SSH session is open", "a sleep inhibitor is held", ...). The 10-minute indoor GPS run overlapped the first 10 minutes of the baseline settle wait; the floor samples came after it ended.
- **Check the builder's own checkout.** `scripts/build-set` reads `kernel/configs/omamobile.config` and `bin/omamobile` from `upstream/wt-omamobile-tonight`, not from `upstream/omamobile`. It had fallen 35 commits behind `main`, so every set lacked config lines upstream had added (the MIF driver among them). Merge `upstream/main` into it now and then, and when a module upstream says exists isn't built, look there first.
- **Two sets with the same kernel commit have the same release string**, so `phone flash` keeps the modules already on the phone. Replace `/usr/lib/modules/<release>` with the new `modules-<release>.tar.zst` when only the config changed.


## A phone that "died" had only used up its boot tries (2026-12-22)
Symptom: after days on Linux the phone sat in stock Android recovery on slot A, looked dead, then booted Linux but hung. Cause, read from the phone's own journal and `omamobile-bootctl dump`: slot B is never marked successful on this bootloader (`devinfo` 3.19, upstream #804, `omamobile-boot-success` refuses to write), so **every boot spends one of slot B's 3 tries**. Three reboots (a flash plus two restarts, here after the battery ran flat in sleep on 2026-12-19) and the bootloader falls back to slot A. Nothing was corrupted: the image on slot B was intact and `phone flash home` booted it. The flat battery was real but separate (it ran from 100% to 3% awake on battery overnight, then slept at 3%).
Check any time: `phone tries`. Refill: `phone tries reset` (restarts into the bootloader, selects slot B, boots). Do it before a long unattended stretch if fewer than 2 are left. The real fix is the #804 write, which waits for the maintainer and is owner-run.
