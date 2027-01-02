# Sleep: from 11 hours to days

As of 2026-12-31. The biggest problem for daily use, on every Tensor phone here. **Now:** about 192 mA asleep with fixes 1 to 3 below (they are in our build; upstreaming in part). Next: the modem's share, then job B.

## Where we are
| Phone, state | Battery current | Full battery lasts |
|---|---|---|
| **Our 7a asleep with our three fixes**, dark screen, SIM and Wi-Fi on (2026-12-28, 8-minute stretches) | **192 mA** | about 22 h |
| Our 7a before them, outdoors (2026-12-26) | 393 mA | 11 h |
| 7 Pro asleep, Wi-Fi kept ([its plan](https://github.com/omamobile/omamobile/blob/main/device/cheetah/SUSPEND-PLAN.md)) | 312 mA | 16 h |
| 7 Pro asleep, modem off, two nights | 228 and 234 mA | 21 h |
| Stock Android asleep, 7 Pro | 32 to 50 mA | days |

**What that tells us**
- The phone does sleep: 95 to 98 % of the time. Fewer wakes would gain almost nothing.
- Our kind of sleep (s2idle) stops the processor cores, but the chip around them, the memory and the power rails stay on. That is a floor of about 230 to 310 mA on the same chip.
- So there are two jobs. **A:** the 80 to 160 mA we use above that floor. **B:** the floor itself, which only real deep sleep (SYS_SLEEP) removes.

## Job A: what the 7a wastes above the floor (1 to 3 done, 4 open)
### The suspects, as found 2026-12-26
| | What stays on | Seen on our phone | Fix | Saved elsewhere, not measured here |
|---|---|---|---|---|
| 1 | **The dark screen keeps drawing** | 60 black frames a second with the screen off, and the display driver has no step that stops them for sleep. With `screen_off=2` it is 0, and 60 again after waking, three out of three | `gs_decon screen_off=2`, as the 7 Pro, 8 Pro and 9a have it: `recipes/packages/screen-off-lynx.patch` | 6 Pro: about 67 mA, awake with a dark screen |
| 2 | **The Wi-Fi link never rests** | Link saving reads 0, the policy reads `performance` | Two halves. `omamobile-modem-start` turns link saving off for every device: it should do that for the modem only. And the 7a's board file lacks `supports-clkreq` ([kernel #269](https://github.com/omamobile/linux-omamobile/pull/269)) | Pixel 7: 177 mW, about 45 mA, awake with a dark screen. On the 9a the lighter state alone saved nothing |
| 3 | **Memory stays fast** | 1352 MHz, the lowest our driver allows, for the display's sake | 421 MHz, only while asleep. Needs fix 1, or the display starves | 9a: 371 to 314 mA asleep, but from 2028 MHz. From our 1352 it will be less |
| 4 | **The modem** | On during the trip | **Measured 2026-12-31: nothing that shows** (192, 193 mA on; 192, 192 off) | 7 Pro: about 80 mA less with the modem off and Wi-Fi unloaded together |
| 5 | **The sensor chip** | Runs for pick-up, twist and steps, new since that day | None yet: measure first | Not known |

**Measured 2026-12-28,** asleep with the screen dark and SIM and Wi-Fi on, 8-minute stretches run from the battery (the gauge resolves about 15 mA over that):

| What | mA from the battery |
|---|---|
| Neither | 341, 326 |
| Fix 1 (screen stops) | 267, 267 |
| Fixes 1 and 3 (and memory at 421 MHz) | 252, 252 |
| Fixes 1, 2 and 3, as the build now has them | 192, 193 |
| Fixes 1 and 3, sensor service stopped (suspect 5) | 252, 252 |

All three fixes are in our build. Fix 2 is two parts that must go together: the kernel keeps ASPM off the modem's own link, and on the 7a `omamobile-modem-start` leaves the policy at `powersupersave` instead of `performance`. Without the kernel part the modem's link rests too, which was never tested. The sensor chip costs nothing that shows. The modem also wakes the phone early now and then (`cp2ap_wakeup`), mostly in the first two minutes; suspect 4, the modem itself, has no number yet.

### How to measure
**Not while charging near full.** Above about 90 % charging slows down by itself. That hid everything in a four-sleep test on 2026-12-26, and it makes the "65 mA" read that evening worthless.

With `input_off` the battery gauge shows what the phone really uses, with the cable in:
1. `echo 1 > /sys/module/max77759_charger/parameters/input_off`, then a `charge_control_end_threshold` below the present charge. **First check:** the current turns negative, and USB stays up.
2. Compare in the order old, new, new, old, four minutes each, asleep. Take the difference in `charge_counter`. `private/tools/sleepab.sh` does this for the screen; add the other switches.
3. Put back: the threshold to 100, `input_off` to 0. **Check that it charges again.**

If `input_off` doesn't work, measure awake with a dark screen below 80 % charge: one busy core shows clearly there.

### Left
**Job A is done.** The modem, measured stopped against running on 2026-12-31 (`omamobile-sitd` and `omamobile-modem` stopped, the CP logged OFFLINE; 8 minutes each, on a SIM registered to LTE), costs under the gauge's 15 mA. What is left is job B. Upstream already has [a plan for deep sleep](https://github.com/omamobile/omamobile/issues/988) (9a), [slower memory with the screen off](https://github.com/omamobile/omamobile/issues/1210) and [quieter modem polling](https://github.com/omamobile/omamobile/pull/1202): join those, don't build our own. Measuring script: `private/tools/sleepab.sh` (needs kernel `44-sleep-b` for `input_off`), run with `systemd-run` and no ssh session open. **Stop** when two things in a row save under 10 mA; then job B is the better use of time.

## Job B: real deep sleep
**2027-01-01:** a first read of the firmware's sleep counters ([`modules/flexpmu-dbg`](../modules/flexpmu-dbg/README.md)) hard-reset the 7a: APM SRAM is not safe to read just because Google's kernel reads it. Same kind of result as the 9a's ([omamobile#988](https://github.com/omamobile/omamobile/issues/988)). Find which offset before reading more. C2 idle states are already in our gs201 tree.

Nobody in this project has it on our chip. **2027-01-01:** the 9a work on #988 stopped 2026-11-22 with a series for idle states and SICD built, never run and not pushed; we asked its author for a branch and offered the 7a. The 7 Pro's plan (its section 5) lists what Linux lacks, from Google's published source, and says it was entered repeatedly outside this project, at 32 to 50 mA. A development kernel for the 9 Pro XL measured 65 mA inside sleep.

| | Part | Good enough to go on when |
|---|---|---|
| 0 | **On paper.** Read section 5 again, the 9 Pro XL's `SLEEP-PLAN.md`, and [kernel #412](https://github.com/omamobile/linux-omamobile/pull/412). Ask upstream who works on it and offer the 7a | Nobody has it nearly done, or we agreed on a share |
| 1 | **The right wake-up bit for each pin:** #412, open, run by us on the 7a. Without it the power key may not wake the phone | It is in our kernel (it is today) |
| 2 | **A driver for the power controller's sleep sequence,** with saving and restoring 545 clock registers | It builds, loads, and changes nothing until it's asked |
| 3 | **Pin states during sleep,** or Bluetooth, the modem and storage lose power | Every pin we use has one, checked against Google's list |
| 4 | **Bringing back** storage, buses, memory protection and the Wi-Fi link after a wake | Each comes back in the kernel's own partial sleep tests (`pm_test`) |
| 5 | **The first real one:** modem and Wi-Fi off, woken by the clock after 20 s, crash log on | It wakes three times out of three, storage without an error |
| 6 | **Power rails that follow the chip into sleep** | The number drops towards 50 mA |
| 7 | Modem, Wi-Fi, a call, a night | It replaces today's sleep, with a switch back |

- **Risk:** a phone that doesn't wake until its buttons restart it. Nothing is written to protected parts. So Logan is near for part 5, and today's sleep stays the default until part 7.
- **Never** clear `MIF_ALWAYS_ON`: it is reported to reset the phone, and Google's code never does it.
- **Stop** and write it up if part 5 fails in three different ways without a cause we understand.
