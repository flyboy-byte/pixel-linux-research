# Track: Hardware

As of 2026-12-30. Priorities and open requests: [STATUS](STATUS.md).

**Works on our 7a, with our builds:** USB, Wi-Fi, Bluetooth, sound, calls, mobile data, GPS, sensors, fingerprint.
**Goal:** someone installs Omamobile on a 7a, picks a network and is online, also after a sleep: 1 of 4 steps.

## The four steps to Wi-Fi (set by the maintainer on kernel #255)
| Step | State | Wakes us up |
|---|---|---|
| 1. Boot test of #254 on a 7a | Done 2026-12-23 | |
| 2. Describe the Wi-Fi chip to the kernel | [#473](https://github.com/omamobile/linux-omamobile/pull/473), reviewed, waits for [#254](https://github.com/omamobile/linux-omamobile/pull/254) | #254 merges |
| 3. A memory limit per pool | Works in our kernel; the design is the maintainer's choice, asked on [#255](https://github.com/omamobile/linux-omamobile/pull/255) | They answer. No pull request before that |
| 4. Turn it on in the 7a package | Draft [#1643](https://github.com/omamobile/omamobile/pull/1643); review answered 2026-12-25; then longer sleeps and a day on battery | 2 and 3 merge |

**Sleep** draws about 192 mA with our three fixes (2026-12-28, from 334): [SLEEP](SLEEP.md).

**Wi-Fi after installing packages:** the chip didn't take its firmware on the first start; fixed in the start script in #1643 (8 of 8 starts, 2026-12-28). Why the first try fails is unknown.

## What a stranger's 7a lacks today
By our records; no clean install has proved it. The newest image is from 2026-11-24. Merged since and coming with the next one: modem settings, call ringing fixes and the call card. Drop our copy of a fix when theirs is released and works here.

| Somebody installs it today and... | Our phone has | Comes to everyone with |
|---|---|---|
| **after 3 restarts it falls back to Android:** each start uses one of slot B's 3 tries, and nothing marks a good start on this bootloader (`devinfo` 3.19) | `phone tries reset` refills them | [#804](https://github.com/omamobile/omamobile/issues/804). Derek agreed in principle on the 7 Pro's fix, [#1011](https://github.com/omamobile/omamobile/pull/1011); our readings of 2026-12-25 answer his open question there. The 7a then needs the same. A warning before the last try is [#1555](https://github.com/omamobile/omamobile/pull/1555) |
| there is no Wi-Fi | our kernel | kernel #254, #473, the memory limit, [#1643](https://github.com/omamobile/omamobile/pull/1643) |
| the screen doesn't turn with the phone, no light or ear sensors | our packages | **merged** (#1672); comes with the next image |
| no speakers and no microphones | our kernel and the files by hand | **works on today's upstream kernel plus one patch of ours** (2026-12-25: both speakers and microphones 0 and 2, by a quiet tone; 1 and 3 stay silent, on our everyday kernel too). The patch is merged ([#488](https://github.com/omamobile/linux-omamobile/pull/488), 2026-12-26); the sound card is sent as [#1766](https://github.com/omamobile/omamobile/pull/1766); speaker protection still has to be enabled by hand |
| no calls after a restart until the phone service is started by hand | `phone-cell-boot` | [#1737](https://github.com/omamobile/omamobile/pull/1737), open |
| calls connect without any sound: call audio is off in the 7a package | the setting by hand | the same package, `card` in `50-lynx.conf`, once our calls are written up as proof |
| the Speaker button does nothing in a call | a patch | [#1276](https://github.com/omamobile/omamobile/pull/1276) |
| no sound at the ear | a patch | the listening check, then one line from us |
| the volume keys don't change a call | a patch | [#1338](https://github.com/omamobile/omamobile/pull/1338), then our issue [#1639](https://github.com/omamobile/omamobile/issues/1639) |
| the modem keeps talking with the screen off, and a clean stop counts as a crash | patches | [#1458](https://github.com/omamobile/omamobile/pull/1458), [#1264](https://github.com/omamobile/omamobile/pull/1264) |
| an eSIM isn't used | our build | [#1207](https://github.com/omamobile/omamobile/pull/1207), plus our branch `esim-slot-1207` |
| the USB link drops | our kernel | [#429](https://github.com/omamobile/linux-omamobile/pull/429), approved |
| updates stop on a package conflict | the fix, by hand | **merged** (#1637); packages come later ([#1611](https://github.com/omamobile/omamobile/issues/1611)) |

## Known problems, not being worked on
- The first call was silent on the other side; later calls were heard. Cause unknown. The microphone order was suspected and isn't it.
- The phone itself ended two calls after 14 s and 8 s. Not seen since.
- Two forced Wi-Fi chip restarts in a row reset the phone. Only reached by forcing it.
- Slot B can't be marked good on this bootloader (#804), so each boot spends one of 3 tries: `phone tries`, `phone tries reset`.

## Kernels that work
`45-ahl` is on the phone (2026-12-30: `44-ours` plus `CONFIG_UDMABUF`), built with `scripts/our-build` / `scripts/build-set` from [our list](../recipes/kernel.list). Fallbacks: `44-ours`, `32-wifi-keep`. Not `29-no-vt-switch`.
`phone flash` lists them all. Take the next free number from that list, never from a page.

Old test results and causes, for reference: [plan history](archive/PLAN.md), [radios](archive/RADIOS.md), [Wi-Fi memory](archive/WIFI-MEMORY.md), [eSIM](archive/ESIM-DAY.md).
