# Next time with the phone

Status: 2026-12-23, 08:30. Replace this page each time. The full checklist is [PLAN.md](PLAN.md).

## For whoever is at the phone (one job, 30 seconds)
The phone is stuck after a test kernel and does not answer the laptop. The laptop is waiting for it and fixes it by itself.
1. Leave the phone plugged into the laptop, and leave the laptop on and open.
2. Hold **Power and Volume Down** together until a screen with **Fastboot Mode** appears. If nothing happens, keep holding about 15 seconds.
3. Let go. **Touch nothing else.** Within a minute the screen changes by itself and the phone starts.

## Then (Claude, nothing needed from anyone)
1. Set `20-rebased` is flashed by the waiting command; check `phone test` and `phone tries`.
2. PLAN.md B1, B3, B2, B4 on set 20.
3. A1: `phone flash 22-254-usb`, report on #254. A2: sets 23 and 24. A3: set 25.
4. If the waiting command is gone (laptop rebooted or 12 hours passed): `PHONE_FLASH_WAIT=43200 phone flash 20-rebased`, before the buttons are pressed.
