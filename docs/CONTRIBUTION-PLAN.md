# Contribution plan: Pixel 7a (Device B) to Omamobile

Last updated 2026-12-15. Scope only; nothing here has been run on the 7a except step 0. Evidence tags: DOCUMENTED (upstream
file or issue), REPORTED (a contributor's claim), INFERRED (mine), UNKNOWN.

## Where Device B is

- Unlocked 2026-12-15 (`get_unlock_ability` 1, then `flashing unlock`). Google's factory image `CP3A.261005.002.A1`
  (SHA-256 matched Google's) flashed with `flash-all.sh` after `--set-active=a`; exit 0, no errors. Slot A only (flash log); slot B keeps its earlier boot images and bootloader.
- Not yet read back: both slots' state and bootloader versions, and whether Android finished its first boot.
- Newer than every documented 7a install (those were `CP2A.260705.006` / `lynx-17.0-15199429`, or Android 15 / `lynx-15.2`).
  This phone is a new data point, not a known-good one.

## Who owns what on the 7a (DOCUMENTED, issue #36 and PR lists, 2026-12-14)

| Area | Owner | Do not duplicate |
| --- | --- | --- |
| Keys, charger, fuel gauge, torch, haptics, sleep | pgattic | kernel #404-#407 merged; #1364-#1366, #1380, #1431 |
| S2MPG13, GNSS, Goodix, cameras, audio, modem tests | FlorencioJP | kernel #413-#415 merged; #1437, #1438 |
| Display, GPU | cx3301J | kernel #181, #202 (changes requested) |
| Wi-Fi | latentoperator | kernel #251-#255, blocked on DMA confinement |

The maintainer set the review order on 2026-12-14. Piling parallel PRs onto these areas costs reviewers time.

## Where a third 7a helps (no code needed first)

1. **Independent install and `tools/phone-smoke` report on a clean unit**, on the newest stock build. Post it on #36.
   Every other report comes from one of three units already.
2. **Check devinfo layout and boot-success on this bootloader.** The 7a package accepts devinfo 3.15 (and 3.11 only as a
   build option). Upstream saw 3.19 on a newer Pixel 7 Pro bootloader (#804). UNKNOWN for `lynx-17.0-15902555`. Read-only.
3. **Bluetooth pairing and A2DP.** DEVICES marks pairing untested on the 7a.
4. **Power baseline row** for the 7a (recipe in #867, table `docs/POWER-BASELINES.md`). pgattic asked for a sleep run with
   the panel driver from kernel #181/#202, so wait until that is mergeable.
5. **NFC and sensors**: no owner found. Stock facts first (`bin/omamobile capture`), then a plan file, then a patch.

Avoid: Wi-Fi without a restricted DMA pool, anything touching the modem, PMIC or Trusty without a checked `nv-backup`.

## Steps

0. Done: unlock and factory flash.
1. Boot Android once, set up, turn USB debugging on. Read both slots with `fastboot getvar`. Record in `STATUS.md`.
2. Read-only stock capture (`bin/omamobile capture lynx-stock`), kept in `private/`. It holds identifiers.
3. Build setup on this laptop (full list and checks: [TOOLING-AND-VERIFICATION.md](TOOLING-AND-VERIFICATION.md)). `docker` and `avbtool` are present; `qemu-aarch64-static` and its binfmt are **missing**
   (x86_64, 12 cores, 14 GB RAM, 68 GB free). Needed to build a root image. Packages that take hours under qemu (Mesa,
   Hyprland, libcamera) come from `tools/fetch-published`, so only the 7a device package builds locally.
4. Fork `derekross/omamobile` and `derekross/linux-omamobile` as `flyboy-byte`. Clone into `upstream/` here (gitignored).
   Pin the revision in the experiment record.
5. `tools/install-phone --dry-run` for lynx, with `--bootloader-slots-match` only after both slots are measured. This
   erases `userdata` and writes slot B: needs Logan's go at that moment. Then `tools/nv-backup`, `phone-provision`, `phone-smoke`.
6. Post the smoke report and the build and bootloader facts on #36. First PR: docs only (a `device/lynx/NOTES.md` entry and
   the DEVICES row), through `tools/pr-check origin/main` and `tests/all`.
7. Pick one gap from the table above, one subsystem per branch, offline first, a gated runbook, then ask before each boot.

## Rules that bind our AI-assisted loop (DOCUMENTED, upstream AGENTS.md and CONTRIBUTING)

- Ask the human before every reboot, flash, `push` or irreversible write. Announce screen, haptic and torch effects.
- Only slot B and `userdata` are written. Never `vbmeta`, `devinfo`, `persist`, `efs*`, `modem*` or an unsuffixed flash.
- Kernel commits need Logan's own `Signed-off-by`. The AI never adds one; credit it with `Assisted-by:`. Other repo commits
  may carry `Co-Authored-By:`.
- No identifiers, vendor blobs or raw logs in commits. Use placeholders. Say exactly what ran and what did not.
- Do not name or compare other mobile Linux projects in public copy.

## Open decisions for Logan

- Whether to offer upstream an attended run of the other-slot bootloader read (`BOOTLOADER_SLOT_PROBE`). The maintainer
  alone enables it, after an attended run is in the notes. Not started.
- Whether Logan wants to be the named human who signs off kernel commits (DCO). Required before any kernel PR.
