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

### Android, same day, later: window size, cost, one crash (MEASURED on kernel `7.3.0-rc6-omamobile-push1-gf5f293f59a1e`, `omamobile-waydroid` 0.1.6, Waydroid 1.6.3, LineageOS 20 images)
- **F-Droid** (signing certificate checked against the fingerprint F-Droid publishes: `43238D51...CCAB`) installs with `waydroid app install`, opens, loads its catalogue over the internet.
- **Window size (upstream's W8):** Android opens each app as a small freeform window; Android's display itself is 1080x2136 and resizes with the focused window.
  `am task resize <task> 0 0 1080 2136` (run as root with `waydroid shell --`) makes the app fill the phone. Done by `phone-android-fit`, used by `phone android app <pkg>`.
  `am start --windowingMode 1` did not help (the display stays in freeform).
- **Cost with the phone on the cable:** container frozen (no Android window open): 0% CPU, 2.4 GB RAM held. Android open and idle: under 0.3% of one core, 2.2 GB RAM (of 7.4 GB).
  Waydroid freezes the container when nothing is showing. **Not measured:** power draw while an app is in use, and battery impact unplugged.
- **One crash seen:** SurfaceFlinger died once (logcat "ComposerService remote (surfaceflinger) died", 21:57:46 UTC) while I force-stopped and resized apps in quick succession.
  No tombstone, no SIGSEGV line found, Android recovered and the next launch worked. Upstream #767 reports SurfaceFlinger crashes about 6 an hour on the 7 Pro; this may or may not be the same. Needs a longer, plain-use soak before any claim.
- **Resize lessons (same kernel and versions):** (1) Android's display height follows its smallest open window (1068, 1134, 2136, 2268 seen), so reading `wm size` for the target size feeds the shrinkage back in. `phone-android-fit` takes the size from the maximized Android window on the desktop instead. (2) Permission dialogs (`waydroid.com.android.permissioncontroller`) are separate windows that take the one maximize slot on the workspace and tile the app: pre-grant `POST_NOTIFICATIONS` (`pm grant`) and dialogs stop stealing it. This is the "two Android windows shrink the display" problem from upstream #767, seen on the 7a too.
- **Soak started 2026-12-17 22:31 UTC** (F-Droid open, plain use, no force-stops): result to be recorded below, with `coredumpctl list` count of `surfaceflinger` (1 before the soak).

## Upstream items tested on the 7a, 2026-12-18 (kernel `7.3.0-rc6-omamobile-push1-g307c6e892976`, set `18-mif-412-cfg`)

| Item | Result |
| --- | --- |
| linux-omamobile#427, haptics STOP before suspend, head `95ac702` | 8 s effect, suspend 1.6 s in: STOP 0.07 s after suspend entry, none after wake, 5 suspends ok 0 failed; playback after resume works. The new reset fallback did not run (no STOP failure). Posted on the PR |
| linux-omamobile#412, EINT19 / PMU bank bases | merged into the test tree: s2idle with RTC wake 3 of 3, Wi-Fi back in 5 to 6 s, audio and Bluetooth present. The fixed pin (gpa10-0) was not itself used to wake. Posted on the PR |
| omamobile#1210, gs201 MIF devfreq | binds with `&mif` enabled by an overlay; 1352 idle, up to 2028; 38 transitions; no errors. Power ABAB still to do. Posted on the issue |
| omamobile#1457 (sleepd refuses sleep while the UDC is `configured`) | not tested; our unplug finding suggests the UDC state stays `configured` after unplugging on the 7a. To measure directly, then comment |
| omamobile#1437 (fingerprint profile for the 7a) | owner said yes to fingerprints on 2026-12-18; not started |

## Fingerprint on the 7a, 2026-12-18 (set `19-fingerprint`, same kernel; owner's yes given the same day)

| Step | Result |
| --- | --- |
| Vendor files from the 7a's own factory image (`extract-fingerprint-vendor -d lynx`, 145 files, 30 MB, kept in gitignored `private/`) | works; the image holds the same files under the same names as the 7 Pro's, with `g7.app` |
| Overlay `fingerprint` (Trusty, sub-PMIC `pmic-2`, Goodix node) | Trusty version string read, `goodix-fp` probes, supply switched, input device appears, no oops |
| Package 0.1.23 plus #1437's `omamobile-fp-chroot` and `props-lynx.conf` | the unit is shipped enabled (a symlink under `/usr/lib`; `systemctl disable` cannot remove it), so it started at boot |
| Start sequence | read-only copies of this phone's own `persist` secure storage and `mfg_data` made with debugfs, `storageproxyd` up on the RPMB device, `g7.app` loaded, KeyMint and Gatekeeper up, Goodix HAL up |
| HAL and bridge | sensor reported at (540, 1717) radius 102, session open, touchscreen range matches the 1080 x 2400 panel, bridge socket ready |
| fprintd | sees the "Under-display fingerprint sensor"; `fprintd-list` says no fingers enrolled |

Seen and not yet understood: the HAL's calibration injection (`injectMtCali`) returned `GF_ERROR_INVALID_DATA` on this first start, and the power HAL is absent inside the chroot (boosts fail, harmless so far). **Not done:** enrolling a finger and matching one (needs the owner's finger on the screen).

## Microsoft Authenticator in Waydroid on the 7a, 2026-12-18 (MEASURED to the account screen; set 19, Waydroid 1.6.3, LineageOS 20 image, no Google services)

| Step | Result |
| --- | --- |
| Get the app | not on F-Droid. Aurora Store 4.8.5 (APK taken from F-Droid's repo, sha256 checked against F-Droid's index) installed with `waydroid app install`; anonymous login worked (no Google account used); Microsoft's listing, v6.2611.7583, 64 MB, downloaded |
| Install | the package installer's confirmation screen hung, so the downloaded APK was installed with `pm install` inside Android. Its signature is under Microsoft Corporation's own chain (`META-INF/MSFTSIG.RSA`) |
| Run | the app starts and shows its privacy screen, then a required "turn off battery optimization" step (allowed inside Android only), then the add-account screen: Sign in with Microsoft, work or school account, scan a QR code, recover from backup |
| Missing | the log says the app "requires the Google Play Store, but it is missing", so push approvals through Google's push service are unlikely to arrive; one-time codes and QR set-up do not need it. **Not tested:** signing in, a code, a push approval, Play Integrity |

Problems seen: (1) Android's window manager hung after I force-stopped apps in quick succession, its watchdog killed the system process ("The system died") and every app showed "not responding" until the Android session was restarted (`phone android off`, `on`); launch an app once and avoid `am force-stop` while a window is mid-transition. (2) Hyprland itself restarted in safe mode at 14:37:16 on the phone's clock, a few minutes after Android's full-screen UI started and as the lock screen was being unlocked; no crash report was saved, so the cause is unknown (a reboot restored the normal session; one occurrence). (3) taps into Android need its own coordinates: the screenshot shows Android starting 132 px below the top.
