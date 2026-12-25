---
name: mobile-linux
description: Engineer mobile Linux on an Android phone (Omamobile on Pixel phones so far) - understand how the kernel, device tree, firmware and desktop fit together, find the cause of a hardware or interface bug, make the change the cheapest way, flash safely, and get it merged upstream. Also screens new phone models offline. Use when working with a phone running or about to run mainline Linux, fastboot, boot slots, a device port, or a driver that works on one phone and not another.
---

# Mobile Linux

Learned on a Pixel 7a (`lynx`, Tensor G2) with Omamobile, December 2026. The home repo is `~/projects/phone`; its `docs/STATUS.md` says where things stand. Pixel or Omamobile facts are marked as such: on another phone, keep the reasoning and look up the facts.

| For | Read |
|---|---|
| Commands, flashing, recovery on the 7a | [pixel-omamobile.md](references/pixel-omamobile.md) |
| Where bugs hide, with real causes | [debugging.md](references/debugging.md) |
| Getting a change merged | [contributing.md](references/contributing.md), with the general [`oss-contribute`](https://github.com/flyboy-byte/oss/tree/main/skill/oss-contribute) skill |
| A phone that has no port yet | [new-device.md](references/new-device.md), and [port-screening.md](references/port-screening.md) before you own it |

## The whole system in one picture
A phone feature is a chain. When it doesn't work, one link is missing, and the work is finding which.

```
app / desktop  →  service  →  driver  →  device tree  →  firmware  →  power and clocks  →  chip
(Hyprland, shell) (systemd,   (kernel    (what is on     (files from   (regulators, PMU,
                   sitd, audio) module)   this board)     stock image)  the audio processor)
```

- **Device tree** says what is on this board and how it's wired. Most "works on the 7 Pro, not on the 7a" bugs live here.
- **Firmware** comes from the phone's own stock image. The wrong version loads fine and crashes later.
- **Other processors** matter: on the Pixel 7 family the Wi-Fi chip only answers while the audio processor runs.
- **Services** decide order at boot. A right driver started at the wrong time looks broken.

## Think, then change
1. **Say what the feature needs, link by link.** Read the driver and the device tree. You usually find the missing link by reading.
2. **Compare with something that works:** stock Android on the same phone, or the closest supported sibling. The difference is the lead.
3. **Form one explanation that fits every symptom.** If it leaves one out, it's probably wrong. The awkward detail is the clue.
4. **Find the observation that separates your two best explanations.** One such look beats twenty repeat runs.
5. **Fix the cause,** in the layer that owns it. A retry or a delay that hides it isn't the fix, though it can be a safety net.
6. **Confirm once:** broken without the change, right with it. Repeat only for faults that come and go.

Before starting, ask who gets something from the fix. A fault everyone with this phone hits deserves days of real engineering. A cosmetic bug in one app doesn't. When effort stops buying understanding, step back: a different layer, somebody else's work, or a more useful problem.

## Make the change the cheapest way

| Change | How | Flash? |
|---|---|---|
| Setting, script, interface | edit over SSH | No |
| Package or app | build, copy, `pacman -U` | No |
| Driver that is a module | rebuild it for the running kernel, swap it (`phone mod`) | No |
| Code built into the kernel | new `boot` image | Yes |
| Device tree | the image that carries it (7a: `vendor_kernel_boot`, with `boot`) | Yes |

Look in `/proc/config.gz` first. A missing feature whose parent is a module can often be added live.

## Stay able to go back
Flashing is safe when stock is on the other slot, a known-good image is on disk, and USB networking is in the kernel. With those three, be bold. What can't be undone: relocking, older factory images (anti-rollback), and writes to bootloader, radio or calibration partitions. Back up the radio data once, early, and keep it private.

## Carry less over time
Each local fix costs something at every update. For each one, know what would replace it upstream, move to theirs when it lands, and delete yours. Progress is a phone that needs less of our own code, not more.

## Leave the skill better
When a bug taught something the next person would want, add it to [debugging.md](references/debugging.md): what it looked like, what it
was, and the clue that gave it away, in two or three lines. Skip what only mattered once.
