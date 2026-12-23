# Next time with the phone

Status: 2026-12-22, 20:30. Replace this page each time, don't append. Test results and pass rules: [TESTS.md](TESTS.md). Commands for a weekend alone: `WEEKEND-RUNSHEET.pdf`.

**Where the phone is (2026-12-22, 20:30):** booted and working on set 20 (`20-rebased`, kernel `g2b4ead647c76`), slot B, all `phone test` checks PASS. Set 19 is the known-good fallback (`phone flash home`).

**Why it looked dead (found 2026-12-22):** nothing was corrupted. Slot B is never marked successful on this bootloader (upstream #804), so every boot spends one of its 3 tries, and after three reboots the bootloader falls back to stock recovery on slot A. Check with `phone tries`; refill with `phone tries reset`. Details in `docs/LESSONS.md`.

## 1. If it is in stock recovery again (10 minutes, you hold the buttons once)
1. Plug the phone into the laptop. Hold **Power + Volume Down** until the bootloader screen shows.
2. `phone flash home` (now flashes set 19, `19-fingerprint`). It resets the boot tries, writes slot B only and boots it.
3. `phone test`. Good: Wi-Fi, sound, microphone, battery gauge, Bluetooth all PASS, kernel `…-g307c6e892976`.
4. Lock screen stuck again: `phone reboot`, then `phone unlock`. If it dies twice, `phone logs` and tell Claude; don't keep rebooting.
5. After this the buttons are not needed again: `phone flash …` restarts into the bootloader by itself.

## 2. The rebased kernel (set 20, built and booted 2026-12-22)
Every commit we carry, on top of today's upstream `omamobile` (65a31966a): the Wi-Fi board branch, display, GPU, USB tuning, haptics fallback, the swiotlb test limits and the AoC/Trusty/PCIe prerequisites. Two of our commits landed upstream meanwhile (reboot reason, modem node) and dropped out.
1. Flashed and tested 2026-12-22: every `phone test` check passes. Longer tests (3 to 11) not run on it yet.
2. Anything worse than set 19: `phone flash home` puts set 19 back. Write what differed in `docs/TESTS.md`. Branch: `test/lynx-2026-12-22`, local only.

## 3. Things to test, in the order they cost you effort
| # | Test | Needs you | Good result |
|---|---|---|---|
| 1 | `phone test`, `phone status` after each flash | nothing | all PASS, kernel version as expected |
| 2 | Wi-Fi, plain boot (kernel #255 asks for this): a set with no Wi-Fi overlays, PCIe off, nothing reserved, Bluetooth as before | nothing | boots, no ath11k lines, no memory reserved |
| 3 | Wi-Fi, bench boot: set with the pool overlay | nothing | pool assigned to `ath11k_pci`; ath11k stops at the allocation limit (expected, per the maintainer) |
| 4 | #254's three PCIe commits alone, on today's `omamobile` | nothing | boots; needed before #254 can land |
| 5 | Fingerprint: `fprintd-enroll logan`, `fprintd-verify logan` | your finger, 3 minutes | enroll completes, verify matches |
| 6 | eSIM: `phone esim add` with an activation string, then `phone sim slot on` / `esim`, see `docs/ESIM-DAY.md` | the string | registration state, not only SIM state |
| 6b | Plan choice: ask carriers the five questions in `ESIM-DAY.md`; optionally activate a line on the Pixel 9 first and note its settings in `private/` | you | a carrier that gives a raw activation code for the 7a's own chip |
| 7 | GPS outdoors: `phone-gps start 8` then `result` | you outside | fix with satellites in view |
| 8 | Microsoft Authenticator: sign in, code, push | your account | code shows; push is expected to need Play services |
| 9 | Sleep soak with Wi-Fi up: 50+ `rtcwake -m freeze` cycles of 60 s, plugged in, then some unplugged. Another 7a owner (js-surya, #36) saw 3 resets in a few dozen sleeps, from ath11k failing to power up in resume; our 13 of 13 is a smaller sample | nothing | 0 resets; any reset: `Reboot reason` in the bootloader and ramoops |
| 10 | Newer upstream packages (`omamobile-device-lynx` 0.2.17, `modem-sit` 0.3.59, sitd waits for CP ONLINE, #1540): update the phone's packages and rerun tests 1, 5, 6 | nothing | no regressions |
| 11 | Memory-clock A/B, Android soak, USB state with the cable out | see the PDF, section 7 | numbers for upstream #1210, #767, #1457 |

Nothing in 2 to 4 needs new commands from you: Claude builds the sets (`plain` and `bench` are not built yet) while you are at work.

## 4. Upstream, waiting
- Kernel #255 (Wi-Fi board node, handed to you by the maintainer and Chris Gray): branch `lynx-wifi-board` is built locally. **Not accepted, nothing posted**, by your decision on 2026-12-22 until the phone works. Needs your Signed-off-by and boots 2 to 4 above.
- Kernel #429 (USB tuning): open, nothing to do. Omamobile #1210, #767, #1457: comments wait on tests 11.
- OnePlus 15 (CPH2749): the ChatGPT branches are merged into `main` (`docs/ports/infiniti.md`, `scripts/port-audit.py`, `scripts/port-replay`). Offline only; no device.

## If something is wrong
- `phone test` names what failed. `phone logs` saves the evidence.
- Wi-Fi and sound off at boot: `phone boot off`. Back to upstream's own kernel: `phone flash undo`.
- A hardware start that hangs is skipped on the next boot by itself; `phone test` then says so.
- Never: "Factory data reset", relock, flash bootloader/radio/modem partitions, unsuffixed `fastboot flash`.
