# Wi-Fi and memory safety on the 7a

Status: step 1 (the pool) runs on the phone; step 2 (hardware confinement) is not built (2026-12-23).

## The problem
The Wi-Fi chip (WCN6855) runs closed firmware and reads and writes RAM by itself (DMA). On our kernel nothing stops it from reaching all of RAM.

## What is known
| Claim | Evidence |
|---|---|
| The bus has two hardware guards, SysMMU and S2MPU, but Wi-Fi and storage (UFS) arrive on the same ID (VID 0), so neither can tell them apart | DOCUMENTED on the 7 Pro: omamobile `device/cheetah/WIFI-BATTERY-PLAN.md` 9.20. INFERRED for the 7a (same chip) |
| Allowing only a Wi-Fi window there starved storage and froze the phone | DOCUMENTED, same place, test F3 |
| The 7 Pro ships with a restricted pool only. It catches driver bugs and stray pointers, not hostile firmware | DOCUMENTED, 9.21 |
| The maintainer wants a pool on the 7a and asked whether ath11k runs from one | DOCUMENTED, review on linux-omamobile#255 |
| Two blockers: `memory-region` on `wifi@0,0` switches ath11k to fixed firmware memory, and MHI needs 512 KiB in one piece while a pool gives 256 KiB | DOCUMENTED, and read in our tree: `ath11k/pci.c:980`, `ath11k/mhi.c:382`, `swiotlb.h:25` |

## Step 1: the pool (WORKS 2026-12-16 as set `6-pool4m`: 64 MiB pool, 4 MiB per allocation; `5-wifi-pool` with 512 KiB failed at the link descriptors; results in `docs/STATUS.md`)
- The pool is referenced from `&pcie_1` (the maintainer's suggestion), so ath11k doesn't see it.
- `IO_TLB_SEGSIZE` 128 -> 256 gives 512 KiB per allocation. Lowering MHI's `seg_len` alone is not enough: the first-stage loader
  (`mhi_alloc_bhi_buffer()`) is one buffer of `sbl_size`, also 512 KiB.
- The swiotlb change touches every device, so upstream may prefer another form: a per-pool limit, or a separate coherent pool for MHI.
- Unknown until run: other large ath11k buffers, and whether 40 MiB is enough under load.

## Step 2: real confinement (PROPOSED by Claude, not built)
Make the SysMMU a normal Linux IOMMU with **storage and Wi-Fi in one group**. Linux then maps each buffer only while it is in use, so the
chip could reach Wi-Fi buffers and storage buffers in flight, and nothing else. Scattered pages look contiguous to the chip, which also removes the 512 KiB problem.
- Upstream's listed options after finding VID 0 don't include this one, so ask before building.
- Starting points: Derek Ross's `pcie-gs201-sysmmu.c` (registers, table format) and the 2022 sysmmu-v8 RFC for GS101 (https://lwn.net/Articles/882029/).
- Risk: every storage access goes through it. A mistake freezes the phone or feeds wrong data into a disk write. Needs its own staged plan.
- Cost: map and unmap work on each storage request. Not measured.
