# Pixel 7a + Omamobile: commands

Checked 2026-12-25. Upstream moves daily; its docs win. `phone` is `~/projects/phone/scripts/phone`.

## Day to day
| I want to | Run |
|---|---|
| Know if everything works | `phone test` |
| See the screen, unlock it | `phone screen FILE`, `phone unlock` |
| Get a root shell | `phone ssh` (over USB) |
| Run something as the phone's user | `phone run CMD` |
| Swap one driver without flashing | `phone mod FILE.c` |
| Build, flash, boot and test a kernel | commit it, then `phone try NAME` |
| Go back | `phone flash SET`; no name lists them |
| Put our scripts and services back | `phone setup` |
| See what changed upstream | `phone upstream` |

Calls and texts: `phone-cell-boot.target` (our phone-fixes package) starts the modem and `omamobile-sitd` at boot; by hand, `systemctl start --no-block omamobile-sitd`. Restarting `omamobile-sitd` while it holds a data connection can fail ("unresolved bearer ownership"): restart the phone. The modem's software starts once per boot; to start it again, restart the phone.

## Build by hand (from the omamobile checkout)
```sh
export WORK=<workdir> DEVICE=lynx KERNEL_BASE=<dir containing linux/>
bin/omamobile kernel && bin/omamobile modules && bin/omamobile images
cat $KERNEL_BASE/out/include/config/kernel.release     # must match /usr/lib/modules on the phone
```
- `images` doesn't pack the modules: unpack `modules-<release>.tar.zst` into `/lib/modules` and run `depmod`.
- Device tree overlays come from `device/lynx/device.conf`. Look at the "DTB overlays:" line in the log.
- Two builds of the same commit share a release name, so changed settings alone don't bring new modules along.
- Merge upstream into a long test branch instead of rebasing: many commits add to the end of the same `.dts`.
- Swapping `mhi` or `ath11k` needs the matching `qrtr-mhi` too. A mixed set resets the phone.

## Flash by hand (bootloader: Power + Volume Down)
```sh
fastboot getvar product                  # lynx, or stop
fastboot --set-active=b                  # also refills the 3 boot tries
fastboot flash boot_b boot.img
fastboot flash vendor_kernel_boot_b vendor_kernel_boot.img   # when the device tree changed
fastboot reboot
```
Always name the slot. If a write fails, don't reboot.

## If the phone doesn't come back
1. Wait 2 minutes. The watchdog may restart it.
2. Unplug and replug the cable once.
3. Hold Power for 30 s, then press Power.
4. Hold Volume Down and add Power, keep both for 20 s: the bootloader. Then `phone flash` the fallback that `docs/STATUS.md` names.
5. **It shows Android recovery:** usually the boot tries ran out and nothing is broken. Go to the bootloader and run `fastboot --set-active=b`. Don't start stock Android; its first boot can wipe the Linux data.

This bootloader can't mark slot B as good (#804), so each boot spends a try. `phone tries` shows them, `phone tries reset` refills.

## Sound
Start the units, not the tools: `omamobile-earpiece@on` and `@off`. If the speakers mute themselves: `systemctl restart omamobile-speaker-protection`.
