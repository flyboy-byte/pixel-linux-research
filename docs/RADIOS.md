# Wi-Fi, then the radios we don't have yet

Status: 2026-12-17. Replace this page as things change. Tags: MEASURED (we ran it on the 7a), DOCUMENTED (upstream's own files),
REPORTED (someone else's note, not run by us), UNKNOWN.

## Wi-Fi: already as fast as the laptop
- MEASURED, same 5 GHz network (channel 48, 80 MHz), same internet download from the phone and the laptop one after the other:
  both about 95-100 Mbit/s. The internet line is the limit, not the radio. Upload about 8 against 10. Ping 28 ms against 26 ms.
- MEASURED: signal -74 dBm on the phone, -70 on the laptop in the same spot. Phone sends at 144 Mbit/s (HE-MCS 1), the laptop at 432.
  A weak signal, not a driver fault. Better antennas aren't ours to fix.
- MEASURED: power save on adds about 7 ms to ping and saves "a fraction of a watt" (upstream's words). Upstream keeps it off on purpose
  (`wifi.powersave = 2` in its NetworkManager file). We keep it off too.
- Open: the radio's board file is the generic one (`board_id 0xff`, built by `board.py`); a 7a-specific one could change transmit power.
  6 GHz is listed by the chip but we never joined one. Both UNKNOWN until tested next to a stronger access point.
- Worth doing next: a same-spot test next to the router (does -74 hide a limit?), and 6 GHz if the router has it.

## What upstream already has (DOCUMENTED, checked 2026-12-17, upstream main `eb8e5c6a`)
The Pixel 7 Pro (`cheetah`) is the reference, and its modem is the same Samsung family as the 7a's (bootloader string `g5300q`).
| Function | Upstream state on the 7 Pro | Where to read |
|---|---|---|
| Calls, texts, mobile data | works on a Verizon SIM (VoLTE, SMS, data behind Wi-Fi), on by default | `device/cheetah/MODEM-PLAN.md`, `MODEM-CLIENT.md`, packages `omamobile-modem`, `omamobile-modem-sit` |
| GPS | works: first outdoor fix 2026-10-13, through Google's GNSS stack in a chroot behind GeoClue | `GNSS-PLAN.md`, package `omamobile-gnss` |
| Fingerprint, camera, sensors, NFC | have plans and packages | `FINGERPRINT-PLAN.md`, `CAMERA-PLAN.md`, `omamobile-sensors` |

How it fits together: the phone's modem runs Google's own modem firmware, started by stock helper programs (`cbd`, `rfsd`) inside a
RAM-only chroot made from the owner's own factory image; a Python program talks to it, and ModemManager shows it to the desktop.
The modem's saved settings partitions (`efs`, `persist`, `modem_a/b` and others) are never written from Linux.

## The 7a: what exists (REPORTED, FlorencioJP's lab branch, in French, not run by us)
His branch has parts for modem, GPS, NFC, sensors and camera on a 7a, built as out-of-tree modules and device-tree add-ons. His table
shows GPU, buttons, torch, battery, USB, charging, vibration and 39 sensor entries checked on his phone; modem, GPS, NFC and camera
are not in that table. So: the pieces are started, none is proven.

## Order, and what each needs from Logan
1. **Radio backup (any radio work).** Upstream's #1380 names the 7a's radio partitions. A read-only backup comes first; nothing here
   writes them. Needs Logan's yes before the first read.
2. **Sensors (screen rotation, light).** No SIM, no radio, lowest risk. Test his `sensors` part and upstream's `omamobile-sensors`.
3. **GPS.** Needs the factory image for the chroot (we have the 7a's firmware extract under `private/`) and a sky view; no SIM.
4. **Modem, no SIM (does it boot and answer).** Same code path as the 7 Pro's first steps; risk is the saved settings, hence step 1.
5. **Modem with a SIM (calls, texts, data).** Needs a SIM and Logan's yes; the carrier changes how long it takes.
Camera and NFC wait: both depend on pieces that aren't upstream yet.

## Do not redo
- Don't write our own modem or GPS stack: upstream's is working on the 7 Pro, and the job is to port it to `lynx`.
- Don't start anything that writes `efs`, `persist` or `modem_*`.
