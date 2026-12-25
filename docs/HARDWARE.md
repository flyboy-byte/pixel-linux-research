# Track: Hardware

As of 2026-12-25. State: **moving again.** Two merged on 2026-12-25; [#1643](https://github.com/omamobile/omamobile/pull/1643) has its review answered.

| | |
|---|---|
| **Done** | USB, Wi-Fi, Bluetooth, sound, calls, mobile data and fingerprint work on the 7a, with our own builds |
| **Upstream** | Wi-Fi after sleep and the Wi-Fi files are merged; the chip's description and the switch that turns it on aren't |
| **Our contribution** | 10 merged, 4 waiting |
| **Goal** | Someone installs Omamobile on a 7a, picks a network and is online, also after a sleep: 1 of 4 steps |

## The four steps to Wi-Fi (set by the maintainer on kernel #255)
| Step | State | Wakes us up |
|---|---|---|
| 1. Boot test of #254 on a 7a | Done 2026-12-23 | |
| 2. Describe the Wi-Fi chip to the kernel | [#473](https://github.com/omamobile/linux-omamobile/pull/473), reviewed, waits for [#254](https://github.com/omamobile/linux-omamobile/pull/254) | #254 merges |
| 3. A memory limit per pool | Works in our kernel; the design is the maintainer's choice, asked on [#255](https://github.com/omamobile/linux-omamobile/pull/255) | They answer. No pull request before that |
| 4. Turn it on in the 7a package | Draft [#1643](https://github.com/omamobile/omamobile/pull/1643); review answered 2026-12-25; then longer sleeps and a day on battery | 2 and 3 merge |

## Waiting pull requests
| Pull request | What | Next move |
|---|---|---|
| kernel [#429](https://github.com/omamobile/linux-omamobile/pull/429) | USB link stays up | Theirs. **Approved: push nothing** |
| kernel [#473](https://github.com/omamobile/linux-omamobile/pull/473) | The Wi-Fi chip and its memory pool | Theirs |
| [#1615](https://github.com/omamobile/omamobile/pull/1615) | Modem settings the 7a package lacked | Theirs |
| [#1643](https://github.com/omamobile/omamobile/pull/1643) | Wi-Fi at boot (draft) | Review answered 2026-12-25. Derek was right: with one blacklist line the modem had no link when Wi-Fi stopped early, shown on the 7a. Rebase once more after #1615 |

**Merged 2026-12-25:** kernel [#474](https://github.com/omamobile/linux-omamobile/pull/474) (Wi-Fi after sleep) and [#1642](https://github.com/omamobile/omamobile/pull/1642) (the 7a's Wi-Fi files). Derek also asks for #474 on the ath11k and MHI mailing lists; that needs Logan's yes.

## What we carry ourselves, and when it goes away
By our records; nobody has done the clean install that would prove it.

Merged isn't enough: ours goes when theirs is in a released package and works on the 7a.

| On the phone | Goes away after this merges |
|---|---|
| Our kernel build (USB, Wi-Fi, sleep, modem nodes) | #429, #473, #474, #254 and the memory limit |
| `phone-fixes`: Speaker button, screen off in calls, clean modem stop | [#1276](https://github.com/omamobile/omamobile/pull/1276), [#1458](https://github.com/omamobile/omamobile/pull/1458), [#1264](https://github.com/omamobile/omamobile/pull/1264) |
| `phone-fixes`: volume keys in a call | [#1338](https://github.com/omamobile/omamobile/pull/1338), then our issue [#1639](https://github.com/omamobile/omamobile/issues/1639) |
| `phone-fixes`: sound from the earpiece | The listening check passes, then we offer one line |
| eSIM from the 7a's own chip | [#1207](https://github.com/omamobile/omamobile/pull/1207), plus our follow-up on branch `esim-slot-1207` |
| `aquamarine` and `mesa` from the update fix, installed by hand | [#1637](https://github.com/omamobile/omamobile/pull/1637) |

## Known problems, not being worked on
- The first call was silent on the other side; later calls were heard. Cause unknown. The microphone order was suspected and isn't it.
- The phone itself ended two calls after 14 s and 8 s. Not seen since.
- Two forced Wi-Fi chip restarts in a row reset the phone. Only reached by forcing it.
- Slot B can't be marked good on this bootloader (#804), so each boot spends one of 3 tries: `phone tries`, `phone tries reset`.

## Kernels that work
`37-shaping` is on the phone. Fallbacks: `32-wifi-keep`, `31-wifi-recovery`, `28-wifi-all`, `20-rebased`. Not `29-no-vt-switch`.
`phone flash` lists them all. Take the next free number from that list, never from a page.

Details: [test results and causes](archive/PLAN.md), [radios](archive/RADIOS.md), [Wi-Fi memory](archive/WIFI-MEMORY.md), [eSIM](archive/ESIM-DAY.md).
