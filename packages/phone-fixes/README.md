# phone-fixes

Keeps our fixes on the Pixel 7a when an upstream update overwrites the files they are in. Local to this phone: each fix is, or
will be, its own upstream pull request, and leaves this package once upstream has it.

| Fix | What it does | Upstream |
|---|---|---|
| 1458-screen-off | the modem follows the screen being off | #1458 |
| 1276-speakerphone | the Speaker button in a call | #1276 |
| 1264-modem-stop | an orderly modem stop isn't recorded as a crash | #1264 |
| earpiece-lynx | calls may use the earpiece on the 7a | not sent |
| call-volume-keys | the volume keys change the call's sound | #1639 (issue) |
| fingerprint-ringing | the fingerprint reader rests and the screen stays lit while the phone rings | #1638 |
| accelerometer-stream | every accelerometer sample, for programs that need motion | #1636. "does not fit" while #1657 is being tried on the phone; redo it on top once that is in |
| tokalot-keyboard | Tokalot can be the chosen keyboard; if it dies, squeekboard takes over | after a Tokalot release has the keyboard |
| late-call | a call that comes during a data setup rings at once | #1669 |
| fast-login | the home screen doesn't wait for the slowest service of the start: 16 s, was 28 | #1670 |
| early-restart | a restart while the modem starts doesn't leave it off | #1671 |

`phone-ear`, a user service, turns the screen and touch off at the ear during a call on the earpiece.

`phone-ring`, a user service, keeps feedbackd running so that calls ring. **Off since 2026-12-25:** the phone runs our build of the phone agent, which starts feedbackd itself ([omatel #5](https://github.com/omamobile/omatel/pull/5) and [#14](https://github.com/omamobile/omatel/pull/14)). If an update replaces that build before both are in, turn it on again: `systemctl --global enable phone-ring`.

`phone-cell-boot.target` starts the modem and the phone service at boot, mobile data left off. Turn it on with `systemctl enable phone-cell-boot.target`.

    phone-fixes status      # which fixes are in; "does not fit" means upstream changed that place: look at it
    test/all                # the tests; makepkg runs them too

Build on the phone as an ordinary user: `makepkg -f`, then `pacman -U`. A pacman hook puts the fixes back after each update.
Checked on the phone 2026-12-25: reinstalling upstream's `omamobile-sensors` removed its fix and the hook put it back.
