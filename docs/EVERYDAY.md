# Track: Everyday use

As of 2026-12-25. State: **active.**

| | |
|---|---|
| **Done** | One Connections page with a data limit; Wi-Fi, Bluetooth, mobile data, speaker and microphone switch off and on 20 of 20 times |
| **Upstream** | 40 open fixes by others say they were never run on a phone |
| **Our contribution** | 4 waiting |
| **Goal** | Try three of those fixes on the 7a and keep the good ones: **3 of 3** |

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
| [#1591](https://github.com/omamobile/omamobile/pull/1591): the Mobile data tile leaves "Connecting" by itself | Done and reported 2026-12-25: stuck before, right after about 2 s now. Kept on the 7a |
| [#1623](https://github.com/omamobile/omamobile/pull/1623): mobile data switched off stays off | Done and reported 2026-12-25: it came back after a restart before, stays off now. Kept on the 7a |
| [#1637](https://github.com/omamobile/omamobile/pull/1637): phones can take updates again | Done and reported 2026-12-25: updates are accepted again and the phone restarts fine. Kept on the 7a |
| [#1437](https://github.com/omamobile/omamobile/pull/1437): fingerprint on the 7a | Done and reported: wrong finger refused twice, ours matched after four restarts. Repeat after [#1273](https://github.com/omamobile/omamobile/pull/1273) only if he asks |
| [#864](https://github.com/omamobile/omamobile/pull/864): modem process ID | **Send nothing** until Derek answers |
| [#1264](https://github.com/omamobile/omamobile/pull/1264), [#1276](https://github.com/omamobile/omamobile/pull/1276), [#1338](https://github.com/omamobile/omamobile/pull/1338), [#1458](https://github.com/omamobile/omamobile/pull/1458): calls, speaker, modem stop | Our part is done; he checks on his 7 Pro |

## Waiting pull requests
| Pull request | What |
|---|---|
| [#1618](https://github.com/omamobile/omamobile/pull/1618) | A Services page that restarts crashed services |
| [#1636](https://github.com/omamobile/omamobile/pull/1636) | Every movement sample for apps that need motion |
| [#1638](https://github.com/omamobile/omamobile/pull/1638) | The fingerprint reader rests while a call rings |
| phone app [#12](https://github.com/omamobile/omaphone/pull/12) | Contacts keeps its tabs above the keyboard |

Also open: the data limit ([#1617](https://github.com/omamobile/omamobile/issues/1617)). Ours now works together with [#1623](https://github.com/omamobile/omamobile/pull/1623) on the 7a (2026-12-25): after a new month it switches data back on, unless Logan switched it off. No pull request until Derek says where it should live.

## Tokalot on the 7a
[Tokalot](https://github.com/sidewinderzz/tokalot) is voice typing by a friend of the project. **Since 2026-12-25 its keyboard is the default on our 7a** (package 0.34.0-3; Logan: "looks good").

Works, tested by script on the phone, after a restart too: typing, correction, swipe, suggestions, symbols, paste, terminal keys, the lock screen, and the Mic, which puts the text straight into a normal app, the terminal and an XWayland app. Password fields refuse the Mic. If the keyboard dies, the normal one takes over. To change by hand: `omamobile-osk use squeekboard`, or `tokalot-mobile`.

Open:
1. A real voice. So far only recordings played through the speaker.
2. Small polish: a long suggestion is cut off, spare space at the bottom, an emoji key, colours that follow a theme change at once.
3. The pull request to Tokalot, being prepared in a separate Gemini session.
4. Offering it in Omamobile's keyboard choice. Our change for that is in [phone-fixes](../packages/phone-fixes/README.md) and goes upstream once Tokalot has a release with the keyboard in it.

## Ideas, not started
- What Logan says is annoying on the phone. This comes first.
- The ear sensor sometimes switches the screen off for a passing hand.
- [#1623](https://github.com/omamobile/omamobile/pull/1623) and [#1609](https://github.com/omamobile/omamobile/pull/1609).
