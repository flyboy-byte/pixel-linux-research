# Track: Everyday use

As of 2026-12-26. What comes next is in [the plan](STATUS.md#the-run).

| | |
|---|---|
| **Done** | One Connections page with a data limit; Wi-Fi, Bluetooth, mobile data, speaker and microphone switch off and on 20 of 20 times |
| **Upstream** | 40 open fixes by others say they were never run on a phone |
| **Our contribution** | Thirteen fixes by others tried and reported; our own are below |
| **Goal** | A stranger's 7a behaves like ours: [the list](HARDWARE.md#what-a-strangers-7a-lacks-today) |

## The three fixes
| Fix | Tried | Result |
|---|---|---|
| [#1603](https://github.com/omamobile/omamobile/pull/1603): a note you're typing isn't lost when you go Home | 2026-12-25 | Works: text was lost before, now it asks Save or Discard. Kept on the phone, author told |
| [#1604](https://github.com/omamobile/omamobile/pull/1604): locking the phone closes the Wi-Fi and Bluetooth pages | 2026-12-25 | Works: 2 scans behind the lock screen before, 0 after. Kept, author told |
| [#1613](https://github.com/omamobile/omamobile/pull/1613): the Accessibility page scrolls | 2026-12-25 | Works: sideways, only the first setting could be reached before. Kept, author told |

Read the change, try it, keep it if it's good, tell the author what happened.

## What the maintainer wants from us
On 2026-12-25 Derek answered six of our test reports and is getting several of those fixes ready to merge. **Trying other people's fixes on the 7a is our most useful work.**

| Thread | Next |
|---|---|
| [#1629](https://github.com/omamobile/omamobile/pull/1629): Waydroid's `firewall off` | Done and reported 2026-12-25: with the old version Android could still get online after `off`, now it can't |
| [#1609](https://github.com/omamobile/omamobile/pull/1609): a home widget held back after a crash | Done and reported 2026-12-25: without it the widget stays off, with it one tap brings it back |
| [#1594](https://github.com/omamobile/omamobile/pull/1594): the "Decline and send" list closes with its call | Done and reported 2026-12-25: without it the next call opened with the list still up, with it the list is gone |
| [#1551](https://github.com/omamobile/omamobile/pull/1551): a swipe down closes the Wi-Fi, Bluetooth and Record pages | Done and reported 2026-12-25: closes the pages and their sheets, a typed Wi-Fi password stays. Stays on the phone |
| [#1593](https://github.com/omamobile/omamobile/pull/1593): Power + Volume Up leaves the power key held | Done and reported 2026-12-25: without it the menu opened by itself and Volume Down took a screenshot, with it neither |
| [#1658](https://github.com/omamobile/omamobile/pull/1658): a hidden keyboard comes back on a tap in the same field | Done and reported 2026-12-25: built on the phone, 0 of 3 before, 3 of 3 with it, on squeekboard and Tokalot. It answers our issue #1655 |
| [#1630](https://github.com/omamobile/omamobile/pull/1630): a remote command keeps the phone awake | Done and reported 2026-12-25: the phone locked while the second command still ran, stays open now |
| [#1591](https://github.com/omamobile/omamobile/pull/1591): the Mobile data tile leaves "Connecting" by itself | Done and reported 2026-12-25: stuck before, right after about 2 s now. Kept on the 7a |
| [#1623](https://github.com/omamobile/omamobile/pull/1623): mobile data switched off stays off | Done and reported 2026-12-25: it came back after a restart before, stays off now. Kept on the 7a |
| [#1637](https://github.com/omamobile/omamobile/pull/1637): phones can take updates again | **Merged 2026-12-25** after our test. Packages for everyone come later, Derek posts on [#1611](https://github.com/omamobile/omamobile/issues/1611) |
| [#1437](https://github.com/omamobile/omamobile/pull/1437): fingerprint on the 7a | Done and reported: wrong finger refused twice, ours matched after four restarts. Repeat after [#1273](https://github.com/omamobile/omamobile/pull/1273) only if he asks |
| [#864](https://github.com/omamobile/omamobile/pull/864): modem process ID | **Send nothing** until Derek answers |
| [#1264](https://github.com/omamobile/omamobile/pull/1264), [#1276](https://github.com/omamobile/omamobile/pull/1276), [#1338](https://github.com/omamobile/omamobile/pull/1338), [#1458](https://github.com/omamobile/omamobile/pull/1458): calls, speaker, modem stop | Our part is done; he checks on his 7 Pro |

## Waiting pull requests
| Pull request | What |
|---|---|
| [#1618](https://github.com/omamobile/omamobile/pull/1618) | A Services page that restarts crashed services. Review answered 2026-12-25, theirs again |
| [#1636](https://github.com/omamobile/omamobile/pull/1636) | Every movement sample. Waits until samples stop on a locked phone. Tested while Logan turned the phone: nothing dropped, auto-rotate kept working. The lock rule is [#1657](https://github.com/omamobile/omamobile/pull/1657), tested on the 7a; this one gets rebased once that is in |
| [#1638](https://github.com/omamobile/omamobile/pull/1638) | The fingerprint reader rests and the screen stays lit while a call rings |
| [#1657](https://github.com/omamobile/omamobile/pull/1657) | No motion samples while the phone is locked |
| [#1659](https://github.com/omamobile/omamobile/pull/1659) | The call card fits a short screen |
| [#1669](https://github.com/omamobile/omamobile/pull/1669) | A call rings at once while mobile data is being set up |
| [#1671](https://github.com/omamobile/omamobile/pull/1671) | The modem survives a restart in its first seconds |
| [#1682](https://github.com/omamobile/omamobile/pull/1682) | Pick the phone up and it wakes. Off by default; Derek's three requests are done |

**Merged 2026-12-27:** [#1670](https://github.com/omamobile/omamobile/pull/1670), the login screen comes 12 s sooner. Of the fixes we tried: [#1613](https://github.com/omamobile/omamobile/pull/1613), [#1629](https://github.com/omamobile/omamobile/pull/1629) and [#1630](https://github.com/omamobile/omamobile/pull/1630).

**Merged 2026-12-26:** [omatel #14](https://github.com/omamobile/omatel/pull/14), a call rings until it is answered or over.

Also open: the data limit ([#1617](https://github.com/omamobile/omamobile/issues/1617)). Ours now works together with [#1623](https://github.com/omamobile/omamobile/pull/1623) on the 7a (2026-12-25): after a new month it switches data back on, unless Logan switched it off. No pull request until Derek says where it should live.

## Screen, lock and sleep
How it runs on the 7a, read from its log on 2026-12-25: 60 s without a touch locks it, the lock goes dark, 30 s later it sleeps, the power key wakes it. "Stay awake", an open SSH session, a call or playing sound stops the sleep. USB drops while it sleeps.

| Problem | State |
|---|---|
| The screen went dark 10 s into a ringing call | Fixed, in [#1638](https://github.com/omamobile/omamobile/pull/1638). Confirmed by a real call 2026-12-25 |
| A call made no sound: nothing starts the ringer (feedbackd) after a boot | Fixed on the phone 2026-12-25: the first call after a restart started it in 0.2 s. Upstream: [omatel #5](https://github.com/omamobile/omatel/pull/5), where our finished version is on offer |
| The ring stopped after 1.5 s | Fixed on the phone and by two real calls, in [omatel #14](https://github.com/omamobile/omatel/pull/14). The agent asked feedbackd to play the ringtone once |
| A second call right after the first rang 13 s late | Fixed on the phone, in [#1669](https://github.com/omamobile/omamobile/pull/1669). New calls were held back while mobile data was being set up again. Covered by tests; the exact case hasn't come up in a real call since |
| The caller's name was drawn over "Reply" | Fixed on the phone, in [#1659](https://github.com/omamobile/omamobile/pull/1659) |
| No calls after a restart until somebody started the phone service by hand | Fixed on the phone 2026-12-25: `phone-cell-boot.target` in [phone-fixes](../packages/phone-fixes/README.md). Registered by itself after a restart; mobile data stays off. After two crashes in a row with the modem on, it stays off |
| Does a call wake a sleeping phone, ring and stay lit? | Yes, all three, and it goes back to sleep afterwards. One call by Logan, 2026-12-25 |

## Tokalot on the 7a
[Tokalot](https://github.com/sidewinderzz/tokalot) is voice typing by a friend of the project. **Since 2026-12-25 its keyboard is the default on our 7a** (package 0.34.0-6).

Works, tested by script on the phone, after a restart too: typing, correction, swipe, suggestions, symbols, paste, terminal keys, the lock screen, and the Mic, which puts the text straight into a normal app, the terminal and an XWayland app. Password fields refuse the Mic. The Mic now shows its own bar on the keyboard (Listening, Writing, Cancel) instead of the desktop pill, swipe and correction work in the terminal and XWayland apps too, and terminals get a key bar. If the keyboard dies, the normal one takes over. To change by hand: `omamobile-osk use squeekboard`, or `tokalot-mobile`.

Open:
1. A longer try with a real voice. One short sentence by Logan came out right.
2. The pull request to Tokalot is open: [#135](https://github.com/sidewinderzz/tokalot/pull/135). The Gemini session answers the review.
3. Offering it in Omamobile's keyboard choice. Our change for that is in [phone-fixes](../packages/phone-fixes/README.md) and goes upstream once Tokalot has a release with the keyboard in it.
4. With #1658 the keyboard blinks when you tap a field while it is up: `im_done` in `linux/mobile/keyboard.c` hides at once. Waiting 100 to 200 ms before hiding should do. For the next Gemini session.

## Ideas, not started
- What Logan says is annoying on the phone. This comes first.
- The ear sensor sometimes switches the screen off for a passing hand.
