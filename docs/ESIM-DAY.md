# The eSIM day: steps for when a profile is chosen

Last updated 2026-12-18. Nothing here has been run with a real profile. What is measured: the 7a's eSIM chip answers through the modem and holds no profiles (RADIOS.md, "eSIM chip, read only"). Buying a plan is the owner's decision and happens last.

## Already in place on the phone (2026-12-18)
- `lpac` 2.3.0 installed (built on the phone from upstream's `packages/lpac`, commit `2b8cfbc`) and `omamobile-esim` from `omamobile-modem-sit` 0.3.56.
- `phone esim status`: starts the modem if needed, prints the chip's version and free memory and the stored profiles, with the EID hidden and each profile shown by the last four digits of its ICCID only.
- `phone esim add 'LPA:1$...'`: sends the carrier's activation string to the phone over ssh's input (never in a command line, a log or this repo), lets lpac show the profile and asks before loading it. It does not enable it.
- `phone esim enable|disable|delete LAST4`, `phone esim off` (reboot to power the modem down).

## The steps
1. **Choose the plan** (owner). Check the carrier supports eSIM download by activation string or QR, and note whether it ties the profile to the phone's EID (the carrier may ask for it: read it from the chip with `omamobile-esim chip info` on the phone, privately; never paste it into the repo or an upstream post).
2. **Get the activation string** (`LPA:1$server$code`, or the QR scanned into text). Treat it as a password: a profile code usually works once.
3. `phone esim status`: free memory is above the profile size (typically a few tens of KB), no profile conflicts.
4. `phone esim add '<string>'`: read what lpac shows (provider, name), answer yes. The profile is stored, disabled.
5. `phone esim enable LAST4` (refresh on). The modem sees it at once.
6. **Data:** `omamobile-sitd` has to take the eSIM instead of the tray. That is derekross/omamobile#1207 (the `sim_slot` mapping), open; test it on the 7a with the profile only after it lands or on its branch. Stop at the first failure and record it.
7. `phone esim off` when finished: sitd can't be started a second time on one modem boot.

## If it goes wrong
- `phone esim disable LAST4` puts the tray (or nothing) back; the chip keeps the profile.
- `phone esim delete LAST4` removes it. A deleted profile can't be downloaded again with the same code: the carrier has to issue a new one.
- Nothing here touches the radio or calibration partitions; the modem runs on RAM copies.

## What to record afterwards (public: no identifiers)
Kernel `uname -r`, package versions, whether the profile downloaded, enabled and registered, whether data flowed, and what sitd logged on failure. Not recorded: carrier name, APN, phone number, ICCID, EID, activation string, IP addresses.


**Checked again 2026-12-18 on set 19:** `phone esim status` starts the modem, reaches the eUICC (profile version 2.3.1, 870 KB free) and reports 0 profiles. Everything up to `phone esim add` is ready; it needs only an activation string from the owner.

For the modem and SIM state before and after enabling a profile: `phone sim status` (read-only; retries the lost first request) and `phone sim watch 10`. Both print state numbers only.
