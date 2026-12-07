# Two-device plan and OEM unlock eligibility

Recorded 2026-12-06 from maintainer reports; not independently tested.

## Device A — existing Pixel 7
- Previously used by the maintainer; carrier/SIM unlocked according to the earlier report.
- OEM unlocking switch is grayed out. Actual bootloader state, carrier of origin, SKU, management status and eligibility response are not yet verified.
- Keep as a separate stock Android reference and OEM unlock eligibility research target.

## Device B — incoming Pixel 7
- Second Pixel 7, expected but not yet received.
- Intended Omamobile (Arch/Omarchy-derived mobile Linux) development bench.
- OEM unlock eligibility is not yet confirmed. Do not equate carrier unlock with bootloader unlock.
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

Compare the two devices' public build information and documented eligibility behavior when Device B arrives. Keep hypotheses distinct from observations. Public AOSP OEM Lock service/HAL documentation, carrier provisioning documentation and published Tensor/Android verified boot research are useful for understanding the architecture and its trust boundaries. No public reliable method for permanently carrier-restricted Pixel 7 unlocking was established in the preceding discussion; this is not an exhaustive current survey. Do not treat a restriction as a bug, attempt to circumvent authentication or device-management controls, or assume firmware flashing changes eligibility.

## References
- https://source.android.com/docs/core/architecture/bootloader/locking_unlocking
- https://grapheneos.org/install/web
- https://developers.google.com/android/images
- https://github.com/derekross/omamobile

## Separation
Do not block Device B Linux research on Device A's eligibility investigation. Preserve Device A's stock reference as long as useful. Never publish device identifiers or account information; this repository is public.
