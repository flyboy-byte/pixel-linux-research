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


## The tray SIM stays in; how the eSIM gets used (2026-12-18)
Leaving the deactivated tray SIM in is fine for adding a profile: the eUICC is separate and `phone esim add` works with the tray occupied. Using the eSIM is the open part. The modem has two SIM stacks; sitd talks only to stack 0, which is the tray. Upstream's #1207 adds `sim_slot` (tray, esim or auto) and maps the chosen one onto stack 0 before the SIM wait. Read in the PR's code (`bringup.slot_target`): **`auto` takes the tray whenever it reports a card present, and a deactivated SIM still reports present**, so with the tray SIM in, `auto` keeps the dead SIM. Use `esim`, or take the tray SIM out. The PR is still open; its diff, adapted to our installed 0.3.56, is in `private/patches/1207-for-0.3.56.diff` (the one hunk that failed to apply was redone by hand: the 10 s re-check inside the SIM wait).

Order, with the commands (all read-only until `add`):
1. `phone esim add 'LPA:1$...'`, then `phone esim status` (note the last four digits), then `phone esim enable LAST4`.
2. `phone sim slot on` (backs up the originals to `/root/orig-0.3.56`, applies #1207), `phone sim slot esim`, `phone esim off` (reboots).
3. After the reboot: `phone sim status` (starts the modem, read-only check). The slot choice happens when sitd starts, not in a probe: `phone ssh`, then `systemctl start omamobile-sitd` and `journalctl -fu omamobile-sitd`. Look for "SIM slots: this stack now uses the eUICC" and then the registration lines. This is the real network attach with the profile. Stop reading with Ctrl-C; do not use `phone esim` or `phone sim` while sitd runs, and a second sitd start on one modem boot is not supported (reboot first).
4. Data: `systemctl start omamobile-sit-data` (it needs sitd), then `ip -br addr show rmnet0` and `ip route`. Untested on the 7a.
5. Undo: `phone sim slot off` (stock files back), `phone esim disable LAST4`, reboot.
Tested so far: the patch applies, the slot logic picks the tray for `auto` and the eUICC for `esim` on a fake two-slot input, and `slot off` restores the stock files (pacman reports 0 altered). Not tested: any real profile.

## Choosing a plan, and the Pixel 9 idea (2026-12-22)
**Why a Pixel 9 helps, and what it can't do.** An eSIM profile is bound to the eSIM chip (EID) it was installed on. It cannot be copied from the Pixel 9 to the 7a, and an activation code works once, so scanning it on the Pixel 9 uses it up. The 7a needs its **own** activation, issued for its own chip. The Pixel 9 is useful for the other half: activate a line there, then read the settings the carrier uses (data and calling settings, IMS) and note them in the private notes (`private/`, never the repo or a post), because Linux will need the same ones.
**What to ask a carrier before paying** (a plan only works here if it answers yes to the first two):
1. Can I get the eSIM as a raw activation code (`LPA:1$...`, or the SM-DP+ address plus code), not only a QR code scanned inside your app? A QR code is the same text; ask whether it can be shown or emailed as text.
2. Can you reissue or swap the eSIM on the same line for a different device's chip? Is there a fee, and does the old one stop working?
3. Does a profile need the carrier's app to activate, or only to manage?
4. Is data-only allowed, is the phone unlocked-device friendly, and is the SIM tied to an IMEI at activation? (The 7a reports its own.)
5. Does the plan include VoLTE/IMS on a device you don't list? Calls and SMS need it; data does not.
**Order, cheap to expensive:** (a) a data-only prepaid eSIM from a seller that publishes the manual code, (b) a line activated on the Pixel 9 and swapped to the 7a, (c) a long-term plan once (a) or (b) shows registration and data on Linux.
**Not decided:** the carrier. Nothing is bought by Claude; Logan decides and pays. Public guides name US Mobile, Tello and travel eSIM sellers; none was confirmed to hand out the raw code (2026-12-22 search), so the questions above are the test.
