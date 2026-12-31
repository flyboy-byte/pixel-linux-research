# Is AHL ready to show to Omamobile?

**Today (2026-12-30): no. 1 of 9 pass (line 4).** When every line says PASS and Logan says so, that is the time to talk to the
Omamobile maintainer about AHL next to Waydroid. Not before. AHL is the target (Logan, 2026-12-30); ATL is kept, frozen ([ATL-DIRECTION](https://github.com/flyboy-byte/pixel-linux-research/blob/atl/probe/docs/ATL-DIRECTION.md)).

The numbers are PROPOSED (Claude), set before the results are known. Changing one needs a date and a reason here.
A line passes only with a date, the build and where the evidence is, **measured on the 7a**.

| # | Question | Passes when | Now |
|---|---|---|---|
| 1 | Do ordinary apps work? | 20 of 25 open-source apps (the list used for ATL) do their main job and keep their data over a restart | First screens only: 10 of 10 tried on the 7a, 2026-12-30, Beta 1 |
| 2 | Can a person use it? | Five apps by hand: touch, keyboard, Back, scrolling, sound, rotation, sleep and wake. Logan says yes | Rotation works (Clock, turned and back, 2026-12-30). The rest not tried |
| 3 | Does it belong to the phone? | A notification shows and opens its app, a link opens, a file can be picked, a call takes the sound over from an app | Not tried |
| 4 | Does it stay up? | One hour of switching between apps; a crash closes that app and nothing else | **PASS 2026-12-30**, Beta 1 on kernel `45-ahl`: 812 switches between ten apps, no failed start, no crash |
| 5 | What does it cost? | Apps left in the background use under 5 % of one core together; sleep draws the same as without AHL; memory written down | **Partly, 2026-12-30.** Cores busy, whole phone: nothing open 0.13 to 0.16; locked with 2 apps 0.25 (was 1.6, fixed by `phone-lockhint`); unlocked with an animating app hidden behind, **1.6 to 1.9** (0.30 with our change to AHL, 2026-12-30; a covered window still draws). Ten apps: 2.0 GB. Sleep draw not measured |
| 6 | Is it better than Waydroid? | Same phone, same apps: start time, memory and idle processor use written down; AHL wins two | Starts 1.1 to 1.6 s; not compared |
| 7 | Is it safe to hand out? | An app sees only its own files and what it was allowed; checked with a test app | Not checked here |
| 8 | Can a stranger install it? | On upstream's image and kernel: one download, apps in the launcher, updates, removes cleanly, Waydroid left alone | No: upstream's kernel lacks `CONFIG_UDMABUF`, and nothing there sets the locked flag |
| 9 | Can it be kept alive? | Its author answers us, releases keep coming for a month, and we carry no patch of our own that nobody has been offered | Twelve days old, one developer. Developed with AI help, says so, takes contributions |

## Helping AHL
Its rules ([CONTRIBUTING](https://github.com/Jimbambuli/ahl/blob/main/CONTRIBUTING.md)): an issue before a larger change, no special rules for single apps, say what was tested and on which graphics chip.
Posted 2026-12-30, with Logan's word: [#1](https://github.com/Jimbambuli/ahl/issues/1) hidden windows keep drawing on Hyprland, [#2](https://github.com/Jimbambuli/ahl/issues/2) first Pixel 7a report and what to test. AHL's newest code no longer asks for udmabuf, so the kernel option may not be needed after the next release.

Where we can help:

1. Test builds and branches on the 7a: sound, suspend, battery, rotation, more apps.
2. Reports with a measurement and the line of code, as in #1.
3. Small fixes in the Linux side (Rust), which builds without AOSP. Changes to the composer need his builds: we lack the disk and memory.
