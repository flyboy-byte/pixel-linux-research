# Next time with the phone

Status: 2026-12-16, 23:00. Replace this page each time, don't append. Test details and pass rules: [TESTS.md](TESTS.md).

**No commands are needed after a restart any more.** Microphone, Wi-Fi, Bluetooth, vibration and the restart-to-bootloader driver
come up by themselves in about 7 seconds. Check any time with `phone test`.

## Before bed (2 minutes)
1. `phone test night start`
2. Unplug the phone, lock it, leave it.
3. In the morning, before plugging in: `phone test night result`

## By hand, when you feel like it (10 minutes, any order)
| Try | Good result |
|---|---|
| Press Power to sleep the phone, wait a minute, press Power | Wakes at once, Wi-Fi back within about 7 seconds |
| Open Foot (terminal), tap the text area | The Esc/Tab/Ctrl row is above the keyboard |
| Edge swipe inside the app drawer; swipe up on the notification card | Back one step; the shade closes |
| Dictate with music playing on the earbuds | Music keeps its quality. If it turns to phone-call quality, that is omamobile#833's bug: tell Claude |
| Dictate with Wi-Fi off | A clear message, nothing stuck |

## If something is wrong
- `phone test` names what failed. `phone logs` saves the evidence.
- Wi-Fi and sound off at boot: `phone boot off`. Back to upstream's own kernel: `phone flash undo`.
- A hardware start that hangs is skipped on the next boot by itself; `phone test` then says so.
