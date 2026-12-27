# Sleep: from 11 hours to days

As of 2026-12-26. The biggest problem for daily use, and the same one on every Tensor phone here.

## Where we are
| Phone, state | Battery current | Full battery lasts |
|---|---|---|
| **Our 7a asleep**, mobile network on, Wi-Fi out of range (2026-12-26, seven stretches, 381 to 416 mA) | **393 mA** | 11 h |
| 7 Pro asleep, Wi-Fi kept ([its plan](https://github.com/omamobile/omamobile/blob/main/device/cheetah/SUSPEND-PLAN.md)) | 312 mA | 16 h |
| 7 Pro asleep, modem off, two nights | 228 and 234 mA | 21 h |
| Stock Android asleep, 7 Pro | 32 to 50 mA | days |

**What that tells us**
- The phone does sleep: 95 to 98 % of the time. Fewer wakes would gain almost nothing.
- Our kind of sleep (s2idle) stops the processor cores, but the chip around them, the memory and the power rails stay on. That is a floor of about 230 to 310 mA on the same chip.
- So there are two jobs. **A:** the 80 to 160 mA we use above that floor. **B:** the floor itself, which only real deep sleep (SYS_SLEEP) removes.

## Job A: what the 7a wastes above the floor
Ranked by what we know, not yet measured on our phone. One change at a time, each against a normal stretch right before and after it.

| | Suspect | Why | How to tell |
|---|---|---|---|
| 1 | **Modem** | On during the trip. The 7 Pro used about 80 mA less with it off and Wi-Fi unloaded; the two were not separated | sleep with the modem stopped |
| 2 | **Wi-Fi chip and its link** | On the 6 Pro, unloading it saved about 115 mA. Ours was searching in town, with no network in range | sleep with `ath11k_pci` unloaded |
| 3 | **Memory clock** | Our build scales it, but never below 1352 MHz because of the display. The 9a drew 371 mA asleep at 2028 MHz and 314 mA at 421 MHz | read the rate at sleep; then let it go to 421 MHz only while the screen is off |
| 4 | **Screen and touch** | On the 7 Pro the panel only sleeps with a display driver setting; touch keeps scanning | read the driver's setting and the panel's supply |
| 5 | **Sensor chip** | It runs all the time for pick-up, twist and steps, all new since today | sleep with the three switched off |

**Found on 2026-12-26, by reading the phone (nothing changed for good, work parked):**
- **The dark screen keeps drawing.** With the screen off our 7a still sends 60 black frames a second, and nothing in the display driver stops them for sleep. With `gs_decon screen_off=2`, as the 7 Pro, 8 Pro and 9a set it, it sends 0 and draws again after, three times out of three; nobody has looked at the panel itself yet. The option is in our recipe (`screen-off-lynx.patch`), not on the phone. Saving not known: one awake reading said about 65 mA, but at 90 % charge, where the number can't be trusted.
- **The Wi-Fi link never rests.** `omamobile-modem-start` turns PCIe link saving off for every device, not just the modem, and the 7a's board file lacks `supports-clkreq` ([kernel #269](https://github.com/omamobile/linux-omamobile/pull/269)). On the Pixel 7 the deeper states saved 177 mW with the screen off, about 45 mA.
- **Memory** sits at 1352 MHz. A change that drops it to 421 MHz only for sleep is written.

The last two are on kernel branch `ours/44-sleep`: built once, never flashed. It also has a test switch that is meant to run the phone from its battery with the cable in (`input_off`, not built or tried).

**Measuring with the cable in fails near full:** charging slows down by itself above about 90 %, and that hid everything in a four-sleep comparison. Use the test switch, or stay well below that.

## Job B: real deep sleep
Nobody has it working in this project. The 7 Pro's plan (its section 5) lists what Linux lacks on our chip, from Google's published source, and says it was entered repeatedly outside this project at 32 to 50 mA. In order of dependency:
1. A driver for the power controller's sleep sequence, with saving and restoring 545 clock registers.
2. The right wake-up bit for each pin: [kernel #412](https://github.com/omamobile/linux-omamobile/pull/412), open, already run by us on the 7a. **Without it the power key may not wake the phone.**
3. Pin states during sleep, or Bluetooth, the modem and storage lose power.
4. Bringing back storage, buses, memory protection and the Wi-Fi link after a wake.
5. Power rails that follow the chip into sleep.

The risk is a phone that doesn't wake until it is restarted by its buttons, not a broken one: nothing is written to protected parts. It is weeks of work, and it helps the 7, 7 Pro and 7a alike. **First step, on paper:** ask who already works on it, before we write any of it.

## Order
1. Read the phone's state (clocks, power domains, display setting), no change.
2. Job A, suspects 1 to 5.
3. Send upstream what helps every 7a. Already known: upstream's 7a doesn't switch the memory clock driver on at all, only the 7 does; our build has had it on for a while.
4. Job B, starting with the question.
