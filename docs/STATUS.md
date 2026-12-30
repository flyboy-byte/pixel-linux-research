# Status and plan

As of 2026-12-30, 14:00. **The phone is connected and runs today's updates.** Android apps got the day; AHL is now the target and ATL is frozen: see [the track page](ANDROID-APPS.md).

**In one line:** the 7a works well with our own builds. A stranger's 7a still has no Wi-Fi and no sound. Sensors are merged (2026-12-27) and come with the next image.

**To start a run,** Logan says "run the plan". Then: [before you start](#before-you-start), step 1, [the loop](#the-loop-after-every-step), step 2, the loop, and so on.

| | [Hardware](HARDWARE.md) | [Everyday use](EVERYDAY.md) | [Android apps](ANDROID-APPS.md) |
|---|---|---|---|
| **State** | First in the next run | Second | AHL is the target; ATL frozen |
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data, GPS and fingerprint, with our builds | Calls ring; pick up to wake, twist for the light and steps work | AHL opens 10 of 10 test apps on the 7a |
| **Goal** | A fresh install has Wi-Fi: 1 of 4 steps | [A stranger's 7a behaves like ours](HARDWARE.md#what-a-strangers-7a-lacks-today) | Apps usable every day |

**Upstream:** 21 of our requests merged, 9 open. Merged isn't released: the newest image is from 2026-11-24.

**2026-12-30:** packages updated; #1744, #1745 tested and posted. Android apps: ATL now builds from pinned sources on the phone, and that build is installed (rotation, app screens, caches, nine apps' crashes). Next and detail: branch `atl/probe`, `docs/ATL-DIRECTION.md`. Since: #1636 and #1682 are merged too; owed to #1682: ignore pick-ups for 2 to 3 s after the screen goes dark. Android apps are stopped for [an outside review](ANDROID-AUDIT-2026-12-30.md). Since: ATL paused ([why](ANDROID-APPS.md)). #1727 and omatel #22 are merged; #1737 has the checks Derek asked for. Not done yet: the Gestures settings page on the phone.

## What Logan wants
Said by Logan, 2026-12-25 and 26:
- Things that work right after an install, and polish, before big new features.
- Try new things nobody on mobile Linux has.
- Run on our own build, kept on the newest upstream.
- Test other people's fixes on the 7a.
- Android apps without Waydroid keep moving, but no hours on one app's looks.

The order of the steps below is Claude's proposal from that. One word from Logan changes it.

## Before you start
1. `date`, then `herdr-usage claude`: is there room for a long run? The weekly limit resets on 2026-12-28 at 00:00.
2. `df -h /home`: below 11 GB free, run `scripts/tidy` first. Builds run it by themselves when they finish.
3. `scripts/phone wake`, then `scripts/phone test`: every line ok. If the phone can't be reached, it's asleep: press its power key.
4. The loop, once.

## The loop, after every step
This is how we keep up with upstream. Do it after each step, and at least every two hours in a long one.
1. **Look:** `scripts/phone upstream`. It shows what was said to us, what was merged, and what moved. Read whole comments before answering; the list cuts them off.
2. **Answer** what people asked us. Small fixes to our open requests come before the next step.
3. **Merged something?** Delete its line in `recipes/kernel.list` or `recipes/packages.list`, then check the [triggers](#triggers-when-this-happens-do-that). A trigger that fired is the next thing to do.
4. **Write it down:** change the lines here that changed, commit, push.
5. **Ask:** does the next step still make sense after what we just learned? If not, change the order and say so to Logan in one line.

## The run

### Step 1. Put our newest build on the phone
**Why first:** two of the phone's files were copied in by hand on 2026-12-26 (the step fix, the pickup switch). Every later test should run on a clean build.
1. Build, from the repository's folder: `TMPDIR=$PWD/private/tmp nice scripts/our-build packages`. If a patch no longer fits, it stops and names it. The result is in `upstream/ours-os/out/lynx/repo/aarch64`.
2. Copy the packages it lists as different to a new folder on the phone and install them together: `pacman -U --noconfirm FOLDER/*.zst`. If it stops on a file we once copied by hand, add `--overwrite` for that file only. The way back is `/root/before-ours/restore.sh`.
3. Restart, then `scripts/phone test`. After many restarts check `scripts/phone tries`, and refill with `tries reset`.

This build also stops the picture while the screen is off (`screen_off=2`), so the screen wakes in a new way.

**Done when** the phone runs the packages and passes every check. **Logan:** one look at the screen as it wakes, for colours and flicker.

### Step 2. Wi-Fi gone on the first start after installing packages: done 2026-12-28
The chip mostly doesn't take its firmware on that start. The start script now switches it fully off and on (Bluetooth shares its power), and only on the first failure, since each failed try eats part of Wi-Fi's memory pool. 8 of 8 starts after `touch /usr` connected; the fix and the numbers are in [#1643](https://github.com/omamobile/omamobile/pull/1643). The phone runs that script copied by hand until the next build. Why the first try fails is unknown.

### Step 3. Make sleep cheaper: three fixes in, 2026-12-28
Asleep with the screen dark, the 7a went from about 334 to 192 mA: the dark screen stops drawing (67), memory runs slower (15), the Wi-Fi link rests (60). Numbers and method: [SLEEP.md, job A](SLEEP.md#job-a-what-the-7a-wastes-above-the-floor). The phone runs kernel `44-sleep-b` with all three.

**Left:** the modem itself (suspect 4), and sending the fixes upstream. **Logan:** a pick-up from sleep whenever they like.

### Step 4. Send what is ready
At most three new requests at once, and only after what is open has moved.

| Ready | Where | First |
|---|---|---|
| The phone half of silencing a call (volume key, turning it over) | `recipes/packages/silence-ring.patch` | [omatel #22](https://github.com/omamobile/omatel/pull/22), sent 2026-12-28, is merged |
| Wi-Fi's link may rest while the modem is on (7a first) | `recipes/packages/wifi-link-rests-lynx.patch` and `recipes/kernel/PCI-keep-ASPM-off-on-the-modem-link.patch` | Kernel part sent 2026-12-28 as [kernel #510](https://github.com/omamobile/linux-omamobile/pull/510), signed; the script follows once it is in |
| The Wi-Fi link's deep rest, and the memory clock, on the 7a | from step 3; kernel, so **Logan signs off** | A number from the 7a |
| The dark screen stops drawing | `recipes/packages/screen-off-lynx.patch` | Tell [kernel #202](https://github.com/omamobile/linux-omamobile/pull/202)'s author; upstream's 7a has no display driver before that |
| **The sound card** | `upstream/wt-lynx-sound`, branch `lynx-sound` | Nothing: [#1672](https://github.com/omamobile/omamobile/pull/1672) was merged on 2026-12-27. Rebase, test, send. Still open there: a sound profile for microphones 0 and 2 |
| Twist for the light, then steps | `upstream/wt-lift`; two patches in `recipes/packages` | #1682 merged; for steps, a walk |

**Done when** everything that can go is sent. **Logan:** a yes for each kernel sign-off.

### Step 5. Prove it on a clean install
**Why:** our weakest point. Everything works on one phone that grew over weeks, and [the list of what a stranger lacks](HARDWARE.md#what-a-strangers-7a-lacks-today) comes from our notes, not from an install.
1. Copy off what is Logan's: settings, keyboard, Brave, fingerprint set-up, `/root/before-ours`.
2. Install upstream's newest image on slot B, the way its guide says. Write down everything that is missing or confusing.
3. Put our build on top. Whatever still doesn't work was done by hand once and forgotten: make it part of the build.
4. Bring Logan's things back.

**Done when** the list is corrected from what we saw, and our build alone gives a phone that passes `phone test`. **Logan:** a yes before the erase, and their finger for the fingerprint afterwards. Best after a new upstream release.

### Step 6. Real deep sleep, the big one
**Why:** the only way from hours to days: stock Android draws 32 to 50 mA, our kind of sleep can't go below about 230. Nobody in this project has it, and it would help the 7, 7 Pro and 7a. This is where a lot of credits are well spent.

**[SLEEP.md, job B](SLEEP.md#job-b-real-deep-sleep)** has the parts in order and where to stop. The first part is on paper: ask upstream who works on it.

**Done when** the phone enters it, wakes by the clock and by the power key, and everything still works after. **Logan:** near the phone for the first tries, to hold its buttons if it doesn't wake.

### If everything above waits on somebody
1. Other people's open fixes the 7a can test: `gh pr list -R omamobile/omamobile --search "7a"`, and those that say they never ran on a phone.
2. Android apps: [AHL](ANDROID-APPS.md#next). ATL is frozen.
3. A new idea gets a quick look and one line on the board, then a decision.

## Triggers: when this happens, do that
| When | Do |
|---|---|
| Our phone runs a build with the merged **sensors** ([#1672](https://github.com/omamobile/omamobile/pull/1672)) | Tell Derek whether the screen turns with the phone, and add auto-rotation to the 7a's row in `docs/DEVICES.md` |
| [#1636](https://github.com/omamobile/omamobile/pull/1636), [#1682](https://github.com/omamobile/omamobile/pull/1682), [#1643](https://github.com/omamobile/omamobile/pull/1643) | Rebased 2026-12-28, after #1657; #1636 told ready and #1643's review notes pushed 2026-12-29. Theirs |
| **[#1682](https://github.com/omamobile/omamobile/pull/1682)** (pick up to wake) is merged | Send the twist, then steps |
| **[Kernel #254](https://github.com/omamobile/linux-omamobile/pull/254)** gets its author's fix | Test it on the 7a the same day, update [#473](https://github.com/omamobile/linux-omamobile/pull/473), drop our own patch from `kernel.list` |
| #473 is in a **published kernel** | [#1643](https://github.com/omamobile/omamobile/pull/1643) leaves draft, if step 2 is done |
| An answer on the **memory limit**, [#255](https://github.com/omamobile/linux-omamobile/pull/255) | Send that change in the shape they choose. Nothing before |
| [#1011](https://github.com/omamobile/omamobile/pull/1011) is settled (**3 restarts and it's back in Android**, [#804](https://github.com/omamobile/omamobile/issues/804)) | Make the same for the 7a. Logan runs that write |
| A new **release** or image | Correct [the stranger's list](HARDWARE.md#what-a-strangers-7a-lacks-today); step 5 |
| [ATL !411](https://gitlab.com/android_translation_layer/android_translation_layer/-/merge_requests/411) gets an answer | Answer it. No new ATL work: [frozen](ANDROID-APPS.md) |
| **Tokalot** has a release with the keyboard | Offer it in Omamobile's keyboard choice |

**Theirs, nothing to do:** [#429](https://github.com/omamobile/linux-omamobile/pull/429) (approved: push nothing), [#1638](https://github.com/omamobile/omamobile/pull/1638), [#1659](https://github.com/omamobile/omamobile/pull/1659), [#1669](https://github.com/omamobile/omamobile/pull/1669), [#1727](https://github.com/omamobile/omamobile/pull/1727), [#1737](https://github.com/omamobile/omamobile/pull/1737) (phone service at boot, sent 2026-12-28), [omatel #22](https://github.com/omamobile/omatel/pull/22). Leave alone: [#864](https://github.com/omamobile/omamobile/pull/864), [#1617](https://github.com/omamobile/omamobile/issues/1617), [#1504](https://github.com/omamobile/omamobile/pull/1504), [#1457](https://github.com/omamobile/omamobile/pull/1457).

## Waiting on Logan
None of it blocks steps 1 to 3.
- **A ten-minute walk** with the phone locked in a pocket. It answers Derek's last question on #1682 and shows the steps going up. While at it: lock it, lower your hand, and see if it lights up again.
- **Two short sounds at the ear** ("ear" starts them).
- **A yes** to send the Wi-Fi sleep fix ([#474](https://github.com/omamobile/linux-omamobile/pull/474), merged here) to the kernel's own mailing lists. Derek asked for it.
- **Signing in to Google** once, for Android apps.

## Honest position
- **Strong:** what we send gets accepted, and Derek uses our tests to decide about other people's fixes.
- **Weak:** one phone, our own kernel, no clean install. Step 5 is there for that.
- **Not in our hands:** almost every merge goes through Derek, who merges in batches, by day and lately also around 18:40. Wi-Fi for everyone hangs on #254 and the memory limit.

The rules for the work are in [AGENTS.md](../AGENTS.md). Older plans, and every review answered up to 2026-12-26: [archive/](archive/README.md).
