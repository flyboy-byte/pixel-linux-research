# Two-device plan and OEM unlock eligibility

Recorded 2026-12-06, updated 2026-12-14, from maintainer reports; not independently tested.

## Device A — existing Pixel 7
- Previously used by the maintainer; carrier/SIM unlocked according to the earlier report.
- OEM unlocking switch is grayed out. Actual bootloader state, carrier of origin, SKU, management status and eligibility response are not yet verified.
- Keep as a separate stock Android reference and OEM unlock eligibility research target.

## Device B — Pixel 7a (`lynx`)
- Received, per maintainer report 2026-12-14, and identified by the maintainer as a Pixel 7a. Earlier notes expected a second Pixel 7 (`panther`). Read over adb on 2026-12-15 (no serial recorded): `lynx`, Pixel 7a, Android 17 build `CP3A.261005.002.A1`, patch 2026-10-05, bootloader `lynx-17.0-15902555`, baseband `g5300q-260604-260807-B-16036236`, running from **slot B**, bootloader locked, verified boot green. The other slot's bootloader version is unread.

Read-only fastboot queries, 2026-12-15 (Device B, nothing written, phone rebooted to Android afterwards):

| Query | Result |
| --- | --- |
| `unlocked` / `secure` | no / yes |
| `flashing get_unlock_ability` | **1** (standard unlocking currently allowed) |
| `current-slot` | b |
| slot A: successful / unbootable / retry | yes / **yes** / 2 |
| slot B: successful / unbootable / retry | yes / no / 2 |
| `slot-fastboot-ok` A / B | no / yes |
| `partition-size` boot, init_boot | 0x4000000, 0x800000 (match the lynx descriptor) |

Slot A is marked unbootable, so what is on it is unknown. Do not `--set-active=a` until that is understood.
- Never use `panther` or `cheetah` images on it: display panel, touch controller and Wi-Fi/Bluetooth chip all differ.
- Intended Omamobile (Arch/Omarchy-derived mobile Linux) development bench.
- The OEM unlocking toggle can be switched on (maintainer report, 2026-12-14). `fastboot flashing get_unlock_ability` has not been run. Do not equate carrier unlock with bootloader unlock.
- Use this device for Linux bring-up and upstream contributions once ownership, exact variant and eligibility are verified.

## Device A investigation

A grayed-out toggle is a symptom, not a diagnosis. Candidate explanations: pending online provisioning, original carrier restriction (notably Verizon), device administration policy, or another setup/state issue. Distinguish carrier/SIM unlock, OEM unlock eligibility, and actual bootloader lock state.

Record exact Android build, security patch, model and bootloader version; omit serial, IMEI, account information and private logs. Confirm ordinary setup is complete, internet access is available, and the phone is not under another party's management. Check original carrier through purchase records and ask Google or the carrier about supported OEM unlock eligibility. Do not remove management without authorization.

With operator approval, enter fastboot and query documented status:
```sh
adb reboot bootloader
fastboot getvar unlocked
fastboot flashing get_unlock_ability
fastboot reboot
```
These queries do not unlock or erase the phone. Rebooting interrupts normal operation. An eligibility value of 0 means standard unlocking is currently disallowed, not proof of why or whether it is permanent. If a supported eligibility path becomes available, standard unlocking requires explicit approval and normally wipes user data.

Compare the two devices' public build information and documented eligibility behavior, allowing for their being different models. Keep hypotheses distinct from observations. Public AOSP OEM Lock service/HAL documentation, carrier provisioning documentation and published Tensor/Android verified boot research are useful for understanding the architecture and its trust boundaries. No public reliable method for permanently carrier-restricted Pixel 7 unlocking was established in the preceding discussion; this is not an exhaustive current survey. Do not treat a restriction as a bug, attempt to circumvent authentication or device-management controls, or assume firmware flashing changes eligibility.

## References
- https://source.android.com/docs/core/architecture/bootloader/locking_unlocking
- https://grapheneos.org/install/web
- https://developers.google.com/android/images
- https://github.com/derekross/omamobile

## Separation
Do not block Device B Linux research on Device A's eligibility investigation. Preserve Device A's stock reference as long as useful. Never publish device identifiers or account information; this repository is public.
