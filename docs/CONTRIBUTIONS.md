# What we can send upstream

Status: 2026-12-16, checked against open and closed threads that night. Nothing on this page is sent unless it says SENT.
Rule: the owner of an area goes first; we send what only this phone can show. Run `phone upstream` before starting any item.

## Who owns what on the 7a
| Area | Owner | Where |
|---|---|---|
| Keys, charger, torch, haptics, sleep | pgattic | merged; sleep notes on #36 |
| Sub-PMIC, GPS, fingerprint, cameras, audio, modem | FlorencioJP | #413-#415 landed, #1437; working sources in their `omamobile-lynx-lab` branch |
| Display, GPU | cx3301J | kernel #202, waits for #181 |
| Wi-Fi | latentoperator | kernel #251-#255 |

## Send, in this order
| # | What | Why it is ours | State |
|---|---|---|---|
| 1 | Merge of #429 (USB) | Our PR | Approved. Only answer questions; push nothing |
| 2 | **Fastboot restart for the 7a**: kernel device tree, plus the package blacklist line | No thread covers it. The 7 Pro got the same two halves (omamobile#534) | **Kernel half MERGED 2026-12-17 (linux-omamobile#434).** Package half open as omamobile#1488 |
| 3 | **Wi-Fi from the pool survives sleep**: 13 of 13 | Answers the next question on #255 | **SENT 2026-12-16** |
| 4 | Power baseline row for the 7a | Table has no 7a row; the maintainer invites them | After the recipe run in [TESTS.md](TESTS.md) |
| 5 | Test of #427 (vibration stopped before sleep) | Its author says no phone has booted it | **SENT 2026-12-16:** it fixes a real case. Without it, a vibration playing at sleep gets its stop 5 s after the wake |

## Sent 2026-12-17
- **linux-omamobile#202, DVFS clocks:** the maintainer asked cx3301J for one boot without the "skip DVFS clocks" commit and five reads. We did it on the 7a (set `7-dvfs-test`, `gf5f293f59a1e`): DECON binds, reads MIF 2028 MHz and DISP 400 MHz, nothing deferred, `clk_acpm` loaded. So the commit's stated reason ("the 7a has no DVFS clocks") looks wrong. Posted as a comment; they decide what to do with the commit.

## Wait, and why
| What | Waiting for |
|---|---|
| Larger swiotlb segments (`IO_TLB_SEGSIZE` 2048) | The maintainer's answer on #255. It changes memory handling for every phone, so the shape is theirs to pick |
| Boot services for the 7a (audio chip, mics, Wi-Fi) | The kernel parts landing. The maintainer asked on #36 that Wi-Fi at boot not be copied around without a pool. Ours refuses without one, and is upstream's own pattern, so it becomes a small package PR then. Microphones: FlorencioJP's answer on #36 |
| Vibration without firmware files | Low need: upstream now extracts the firmware for the 7a. It also edits the same code as #427 and #384, so offer it after those |
| Voice bar that knows about online dictation | Ask first in an issue. Upstream's dictation is on-device; sending speech to a company is a product choice, not a bug |
| RFCOMM | The maintainer prefers #833, which adds a rule we lack. We report our earbuds result there |
| Fingerprint | #1273 (owner's consent), then #1437, then Logan's yes at that moment |

## Small bugs seen here, each needs a recheck on current `main`
- `fbd-ledctrl` missing: an LED error every boot.
- Long lines cut off by the pager on a narrow terminal.
- Terminal key row is half the height of the letters.
- `pacman` refuses everything on images built with `--local`.

## Not doing
- Another Wi-Fi, display, audio or camera port beside the ones above.
- Our own installer, settings store or distribution. `scripts/phone` stays a personal remote control; anything generally useful goes into upstream's `tools/`.
- Dashboard and keyboard scripts: personal, stay here.

## Rules that bind us (upstream AGENTS.md)
- Kernel commits carry Logan's own `Signed-off-by`; the AI never adds it, and is credited with `Assisted-by:`.
- One subsystem per branch. Say exactly what ran and what didn't. No identifiers, vendor files or raw logs.
