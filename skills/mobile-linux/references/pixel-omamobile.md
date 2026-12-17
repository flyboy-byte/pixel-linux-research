# Commands: Pixel 7a + Omamobile

Verified 2026-12-15/16. Upstream moves daily; its docs win.

## Reach the phone
```sh
ssh root@172.16.42.1                                   # USB network; the laptop side is 172.16.42.2/24
systemd-run -q --pipe -M <user>@ --user <command>      # run something in the phone user's session
journalctl -k -f | grep -E 'usb 1-1|usb1-port'         # watch the link from the laptop (your port may differ)
```

## Build (from the omamobile checkout)
```sh
export WORK=<workdir> DEVICE=lynx KERNEL_BASE=<dir containing linux/>
bin/omamobile kernel        # Image + device trees
bin/omamobile images        # boot images in $KERNEL_BASE/out/images
cat $KERNEL_BASE/out/include/config/kernel.release     # must match /usr/lib/modules on the phone
```

## Flash slot B (phone in the bootloader: Power + Volume Down)
```sh
fastboot getvar product                  # lynx, or stop
fastboot getvar slot-retry-count:b       # write it down
fastboot --set-active=b                  # resets the tries to 3
fastboot flash boot_b boot.img
fastboot flash vendor_kernel_boot_b vendor_kernel_boot.img   # only when the device tree changed
fastboot reboot
```
Always name the slot (`_b`). Stop if any write fails, and do not reboot.

## Check a phone
```sh
tools/phone-smoke                        # read-only report, fit to paste into a PR
tools/nv-backup -d lynx <dir>            # radio/calibration backup; private
systemctl --failed
```

## Check a kernel PR
```sh
tools/kernel-pr-check -C <kernel tree> --build <outdir> --merge upstream/omamobile <branch>
```
Needs clang, lld and `dtschema` + `yamllint` (a venv is fine).

## Phone UI from SSH
- Stay awake: `omarchy-toggle-idle stay-awake` / `allow-idle`, run as the phone user.
- Screenshots `grim`, typing `wtype`, windows `hyprctl`, audio `wpctl status`, all in the phone user's session.
