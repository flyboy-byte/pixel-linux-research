# Tracks: what is in flight, and how to keep them apart

Status: 2026-12-24. Read this to find the right track, then open only that track's page. Hardware state is in [STATUS.md](STATUS.md).

| Track | State | Its page | Its code |
|---|---|---|---|
| **1. Wi-Fi on the 7a** (the main goal) | Active. PRs #473 and #474 are in review; the memory limit waits for the maintainer's answer on #255 | [PLAN.md](PLAN.md); background: [WIFI-MEMORY.md](WIFI-MEMORY.md) | kernel branches `test/254-usb`, `test/255-usb`, `test/wifi-poollimit`, `lynx-wifi-board`, `swiotlb-pool-segsize`; sets 22 to 28; 7a package with Wi-Fi: omamobile branch `lynx-wifi-package` (local); `phone test wifi` |
| **2. Cellular, modem, eSIM** | Active. A real eSIM line registers for voice and texts; a call connects and is heard on the 7a (2026-12-24). Next: a call that proves the microphone fix, then text messages | [ESIM-DAY.md](ESIM-DAY.md), [RADIOS.md](RADIOS.md); carrier and line details only in `private/notes/` | omamobile branches `esim-slot-1207`, `lynx-call-mics` (local); `phone sim`, `phone esim` |
| **3. Upkeep** | Weekly | [PLAN.md](PLAN.md) track C, [LESSONS.md](LESSONS.md) | kernels `test/lynx-2026-12-24` (set 28, current) and `test/lynx-2026-12-22` (set 20, fallback), `scripts/phone`, `scripts/build-set` |
| **4. New devices, offline screening** | Merged, idle | [ports/infiniti.md](../ports/infiniti.md), [NEW-DEVICE.md](../../skills/mobile-linux/references/new-device.md) | `scripts/port-*`; from the ChatGPT branches |
| **5. Android apps (ATL)** | Active on the `atl/probe` branch | `docs/ATL.md` on that branch | branch `atl/probe` |
| **6. Next project** | Not started | its own page, `docs/<name>.md` | its own branch and worktree |

Fencecraft's cellular questions belong to the Fencecraft repository, not here.

## Shared things, one user at a time
| Thing | Rule |
|---|---|
| The phone (Device B) | One track flashes at a time. While a `phone flash` is waiting for the bootloader, nothing else flashes |
| `scripts/phone` | Don't edit it while a command from it is still running; restart that command after an edit |
| Kernel build tree `upstream/kernel-tonight/linux` | One build at a time. It is only ever set with `checkout --detach`; work happens in a worktree per branch |
| `upstream/wt-omamobile-tonight` (overlays, builder) | Shared by every set; a new overlay is added, existing ones are not changed for one experiment |
| Set numbers | Next is **29**. Never reuse a number |
| This repo | It is public. Another agent works on its own branch and worktree, and merges when Logan says |

## Starting a new track
1. A row in the table above and one page, `docs/<name>.md`, with its goal in one line, its next step and what it may touch.
2. A branch `<name>/...` in this repo, and `<name>` kernel branches in their own worktree if it needs kernel work.
3. Does it need the phone? Say so on its page, and check the flash rule above.

## Older pages, kept for reference
`NEXT-BUILD.md`, `DEV-LOOP.md`, `PICTURE.md` (2026-12-17), `OPUS-REVIEW.md`, `KEYBOARD-ASSESSMENT.md` (2026-12-16). Check their dates before acting on them.
