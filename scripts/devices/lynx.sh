# Device B, Pixel 7a. Read by scripts/phone and scripts/build-set; another phone gets its own file (PHONE_DEVICE=<name>).
PRODUCT=lynx                                  # what fastboot must answer before anything is written
LABEL="Pixel 7a"
LAN_NAME=logan-phone.local
SETS=$repo/upstream/work/tonight              # prepared image folders
HOME_SET=19-fingerprint                    # the set for daily use (set 19, 2026-12-18: Wi-Fi pool, audio, gauge, fingerprint, modem; restarts into the bootloader by software)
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
BUILD_OVERLAYS="torch display aoc wifi wifi-pool"
