# Test plan for the Pixel 7a

Status: 2026-12-16. Each test has its pass rule written before it runs. Results go here with a date, failures included.
After every kernel flash or package update: `phone test` (about 10 seconds), then the two marked **again**.

## Passed
| Test | Pass rule | Result |
|---|---|---|
| Cold start, no commands **again** | All of `phone test` ok | PASS 2026-12-16, 2 of 2 (one through the bootloader with no buttons). First one: audio chip at 5.0 s, Wi-Fi interface at 6.8 s |
| Timed sleep and wake **again** (`phone test sleep 10 30`) | Every cycle sleeps; Wi-Fi within 30 s, audio chip and Bluetooth up | PASS 2026-12-16: 13 of 13 (3 of 20 s, 10 of 30 s), Wi-Fi back in 5-7 s. On the cable, woken by the clock |
| Restart to the bootloader, driver on and off | On reaches it, off does not | PASS 2026-12-16: on 2 of 2, off goes back to Linux, one kernel |
| Vibration across sleep, with linux-omamobile#427 | Stop sent before sleep, nothing after the wake | PASS 2026-12-16. Our daily kernel lacks #427 and fails this; take it when it merges |
| Microphone after sleep | Records sound | PASS 2026-12-16 (quiet room, level only) |
| Keyboard size after a restart | 1.0 | PASS 2026-12-16. The 1.9 came from our own `keyboard-setup`; fixed |

| Display without the skip-DVFS commit | `phone test` all ok, DECON binds, nothing deferred | PASS 2026-12-17 (`7-dvfs-test`), posted on #202 |

## Claude runs these alone
| Test | Pass rule | Why |
|---|---|---|
| 5 restarts in a row | 5 of 5 pass `phone test` | One good start is not proof. Slot tries: reset in the bootloader first |
| 100 sleeps of 60 s (about 2 h) | 100 of 100; Wi-Fi pool never full | Long-run leaks in Wi-Fi or the audio chip |
| Wi-Fi load for 1 h | No errors in the kernel log, pool use flat | The pool has about 10 MiB spare |

## Logan is needed
| Test | Pass rule | Needs |
|---|---|---|
| Night, unplugged, auto-sleep on | Phone answers in the morning; drain recorded | One night. Another 7a lost about 500 mA asleep without the panel driver, so any number is useful |
| Second night, auto-sleep off | Drain recorded | One night. The pair shows what sleep saves |
| Power baseline, recipe from omamobile#867 | 12 samples, screen off, battery only | About 30 minutes unplugged, then Claude |
| Power-button sleep, unplugged | Wakes on the first press, 10 of 10 | 5 minutes |
| Earbuds: music, then dictation | Music stays on music quality | Earbuds |
| File from the Pixel 9 | Arrives in Downloads | Pixel 9 |
| Interface previews #582 #553 #1444 #1003 #1006 #1007 | Each does what its PR says | 5 minutes |

## Android (Waydroid), 2026-12-17: first run on the 7a (MEASURED)
- `omamobile-waydroid check`: every kernel and GPU line ok (Panthor render node). Installed `omamobile-waydroid` 0.1.6 from the phone's repo, `init` fetched the LineageOS 20 (Android 13) images, 2.4 GB, in about 2 minutes.
- Container and session run; Android's lock screen and Settings draw on the GPU; ping from inside Android: 3 of 3, 25 ms.
- Windows: with `multi_windows` each app is its own window and `phone.lua` maximizes it, but Android draws at its own small size in the corner (upstream plan W8, not ours to fix first). Full-screen mode (`waydroid show-full-ui`) fills the screen.
- The session must run as a user service (`systemd-run --user`), not from an ssh command, or it stops when that command ends. `phone android on` does this.
- Not tested: an app that needs the GPU hard, sound, the keyboard bridge, touch accuracy, battery cost.
