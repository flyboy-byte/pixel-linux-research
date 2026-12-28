# Track: Hardware

As of 2026-12-26. State: **first in [the next run](STATUS.md#the-run).** Kernel [#488](https://github.com/omamobile/linux-omamobile/pull/488), the speaker amplifiers, was merged on 2026-12-26.

| | |
|---|---|
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data and fingerprint work on the 7a, with our own builds |
| **Upstream** | Wi-Fi after sleep and the Wi-Fi files are merged; the chip's description and the switch that turns it on aren't |
| **Our contribution** | [What waits, and on what](STATUS.md#triggers-when-this-happens-do-that) |
| **Goal** | Someone installs Omamobile on a 7a, picks a network and is online, also after a sleep: 1 of 4 steps |

## The four steps to Wi-Fi (set by the maintainer on kernel #255)
| Step | State | Wakes us up |
|---|---|---|
| 1. Boot test of #254 on a 7a | Done 2026-12-23 | |
| 2. Describe the Wi-Fi chip to the kernel | [#473](https://github.com/omamobile/linux-omamobile/pull/473), reviewed, waits for [#254](https://github.com/omamobile/linux-omamobile/pull/254) | #254 merges |
| 3. A memory limit per pool | Works in our kernel; the design is the maintainer's choice, asked on [#255](https://github.com/omamobile/linux-omamobile/pull/255) | They answer. No pull request before that |
| 4. Turn it on in the 7a package | Draft [#1643](https://github.com/omamobile/omamobile/pull/1643); review answered 2026-12-25; then longer sleeps and a day on battery | 2 and 3 merge |

**Open, the biggest one for daily use: asleep, the phone still draws about 390 mA.** Two hours in town on 2026-12-26 (set 43, mobile network on, Wi-Fi out of range): 99 to 81 %, 95 to 98 % of each stretch asleep, 381 to 416 mA in all seven. So the wakes aren't the cause; something stays powered in s2idle. All CPU clusters do reach their sleep state. The 7 Pro, same chip, draws 230 to 310 mA in the same kind of sleep. **[The plan](SLEEP.md).**

**Trip, same day:** the cell stayed on its home network with LTE in every sample; GPS outdoors had a fix after 40 s with 17 satellites, and 17 s with 23 the second time.

**Open bug: no Wi-Fi on the first start after installing packages.** The chip doesn't take its firmware (`MHI did not load image over BHI`, `ret: -110` or `-5`, about 20 s each), and Wi-Fi stays off until the next restart. Seen twice in normal use on 2026-12-26 (12:19 and 14:23 phone time), both on such a start, and caused on purpose once: `touch /usr`, then restart. Two plain restarts before that were fine. The second try in #1643 did **not** rescue it. In those starts the AoC comes up about 1 s late, and Wi-Fi starts together with the sensor proxy. `-110` and `-5` are the same failure: two 20 s timers, and either can end first (m1n1m0th42, from the source). **What to try, in order: [step 2](STATUS.md#step-2-wi-fi-is-gone-on-the-first-start-after-installing-packages).**

## Waiting pull requests
| Pull request | What | Next move |
|---|---|---|
| kernel [#429](https://github.com/omamobile/linux-omamobile/pull/429) | USB link stays up | Theirs. **Approved: push nothing** |
| kernel [#473](https://github.com/omamobile/linux-omamobile/pull/473) | The Wi-Fi chip and its memory pool | Theirs |
| [#1643](https://github.com/omamobile/omamobile/pull/1643) | Wi-Fi at boot (draft) | Review answered 2026-12-25. Derek was right: with one blacklist line the modem had no link when Wi-Fi stopped early, shown on the 7a. Rebase once more after #1672 |

**Merged 2026-12-27:** [#1615](https://github.com/omamobile/omamobile/pull/1615), the modem settings, and [#1672](https://github.com/omamobile/omamobile/pull/1672), the sensors.

**Merged 2026-12-25:** kernel [#474](https://github.com/omamobile/linux-omamobile/pull/474) (Wi-Fi after sleep) and [#1642](https://github.com/omamobile/omamobile/pull/1642) (the 7a's Wi-Fi files). Derek also asks for #474 on the ath11k and MHI mailing lists; that needs Logan's yes.

## What a stranger's 7a lacks today
By our records; nobody has done the clean install that would prove it. The newest image is from 2026-11-24, so what was merged since isn't in it. Ours goes off our phone when theirs is in a released package and works here.

| Somebody installs it today and... | Our phone has | Comes to everyone with |
|---|---|---|
| **after 3 restarts it falls back to Android:** each start uses one of slot B's 3 tries, and nothing marks a good start on this bootloader (`devinfo` 3.19) | `phone tries reset` refills them | [#804](https://github.com/omamobile/omamobile/issues/804). Derek agreed in principle on the 7 Pro's fix, [#1011](https://github.com/omamobile/omamobile/pull/1011); our readings of 2026-12-25 answer his open question there. The 7a then needs the same. A warning before the last try is [#1555](https://github.com/omamobile/omamobile/pull/1555) |
| there is no Wi-Fi | our kernel | #473, #254, the memory limit, [#1643](https://github.com/omamobile/omamobile/pull/1643) (now Wi-Fi only; works without #253, 2026-12-25) |
| the screen doesn't turn with the phone, and there are no light or ear sensors | our kernel and the files by hand | **merged 2026-12-27: [#1672](https://github.com/omamobile/omamobile/pull/1672)**, tried on today's upstream kernel, also after a sleep. Needs no kernel change |
| no speakers and no microphones | our kernel and the files by hand | **works on today's upstream kernel plus one patch of ours** (2026-12-25: both speakers and microphones 0 and 2, by a quiet tone; 1 and 3 stay silent, on our everyday kernel too). The patch is merged ([#488](https://github.com/omamobile/linux-omamobile/pull/488), 2026-12-26); the sound card (`lynx-sound`, tests pass) waits for #1672 |
| the modem settings are missing | the same files by hand | [#1615](https://github.com/omamobile/omamobile/pull/1615), merged 2026-12-27 |
| no calls after a restart until the phone service is started by hand | `phone-cell-boot` | one link in the 7a package, `omamobile-modem-boot.target`, after #1615. Each model proves it first: the 7 Pro did in `device/cheetah/MODEM-PLAN.md`, M4.6 and M4.6b. That target also starts mobile data; ours leaves it off. Written on our branch `lynx-modem-boot`, not sent |
| calls connect without any sound: call audio is off in the 7a package | the setting by hand | the same package, `card` in `50-lynx.conf`, once our calls are written up as proof |
| calls make no sound after a restart | our build of the phone agent | [omatel #5](https://github.com/omamobile/omatel/pull/5); our finished version is offered there |
| a call rings once for 1.5 s, then is quiet (every phone) | the same build | [omatel #14](https://github.com/omamobile/omatel/pull/14), merged 2026-12-26 |
| a call right after another one rings up to 20 s late | a patch | [#1669](https://github.com/omamobile/omamobile/pull/1669) |
| the screen goes dark while it rings | a patch | [#1638](https://github.com/omamobile/omamobile/pull/1638) |
| the caller's name lies over "Reply" | a patch | [#1659](https://github.com/omamobile/omamobile/pull/1659) |
| the Speaker button does nothing in a call | a patch | [#1276](https://github.com/omamobile/omamobile/pull/1276) |
| no sound at the ear | a patch | the listening check, then one line from us |
| the volume keys don't change a call | a patch | [#1338](https://github.com/omamobile/omamobile/pull/1338), then our issue [#1639](https://github.com/omamobile/omamobile/issues/1639) |
| the modem keeps talking with the screen off, and a clean stop counts as a crash | patches | [#1458](https://github.com/omamobile/omamobile/pull/1458), [#1264](https://github.com/omamobile/omamobile/pull/1264) |
| an eSIM isn't used | our build | [#1207](https://github.com/omamobile/omamobile/pull/1207), plus our branch `esim-slot-1207` |
| the USB link drops | our kernel | [#429](https://github.com/omamobile/linux-omamobile/pull/429), approved |
| updates stop on a package conflict | the fix, by hand | #1637, merged; its packages come later ([#1611](https://github.com/omamobile/omamobile/issues/1611)) |

## Known problems, not being worked on
- The first call was silent on the other side; later calls were heard. Cause unknown. The microphone order was suspected and isn't it.
- The phone itself ended two calls after 14 s and 8 s. Not seen since.
- Two forced Wi-Fi chip restarts in a row reset the phone. Only reached by forcing it.
- Slot B can't be marked good on this bootloader (#804), so each boot spends one of 3 tries: `phone tries`, `phone tries reset`.

## Kernels that work
`44-ours` is on the phone (2026-12-28, every check passed; `43-ours` before it): the newest upstream kernel plus [our list](../recipes/kernel.list), built with `scripts/our-build kernel NAME`. Fallbacks: `42-stranger`, `40-no-aoc-link`, `37-shaping`, `32-wifi-keep`, `31-wifi-recovery`, `28-wifi-all`, `20-rebased`. Not `29-no-vt-switch`.
`phone flash` lists them all. Take the next free number from that list, never from a page.

Details: [test results and causes](archive/PLAN.md), [radios](archive/RADIOS.md), [Wi-Fi memory](archive/WIFI-MEMORY.md), [eSIM](archive/ESIM-DAY.md).
