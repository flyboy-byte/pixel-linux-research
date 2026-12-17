# Goals

Last updated 2026-12-15. The goals are Logan's. Everything under "Proposed path" is **PROPOSED (Claude)**, not decided.
Upstream facts were read at omamobile `b101b53` (2026-12-14) and move daily.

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

## Progress (2026-12-15)

| Goal | Where it stands |
| --- | --- |
| 1. Install on my phone | Done: boots, logs in, SSH over USB |
| 2. Usable, Android apps | Bluetooth audio works. No GPU, built-in sound or Wi-Fi yet, so Android apps wait |
| 3. Repo and skill | Repo holds the evidence; the skill's raw material is in [LESSONS.md](LESSONS.md) |
| 4. Contribute | First kernel PR: USB on the 7a. See "Sent upstream" in [STATUS.md](STATUS.md) |
| 5. Frameworks for more phones | Not started. The first candidates are marked in [LESSONS.md](LESSONS.md) |
| 6. Research hub | Under way: goals, evidence, lessons and upstream index live here |

## Proposed path

| # | Milestone | Done when | Waiting on |
| --- | --- | --- | --- |
| M1 | Omamobile installed on the 7a | It boots from slot B, SSH over USB works, `tools/phone-smoke` passes its required checks, radio backup verified | Build tools, Logan's go to erase |
| M2 | First contribution | Install report on upstream #36, notes PR opened | M1 |
| M3 | Bluetooth | A headset pairs and plays, and the result is written up | M1. Headset calls also need RFCOMM in the shared kernel config (#1424, PR #1439 open) |
| M4 | Skill v1 | A fresh session can build, install and smoke-test from the skill alone | M1, so it records steps that really ran |
| M5 | Android apps | One app opens on the GPU in Waydroid | 7a GPU support, in review (kernel #202 after #181); about 4 GB free; internet |
| M6 | More phones | One reusable piece another port uses | M2, and a second phone or a porter who wants it |

## What "usable" can mean on the 7a today

- A pocket Linux computer, not a replacement phone: no calls, texts or mobile data, and emergency calls must not be relied on.
- Wi-Fi works only on testers' own kernels. Upstream will not ship it until the chip's memory access is confined.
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
