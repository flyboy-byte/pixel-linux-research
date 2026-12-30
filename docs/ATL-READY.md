# Is ATL ready to show to Omamobile?

**This table is from 2026-12-25 and has not been re-run since.** Where the work stands: [ATL-DIRECTION](ATL-DIRECTION.md).

**Today (2026-12-25): no. 3 of 8 pass.** Logan asked for this list on 2026-12-24: when every line says PASS, that is the
time to talk to the Omamobile maintainer about how ATL could fit next to Waydroid. Not before.

The numbers are PROPOSED (Claude), set before the results are known. Changing one needs a date and a reason below.
A line passes only with a date, the build and where the evidence is. All of it counts **on the 7a**; the laptop only shows that it is worth trying there.

| # | Question | Passes when | Now |
|---|---|---|---|
| 1 | Does what worked still work? | `atl/baseline.sh` 11 of 11, twice in a row, with the current build | **PASS 2026-12-25** for build `f9008d5`, 11 of 11 twice in a row on the 7a, without placeholders (`atl/phone/baseline-twice.sh`). Earlier: `731747a`, twice; 2026-12-24 for build `649daf0`, and 2026-12-25 for `64a2941` (11 of 11 twice); `7248ddb` 11 of 11 once. The line is judged on the newest build. Build `649daf0`: 11 of 11 twice in a row on the 7a, with the modem registered. Evidence: `results/phone-649daf0-1` and `-2` on the phone. Still wrong in the pictures: icons at the top of YouTube's search page, and one black picture in NewPipe |
| 2 | Do ordinary apps work? | ~~15~~ 11 of 25 open-source apps, chosen before the first run, do their main job and still have their data after a restart. The ones that fail stay in the count | **PASS 2026-12-24 at the lowered number, closed.** How each app got there, where the other 14 stopped, and the recipe: [ATL-APPS.md](ATL-APPS.md). **11 of 25 on the phone:** Notes, Calendar, Habits, Sudoku, Clock, File Manager (`a711f09`) Tasks (`915d6ac`) Markor (`1874c54`: write, save and preview a note) and AnkiDroid (`1874c54`: make a card, study it) do their job and still have their data after the app is closed and opened again. Aegis (`1874c54`) sets up and keeps its setup on the phone; its one-time code is checked on the laptop only. Jellyfin and Nextcloud (`6ea0137`) answer a wrong server address with their own error. An alarm was set and kept; whether it rings is not tested. On the laptop 23 of the 25 start and draw their first screen (2026-12-24); the other two, Fennec and KOReader, can only run on the phone. List: `atl/panel.tsv` **2026-12-25:** the main jobs above were checked while ATL still had generated placeholder classes. Without them Nextcloud stopped at its start; fixed in `e059055` (runtime 0.1.0-13). All 11 open on the phone again, and Nextcloud answers a wrong address on the laptop. Not repeated without placeholders: the main jobs of the other ten. |
| 3 | Can a person use it? | Five of those apps by hand: touch, keyboard, Back, scrolling, sound, sleep and wake. Logan says yes | **Partly.** DragTree, NewPipe and YouTube used by hand; "slightly laggy"; sleep and wake not tried |
| 4 | Does it stay up? | One hour of switching between apps. A crash closes that app and nothing else | **PASS 2026-12-25, four hours without a crash.** Newest build `f9008d5`: 977 switches, no crash, no app lost. Build `1ebb1e6`, **without placeholders**: 979 switches in 60 minutes, no crash. Build `bd99376`: 978 switches, no crash. In `1ebb1e6` Clock had grown from 211 to 349 MB because no closed dialog was ever freed; with that fixed it goes from 218 to 265 MB and is slowing down, with about 80 open files all along instead of 536. (The hour of `a3786ea` in between does not count: no crash, but Notes was closed in the background, by the test's own Back gesture; the test tells the two apart now.) Before it, with placeholders, build `3dc535e`: 979 switches in 60 minutes, no crash; memory level for five of the six apps, Clock went from 244 to 313 MB, not explained yet. Before that, build `64a2941`: 972 switches between six apps in 60 minutes, every app scrolled and tapped. One crash (Calendar after 44 s, fixed since), and it closed nothing else. Clock's memory grew from 332 to 570 MB; **not explained yet**: two leaks found while looking (drawing paths, text styles) are fixed, but four minutes of Clock alone level off with and without the fix, and so does Clock behind another window. Evidence: `/root/soak-1225/soak.log` on the phone |
| 5 | Is it better than Waydroid at something people miss? | Same phone, same apps: start time, memory and processor use while idle, all three written down; ATL wins at least two | **PASS 2026-12-25, two of three** (numbers below): far less memory, and a first app 9 times sooner after a restart. Idle use is the same. Waydroid is faster once it is running |
| 6 | Is it safe to hand out? | Android's code checks stay on, an app sees only its own files, nothing we have not written answers "allowed" to a permission question, no Google files in it | **Partly.** The sandbox exists, with one hole found 2026-12-25: an app could record the microphone without asking. Closed the same day, on the phone too, with the hardware address and serial numbers apps could read (ATL-PLATFORM.md, Safety). **A second, larger hole, found and closed 2026-12-30:** through the screen connection an app could capture the screen, read and set the clipboard and type fake keys (all three done on the 7a from a sandbox like an app's). Each app now gets a restricted connection (Wayland's security context, `atl-wayland-box`, `atl-apps` 0.1.0-4), where all three are refused. With it 11 of the 12 installed apps stayed open; Aegis closes with and without it. YouTube still needs the checks off (`-Xverify:none`), so it does not count as a working app here |
| 7 | Can someone install it? | One package: installs, opens an APK file, puts it in the launcher, removes cleanly, leaves Waydroid alone | **PASS 2026-12-25** (two packages, not one). Two packages: the launcher (`atl/package`) and ATL itself, 53 MB on the phone's own system instead of a second one of 3.2 GB; WebKit and three small packages come from the ordinary repos. Installed on the 7a, survived a restart, apps kept their data, removed without a leftover file, Waydroid stays the default for APK files. `atl-app` installs, updates and removes apps with name and icon. The ATL package is built without our placeholder generator now and passed the hour of line 4 like that. **Licence check done 2026-12-25:** every part has a licence that fits with ATL's GPL-3.0, and the package carries 25 licence texts (`atl/package/runtime/licenses.sh`). `bionic_translation` has no licence file of its own yet; its maintainer and the author of the code it is based on both say MIT in public. Not done: an install on a phone that isn't ours |
| 8 | Can someone other than us keep it alive? | Our patch is cut into pieces that each say what they fix, builds without our placeholder generator, and there is a plan for what goes to ATL | **No, but further.** 29340 added lines in 508 files. **It builds without the placeholder generator since 2026-12-25** (the default of `atl/rebuild-patched.sh`): on the laptop 11 of 11 in the baseline and 23 of the 25 apps start (the other two, Firefox and KOReader, have no libraries for a laptop or fail with placeholders too). What a placeholder used to hide is now a crash, and the soak on the phone finds those: 28 crashes in the first, shortened try, all from four missing methods; two in the third; none in the fourth, a full hour. 28 small fixes compile alone on ATL's code, listed in [ATL-SPLIT.md](ATL-SPLIT.md); each still needs a run with a real app |

## Line 5: ATL and Waydroid on the same 7a
2026-12-25, the same three APK files (Notes, Markor, Calendar), kernel set 37, unlocked, on USB power. Waydroid 1.6.3 without Google services, its session stopped before ATL's turn. Each start is the middle one of three; "drawn" is when the screen stops changing, from a screenshot every 0.3 s. One session, one phone.

| | ATL | Waydroid |
|---|---|---|
| Memory before any app | 0 | 1258 MB |
| Memory per app | 184, 275, 259 MB | 32, 80, 68 MB more |
| First app after a restart, drawn | about 2 s | about 18 s: 17 s until Android is up, then the app |
| An app when Waydroid already runs, drawn | 1.7, 2.1, 2.0 s | about 1 s (single tries from 0.6 to 1.3 s, one odd 6 s) |
| Processor while idle (nothing open: 18) | 22, 16, 18 | 26, 18, 16; 17 with no app |

- The processor numbers are hundredths of a second per second, over all 8 cores (800 = everything busy). All of them are within what the phone does by itself, so nobody wins.
- **ATL uses less memory up to about seven apps open at once.** After that Waydroid does, because its big part is paid only once.
- Not measured: battery on its own power, and apps that need Google services.

## When all eight pass
1. Logan reads the results and gives the word.
2. One issue on Omamobile: the comparison from line 5, the app list from line 2 with its failures, and one question: would you want this next to Waydroid?
3. No pull request before the answer. ATL's own maintainers get small fixes only, with messages Logan writes.

## What it can't become
- **A full replacement for Waydroid:** apps that need many Google services, Play Integrity or rare Android parts will keep failing. The offer is "try ATL first, Waydroid for the rest".

## Found on the way, still open
- An app's first start compiles it: up to about 45 s (Nextcloud, 104 MB, while the phone was busy). `atl-open` now says "Getting NAME ready" when an app, a new version of it or a new ATL starts for the first time.
- Locking the phone or turning the screen off does not pause an app; going Home does (`4f66505`).

## Changes to this list
- 2026-12-24: line 2 lowered from 15 to 11 apps by Logan, after the result was known: another app teaches less than a recipe that others can follow. The original 15 was not reached.
- 2026-12-24: the 25 apps fixed in `atl/panel.tsv` before the first run. Nothing in the numbers changed.
- 2026-12-24: written.
