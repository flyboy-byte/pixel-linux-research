# Next build: what goes into the next kernel and boot images

Status 2026-12-16 (night): item 1 is **built** as set `6-pool4m` (kernel `g8e30c79116fb`, branch `test/lynx-next` in `upstream/kernel-tonight/linux`, one commit on top of `5-wifi-pool`: `IO_TLB_SEGSIZE` 2048, lynx pool 64 MiB). Not flashed yet. Items 2-4 are not built. Logan first said not to build, then "start building the next kernel update".
Today's sets are in `upstream/work/tonight/` (`0-undo` to `5-wifi-pool`). For daily use the phone should run `4-wifi` (Wi-Fi, mic, graphics; the only difference from `3-mic` is the Wi-Fi device tree).
One build, flashed once, is the aim, so add items here instead of building one at a time. Each item says what proves it.

| # | Item | Why (evidence) | Change | Proof it worked |
|---|---|---|---|---|
| 1 | **Wi-Fi from the restricted DMA pool** | `5-wifi-pool` booted: the pool was created, PCI and ath11k took it, MHI powered on and the firmware reported its version. Then `failed to setup link desc: -12`, `failed to init DP: -12`, firmware crash (RDDM). In `ath11k/dp.c` the link descriptor banks are `dma_alloc_coherent` chunks up to `DP_LINK_DESC_ALLOC_SIZE_THRESH` (2 MiB) and `IO_TLB_SEGSIZE` 256 allows only 512 KiB per allocation | `IO_TLB_SEGSIZE` 2048 (4 MiB) and a 64 MiB pool referenced from `&pcie_1`. Check the slab bookkeeping's memory cost first, and that other restricted pools are not affected | `phone wifi on` lists networks, joins one, and the same speed test as `4-wifi` (26 Mbit/s down, 6 up at -76 dBm) gives the same result |
| 2 | **Boot logo** | Plymouth is installed (omarchy theme) but runs in text mode: lynx's `VENDOR_CMDLINE` has no `splash`. Plymouth starts 3.0 s after kernel start and quits at 4.2 s; Hyprland starts at 8.9 s and the shell is up at about 12 s, so about 8 s show nothing. simpledrm is up from 2.2 s | `splash quiet` in `VENDOR_CMDLINE` (`device/lynx/device.conf`; akita's has `splash plymouth.graphical`), and keep Plymouth up until the shell has drawn (`plymouth quit --retain-splash`; akita's notes ask whether lynx needs a retain-splash drop-in). Own theme later | A logo from the first frame after the kernel starts until the home screen, no text, no black gap. Untested: how the simpledrm to real-driver handover at about 4 s looks |
| 3 | **120 Hz** | `gs-decon: 120 Hz needs the mif clock, gs_dsim_cmd.allow_tx and the panel`; the phone runs 60 Hz | Not yet looked at: what the mif clock and `allow_tx` need | `hyprctl monitors` shows 120 Hz and it stays stable |
| 4 | **Two boot complaints** | dmesg on `2-graphics`: `cma: Failed to reserve 384 MiB`, and `panthor: _opp_set_regulators: no regulator (mali) found`. Neither stopped anything | Find out if either costs speed or battery; fix only if so | The messages gone, or a note saying why they are harmless |

## Parked
- **USB-C Ethernet** (a USB host port): `upstream/work/parked/`, "save it for later" (Logan).

## Not builds (kept here so they are not lost)
- The microphone is muffled (4-7 % of the energy above 500 Hz). Check the mixer's mic controls and the other microphones first; this may need no new image.
- The fastboot fix and the haptics ROM driver are for pull requests; Logan signs the commits.
