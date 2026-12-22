---
name: mobile-linux
description: Screen new models offline, develop, debug and contribute mobile Linux on an Android phone (Omamobile on Pixel phones so far) - connect to the phone, change things without flashing, build and test a kernel, flash slot B safely, chase a hardware bug against the stock device tree, and send the result upstream. Use when working with a phone running or about to run mainline Linux, fastboot, boot slots, a device port, or a driver that works on one phone and not another.
---

# Mobile Linux development

Written from real runs on a Pixel 7a (`lynx`) with Omamobile, December 2026. Where a step is Pixel- or Omamobile-specific it says
so; check the project's own docs before applying it to another phone. The home repo is `~/projects/phone`: read its
`docs/STATUS.md` first, and `references/pixel-omamobile.md` here for commands.

## Route a new phone before using Pixel commands

For a candidate, shopping question or untested variant, start with
[the offline port workflow](references/port-screening.md). Use it even when no
phone is available. Keep access, OEM unlock, erase, reboot and install as
separate decisions. Without explicit owner authorization, use public sources
and host tests only. Never apply the Pixel slot procedure to a new board.
The worked example is [CPH2749](../../docs/ports/infiniti.md).

## Existing A/B bench rules after its recovery path has been verified
1. **Know which phone.** After access approval, check product, SKU, board ID and target together. A shared SoC product string is insufficient. Results and images don't carry between models.
2. **Know the way back before changing anything.** A known-good image on disk, and stock on the other slot. Never relock the
   bootloader, never flash an older factory image than the phone has run, never write bootloader, radio or calibration partitions.
3. **Back up radio and calibration data early** (`tools/nv-backup`). It is unique to the unit and private.
4. **Count boot tries.** An unmarked slot loses a try per boot and falls back to the other slot at zero; stock's first boot can
   wipe the Linux userdata. Stop when retries are low and review the board-specific recovery procedure before any slot change; no "crash it to get to fastboot" tricks until the slot can be marked successful.
5. **Get the owner's permission for device writes, and follow what they already granted.** Permission for one phone is not
   permission for another.

## Pick the cheapest way to make a change

| Change | How | Flash? |
| --- | --- | --- |
| Package, app | copy it over, `pacman -U` | No |
| Setting, script, UI | edit over SSH | No |
| Driver that is or can be a module | build the `.ko` for the running release string, `insmod` | No |
| Built-in kernel code | new `boot` image on the Linux slot | Yes |
| Device tree | the image that carries the DTB (7a: `vendor_kernel_boot`, plus `boot`) | Yes |

Check `/proc/config.gz` first. A missing feature whose parent is `=m` can often be added live.

## Debug loop for "this hardware misbehaves"
1. **Measure from the side that can see it.** A USB fault was silent on the phone and obvious in the laptop's `journalctl -k`.
2. **Read upstream first**: open and closed issues, open PRs, the device's notes. Someone may have it half solved.
3. **Compare with stock for this exact board**: the factory `dtbo`, and the vendor's published GPL device tree. Siblings on the
   same SoC can need different values.
4. **Write the pass mark down before the test** ("one connection for 10 minutes, no errors").
5. **Change one thing on the phone.** Keep the old image.
6. **Run the control**: put the old version back on the same cable and port and see the fault return.
7. **Rewrite the fix the way upstream wants it, then boot that exact code.** A test hack passing is not the patch passing.
8. **Log it** in the experiment record, including what was not tested and what is not ruled out.

## Sending it upstream
- Read the project's CONTRIBUTING and AGENTS files and run its own PR checker locally.
- Kernel work: binding, driver, device tree as separate commits; per-board data, never a machine check in shared code; show the
  other phones are unchanged; cite the vendor source for every magic number.
- **`Signed-off-by` belongs to the human.** The kernel's own rule (`Documentation/process/coding-assistants.rst`) is that an AI doesn't add it. The owner adds it, or tells Claude to add it for them (Logan did on 2026-12-18); never add it unasked. Credit the AI with `Assisted-by:`.
- Keep a PR draft until the exact branch has run on the phone. State what was not tested.
- A negative result, or "works on my unit too", is worth posting on the relevant issue.
- No serials, MACs, IMEIs, SSIDs, vendor blobs or raw logs in anything public.
- Use the `oss-contribute` skill for the PR mechanics if it is available.

## Traps already hit
- Stock Android updated itself before the install and moved to the Linux slot. Keep it offline, auto-updates off.
- A lost ping is not a lost link. Check the USB log and what else is using the link.
- A dev kernel can be replaced by a package update. Check the project's auto-write setting.
- `/tmp` in RAM is too small for factory images. Set `TMPDIR` to disk.
- A time without a date in a saved marker makes `journalctl --since` search the wrong day after midnight.
- A Bluetooth feature can need both a kernel option and a userspace daemon. Check both before promising it.

## Bringing up a new device
The stage list, evidence tags and lessons are in `~/projects/phone/docs/NEW-DEVICE.md`: identify, back up, compare with the nearest
supported sibling, first boot with a way in, subsystems cheap first, radios last (read-only before powered), one upstream PR per layer.
Name pins by label not number; nodes go in the kernel and overlays only enable them; test the unplugged case; merge rather than rebase
a stack of commits that all append to one file.
