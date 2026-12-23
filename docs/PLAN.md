# Plan: Wi-Fi on the Pixel 7a

Status: 2026-12-23. This is the one checklist; tick items here. Current hardware state: [STATUS.md](STATUS.md). Today's next step: [TONIGHT.md](TONIGHT.md). Older test results: [TESTS.md](TESTS.md).

## The goal (Logan, 2026-12-23)
Daily driving this phone is no longer the aim. The aim is to move the project forward and own a part of it: **Wi-Fi on the Pixel 7a**. The maintainer (derekross) set the target on kernel #255: someone installs Omamobile, picks a network, is online, still online after a sleep, with nothing built by hand, and the Wi-Fi chip can reach only the memory we give it. There is no formal maintainer title upstream (no CODEOWNERS entry); the role is earned by delivering these.

Upstream moved to `github.com/omamobile/` (was `derekross/`).

## Track A: the maintainer's four steps
| # | Step | State | Done when |
|---|---|---|---|
| A1 | Boot #254's three commits alone on a 7a, on today's `omamobile`; report on #254, link on #255 | Claimed on #255 (2026-12-23). Set `22-254-usb` built (upstream + #254 + our USB tuning; say so in the report). Not booted | It boots, USB and modem-link unchanged, reported |
| A2 | The board node (#255), per the maintainer's list | Branch `lynx-wifi-board` done; sets `23-board-plain`, `24-board-bench` | Plain boot: PCIe off, nothing reserved, Bluetooth as before. Bench boot: pool assigned to `ath11k_pci` (it is expected to stop at the allocation limit). Then Logan's Signed-off-by, push, new PR pointing at #255 |
| A3 | The memory limit: a confined pool gives 256 KiB per allocation, ath11k needs up to 2 MiB | Prototype: per-pool segment size (branch `test/wifi-poollimit`, set `25-wifi-poollimit`). **Not discussed upstream yet** | Wi-Fi works from the pool with the global limit unchanged; design agreed with the maintainer before any PR |
| A4 | Turn it on: our start script in the 7a package, longer sleeps, a day on battery | Not started; waits on A2, A3 and #251 to #253 | Online after a plain boot with nothing by hand |

### A3 design notes (for the conversation with the maintainer)
- Today `IO_TLB_SEGSIZE` (128 slots of 2 KiB) is one global number. Our test builds raised it to 2048 for every pool on every phone; that is not mergeable.
- Prototype: `segsize` becomes a field of the pool; restricted pools may ask for more through a device-tree property (`max-contiguous-size`); everything else keeps 128.
- Open questions: a device-tree property for a software limit may be refused by the DT maintainers (alternative: derive it from the pool size); it changes core DMA code, so it may belong on the mainline list; search cost grows with segment size, so measure throughput.
- Ruled out 2026-12-23: confining Wi-Fi with the `pcie_1` System MMU instead. `pcie-gs201-sysmmu.c` upstream records that the PCIe and UFS masters share VID 0, so it cannot fence Wi-Fi without also fencing storage.
- Smaller ath11k requests alone don't work: the link descriptor banks are capped at 8, so shrinking each bank cannot hold the total.

## Track B: the other gates upstream lists as unproven (`device/lynx/AOC-WIFI-PLAN.md`)
| # | Test | Command | Pass | State |
|---|---|---|---|---|
| B1 | Reconnect | `phone test wifi reconnect 20` | 20 of 20, no new driver errors | **PASS on set 20, 2026-12-23**: 20 of 20, back online in 0 to 5 s, 0 new driver errors |
| B2 | Repeated cold starts | `phone test wifi boots 10` | 10 of 10 | **PASS on set 20, 2026-12-23**: 10 of 10, kernel `7.3.0-rc6-omamobile-push1-g2b4ead647c76` |
| B3 | Sustained traffic with Bluetooth on | `phone test wifi traffic 30` | every download complete, no errors | running on set 20, 2026-12-23 15:27. The first try stopped counting at 182 of 182: the public server refused more (429), so the laptop now serves the data |
| B4 | Suspend and resume | `phone test sleep 50 60`, then `phone test sleep result` | 50 of 50. Another 7a saw 3 resets in a few dozen sleeps (js-surya, #36) | 13 of 13 on 2026-12-17 |
| B5 | Sleep on battery, cable out | needs a person | no reset | not run |
| B6 | Bluetooth audio while Wi-Fi transfers | needs earbuds | no dropouts | not run |

Run B1 to B4 on set 20 first (the working stack), then on set 25. Post results with `uname -r` and package versions.

## Track C: stay current without breaking the phone
| # | Item | Now → upstream (2026-12-23) | Note |
|---|---|---|---|
| C1 | Record the installed package list and keep the old packages for rollback | | do this first |
| C2 | `omamobile-device-lynx` | 0.2.13 → 0.2.16 | read its changes first (boot marking, start units) |
| C3 | `omamobile-shell`, `-omarchy`, `-settings`, `-audio` | 0.2.181 → 0.2.185, 0.1.62 → 0.1.66, 0.1.5 → 0.1.8, ? → 0.5.23 | |
| C4 | `omamobile-modem-sit` | 0.3.56 → 0.3.57 | run `phone sim slot off` first |
| C5 | Rebase kernel branches on today's `omamobile` weekly | last: 2026-12-22 | `scripts/build-set` refuses a tree without the USB and reboot-reason commits |
After each update: `phone test`, then B1. Anything worse: put the old package back and write it here.

## Track D: other upstream items (only when A and B wait on someone)
- #429 (our USB tuning): open, waiting.
- #804 (slot marking): waits for the maintainer; use `phone tries` meanwhile.
- #1210, #767, #1457: comments wait on measurements (PDF section 7).

## Needs Logan in person (later)
Fingerprint enroll, eSIM activation string and carrier questions (`ESIM-DAY.md`), GPS outdoors, Authenticator sign-in, Pixel 9 carrier settings.

## Rules that keep the phone reachable
1. Every kernel carries the USB tuning and the reboot-reason commit (enforced by `scripts/build-set`).
2. Slot B only; stock stays on slot A; `phone tries` before long unattended stretches.
3. Set 20 (`20-rebased`) is the known-good set: `phone flash 20-rebased`.
