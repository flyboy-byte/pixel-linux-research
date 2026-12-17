# Upstream

## Keeping up (2026-12-16)
`phone upstream` prints what changed since the last look: replies and state changes on the threads we watch, new threads about our
hardware, and new commits. `phone upstream all` lists everything. The list, with the reason for each thread, is
`scripts/upstream-watch.tsv`; add a line when we post somewhere.

- **Start of every session:** run it, and answer people before building anything.
- **Before building a feature:** search both repos and FlorencioJP's `omamobile-lynx-lab` branch for it. Reuse beats writing.
- **When a watched change merges:** move to upstream's version and delete ours. What we carry, and what replaces it:

| We carry | Goes away when |
|---|---|
| `scripts/on-phone/boot/omamobile-aoc*`, `omamobile-wifi*`, `omamobile-wlan-mac` | `omamobile-device-lynx` ships its own |
| `boot/omamobile-max77759.conf` | the 7a package loads `nvmem_max77759` |
| `boot/80-omamobile-bt-addr.rules` | omamobile#1079 |
| `boot/rfcomm.conf` | omamobile#833 |
| Kernel branch `test/lynx-next` | #251-#255, #202 and #181 land |
| Voice bar patch | upstream supports online dictation, or we drop it |

## Links

- https://github.com/derekross/omamobile
- https://github.com/derekross/linux-omamobile
- https://omamobile.org/devices/lynx/ (Device B)
- https://github.com/derekross/omamobile/issues/36 (Pixel 7a tracking issue)
- https://github.com/derekross/omamobile/blob/main/device/lynx/NOTES.md
- https://omamobile.org/devices/panther/ (Device A)
- https://omamobile.org/devices/cheetah/
- https://developers.google.com/android/images
- https://source.android.com/docs/setup/build/building-pixel-kernels
- https://docs.kernel.org/
- https://github.com/NationalSecurityAgency/ghidra

Verify links and pin revisions before work. Use upstream installation and build instructions for the exact device.
