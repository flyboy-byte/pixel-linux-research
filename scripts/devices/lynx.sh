# Device B, Pixel 7a. Read by scripts/phone and scripts/build-set; another phone gets its own file (PHONE_DEVICE=<name>).
PRODUCT=lynx                                  # what fastboot must answer before anything is written
LABEL="Pixel 7a"
LAN_NAME=logan-phone.local
SETS=$repo/upstream/work/tonight              # prepared image folders
HOME_SET=19-fingerprint                    # the set for daily use (set 19, 2026-12-18: Wi-Fi pool, audio, gauge, fingerprint, modem; restarts into the bootloader by software)
# Every kernel we build must keep the phone reachable and recoverable from the laptop: the 7a's own USB tuning (kernel #429; without it
# the USB link can fail and only the buttons help) and the reboot-reason node (restart into the bootloader by software). build-set
# refuses a tree whose history lacks any of these commit subjects. Checked by subject, so an upstream copy of a commit counts.
REMOTE_BASELINE=("phy: exynos5-usbdrd: add the Pixel 7a's high-speed tuning" "arm64: dts: exynos: google: gs201-lynx: use the board's USB PHY tuning" "arm64: dts: exynos: google: gs201-lynx: add the nvmem reboot reason")
UNDO_SET=0-undo                               # upstream's own kernel, known to boot
BATTERY=/sys/class/power_supply/max170xx_battery
CHARGER=/sys/class/power_supply/max77759-charger
VIBRATOR=cs40l26_vibra
TORCH=/sys/class/leds/white:torch
BOOT_UNITS=(omamobile-aoc omamobile-audio-mics omamobile-wifi)
KNOWN_FAILED="omamobile-boot-success.service"  # fails on this bootloader until omamobile#804 is settled
# Build: the kernel tree and the device-tree overlays the images carry
BUILD_ROOT=$repo/upstream/wt-omamobile-tonight
BUILD_KERNEL_BASE=$repo/upstream/kernel-tonight
BUILD_OVERLAYS="torch display aoc wifi wifi-pool gnss-pmic gnss-test modem-link-test modem-cpif-test modem-cpif-pktproc mif fingerprint"
# The boot image's rescue mode: a start that never reached SSH is followed by one that stays in the initramfs, with USB
# and SSH up. Needs phone-boot-ok.service on the phone and the disk label omamobile-root.
BUILD_CONF_EXTRA=("INITRAMFS_ROOT_LABEL=omamobile-root" "INITRAMFS_ROOT_MODE=persistent-development")
