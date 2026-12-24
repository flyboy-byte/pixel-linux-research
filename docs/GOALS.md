# Goals

Last updated 2026-12-23. The goals are Logan's. Everything under "Proposed path" is **PROPOSED (Claude)**, not decided.
Upstream facts were read at omamobile `b101b53` (2026-12-14) and move daily.

## Current goal (Logan, 2026-12-23)
Daily driving this phone is no longer the aim. **Help the project move and earn a place owning one part of it, Wi-Fi on the Pixel 7a.** The checklist is [PLAN.md](PLAN.md). The goals below stay as background; where they conflict, this one wins.

## Goals (Logan, 2026-12-15)

1. Install mobile Linux on my phone (Device B, Pixel 7a).
2. Make it usable: Android apps through an emulator or similar, and phone features working, such as Bluetooth.
3. Have a repo and a skill for mobile Linux development.
4. Contribute to mobile Linux in general.
5. Frameworks for supporting more phones.
6. Research and wide development, with this repo as the place it comes together.

## Standing permission (Logan, 2026-12-15)

Erasing and reflashing Device B (slot B and `userdata`) is fine; it is an experiment. **Bricking it is not.** So the recovery
rules stay: stock Android stays on slot A, nothing outside slot B and `userdata` is written, the bootloader is never relocked,
and no older factory image is flashed. Device A is not covered.

## How we work (Logan, 2026-12-15)

This is a contributor project as well as a personal install. Log the basics as we go (what ran, what it printed, what went
wrong), write docs a later person can follow, and keep the pieces general enough to become frameworks for other phones.
The running record is `experiments/2026-12-15-device-b-first-install.md`; reusable lessons move into docs and the skill.

## Balance: personal goals drive, contribution discipline shapes (Logan, 2026-12-17)
Things are being tested and merged fast, so the whole picture and good dev practice matter more now. The personal goals (usability, a phone that
works for Logan) stay: they are what keeps the work going. The change is how each piece is done: as a contribution first, with the personal
benefit riding along.
Each piece of work ends with these, before it counts as done:
1. **Intent check:** does it fit upstream's direction (Omamobile, not another distribution), and is the thing already done or in progress there?
   Look first (`phone upstream`, the plan files); reuse theirs before writing ours.
2. **Pinned and tagged:** name the kernel, package and image versions; tag claims MEASURED / DOCUMENTED / REPORTED / INFERRED / UNKNOWN.
3. **Smallest change:** fix one thing; test it on the phone; keep the untested part stated, not implied.
4. **An output upstream can use:** a test report, a PR, a doc fix or a question, written for a reader who hasn't seen our session. If nothing
   is worth a maintainer's time, say so in our notes and stop; don't post for the sake of posting.
5. **Written down here:** result in `TESTS.md` or `RADIOS.md`, state in `GOALS.md`; the closed-vs-open line stays visible.
Order of work when both fit: what unlocks one of the six usable-phone checkpoints AND has an upstream gap comes first (for example the
7a's missing sensor registry, Android window sizing). Pure personal tweaks (theme, widgets) are fine, kept small and local.
Review before pushing code to others: PRs follow `oss-contribute` (draft until the evidence is in, one topic, honest "not tested").

## Progress (2026-12-16)

| Goal | Where it stands | Next step that moves it |
| --- | --- | --- |
| 1. Install on my phone | **Done.** Starts by itself with screen, GPU, Wi-Fi, microphone, Bluetooth, vibration | Keep it through updates |
| 2. Usable, Android apps | Online, dictation, sleep and wake (13 of 13 timed). No speakers, calls or camera | One night on battery, then one Android app in Waydroid |
| 3. Repo and skill | `phone test`, `phone setup`, `phone build` and `phone upstream` make the work repeatable | Put those steps in the skill, then try it in a fresh session |
| 4. Contribute | First merge: #434 (2026-12-17). #429 approved, omamobile#1488 open, test reports on #255, #427, #887, #1150, #36, #804 | Answer reviews; then the 7a power baseline ([CONTRIBUTIONS.md](CONTRIBUTIONS.md)) |
| 5. Frameworks for more phones | Device facts now sit in one file, `scripts/devices/lynx.sh` | Only when a second phone or another porter wants it |
| 6. Research hub | [PICTURE](PICTURE.md), [TESTS](TESTS.md), [CONTRIBUTIONS](CONTRIBUTIONS.md), [UPSTREAM](UPSTREAM.md) | Keep them short and current |

## Proposed path

| # | Milestone | Done when | State |
| --- | --- | --- | --- |
| M1 | Installed on the 7a | Boots from slot B, smoke test passes | Done 2026-12-15 |
| M2 | First contribution | A PR merged | **Done 2026-12-17: linux-omamobile#434** |
| M3 | Bluetooth | A headset plays, written up | Done for music. Calls wait for omamobile#833 |
| M4 | Skill v1 | A fresh session can build, install and test from the skill alone | Open |
| M5 | Android apps | One app opens on the GPU in Waydroid | **Android 13 boots and draws on the GPU (2026-12-17)**; Settings opens; internet works. App windows come up small (upstream W8); full-screen Android works: `phone android on` |
| M6 | More phones | Another port uses one piece of ours | Open |
| M7 | A day in the pocket | A full day unplugged, no restart, no cable, no laptop | Open; the night test is its first half |

## Usable-phone checkpoints (PROPOSED by Claude, 2026-12-17)

"Usable as a phone" is six checks, each with a test we can run. Rank work by which check it unlocks. Upstream's Pixel 7 Pro (`cheetah`)
already has the first three working on a Verizon SIM (DOCUMENTED, `device/cheetah/MODEM-PLAN.md`), so for the 7a they are ports, not research.
| # | Check | The test | 7a state | What blocks it |
| --- | --- | --- | --- | --- |
| 1 | Calls | A voice call both ways, with sound | Not started | Modem port (needs [RADIOS.md](RADIOS.md) steps 4-5); a nano-SIM; speaker or earpiece (check 4) |
| 2 | Texts | Send and receive an SMS | Not started | Same modem stack as 1 |
| 3 | Mobile data | A web page loads with Wi-Fi off | Not started | Same modem stack as 1 |
| 4 | Speaker and earpiece | A sound plays out loud, and a call can be heard | Speakers are muted; mic works | Amplifier bring-up; upstream's `omamobile-audio` is the base |
| 5 | Camera | A photo is taken and saved | Not started | Camera pipeline; FlorencioJP's lab parts exist but are unproven |
| 6 | A day in the pocket | M7 | Open | Sleep works (13 of 13); battery draw not yet measured |
Foundations under all six: the display driver (#181, #202, omamobile#829, all waiting on review) and the Wi-Fi memory pool (#255).
Sensors, GPS and Bluetooth calls are useful but not on this list.
eSIM: both the 7 Pro and the 7a have a physical nano-SIM tray plus an eSIM. Upstream's modem client talks to the physical slot only;
its eSIM work (`omamobile-esim` over `lpac`) is early (DOCUMENTED, `device/cheetah/NOTES.md`, 2026-12-07). Logan won't buy a SIM (2026-12-17): go SIM-less first (modem boots and answers, no calls); eSIM only if that shows promise.

## What "usable" can mean on the 7a today

- A pocket Linux computer, not a replacement phone: no calls, texts or mobile data, and emergency calls must not be relied on.
- Wi-Fi works on our own kernel, with the chip's buffers in a pool of their own (this does not stop its firmware from reaching other memory). Upstream does not ship it for the 7a yet.
- Android apps run in Waydroid, a container, not an emulator. It is untested on the 7a. Android apps in it do not get the
  phone's own hardware (no cameras, no direct sound device), so features such as Bluetooth have to work in Linux itself.

## Frameworks for more phones

Upstream already has the core of one: a descriptor per phone (`device/<codename>/device.conf`), a shared initramfs, one
kernel for every device, and a bring-up order with plan templates. Building a rival would split effort. Useful additions
to it would be a tool that drafts a descriptor from a stock capture, and checks that compare a descriptor with a real phone
(done by hand for the 7a in [TOOLING-AND-VERIFICATION.md](TOOLING-AND-VERIFICATION.md)).

## This repo's job

Goals, evidence, experiment records, the skill, and an index of what went upstream. Code goes to the project that owns it.

`AGENTS.md` currently limits this repo to Omamobile and says not to create another distribution. Goals 4 to 6 are wider than
the first part. Not changed; Logan's call.

Free-software track (what each feature leans on, and its path to a clean PR): `docs/FOSS.md`.
