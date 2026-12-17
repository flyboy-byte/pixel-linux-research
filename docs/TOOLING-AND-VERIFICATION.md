# Tools, packages and pre-install verification (Device B, Pixel 7a `lynx`)

Last updated 2026-12-15. Nothing here has been installed or run on the laptop except the read-only checks marked **done**.
Source: upstream `derekross/omamobile` at `b101b53` (2026-12-14) and its CONTRIBUTING, AGENTS, RELEASES, INSTALL docs.
Tags: DOCUMENTED (upstream says so), MEASURED (I ran it here), INFERRED, UNKNOWN.

## 1. Install on the laptop (Arch, x86_64, 12 cores, 14 GB RAM, 68 GB free on 2026-12-15)

Already present (MEASURED): `docker` 29.10 (running, user in the `docker` group), `android-tools` 37.0.1 (`adb`, `fastboot`,
`avbtool`, `mkbootimg`, `img2simg`, `simg2img`, `lpunpack`), `e2fsprogs` (`debugfs`), `zstd`, `lz4`, `cpio`, `openssl`, `gnupg`,
`python` 3.14, `unzip`, `binutils` (`readelf`), `dtc` (`fdtoverlay`), `git`, `github-cli` (logged in as `flyboy-byte`),
`base-devel`, `arch-install-scripts`, `libarchive` (`bsdtar`), `pacman` tools (`repo-add`), `rsync`, `jq`, `squashfs-tools`,
`ccache`, `clang`/`lld`/`llvm`, `imagemagick`, NetworkManager (`nmcli`), `curl`, `bc`, `flex`, `bison`.

**Missing, install these (needs sudo, one command):**

```sh
sudo pacman -S --needed qemu-user-static qemu-user-static-binfmt erofs-utils shellcheck
```

| Package | Why | Source |
| --- | --- | --- |
| `qemu-user-static`, `qemu-user-static-binfmt` | Lets Docker run the Arch Linux ARM (aarch64) containers that build packages and the root image. The dynamic `qemu-aarch64` already here is not what upstream's `tools/lib/alarm.sh` uses. No aarch64 handler is registered now (MEASURED: nothing aarch64 in `/proc/sys/fs/binfmt_misc`). | DOCUMENTED |
| `erofs-utils` | `fsck.erofs`, which the guided installer's preflight and firmware extraction need. Missing now (MEASURED). | DOCUMENTED |
| `shellcheck` | Optional. Upstream's CI parses scripts; a local linter catches mistakes before a PR. | INFERRED |

If `qemu-user-static-binfmt` conflicts with a package already installed, stop and tell me; do not force it. (UNKNOWN whether it will.)

**Fetched by upstream's own scripts, not by pacman** (all hash-pinned):
- `tools/fetch-toolchain`: pinned Android clang, `mkbootimg`, `mkdtboimg.py` (missing here, MEASURED), `avbtool.py` and AOSP's test key,
  into `~/.cache/omamobile/toolchain`, about 3.5 GB. DOCUMENTED.
- Docker images: `omamobile-build:24.04` (Ubuntu 24.04, from `docker/Dockerfile`) and an Arch Linux ARM base tarball. DOCUMENTED.
- `pip install --require-hashes -r tools/camera-requirements.txt`: only for camera extraction, later. Not needed for first install.

Disk (DOCUMENTED): about 35 GB for an install; the kernel repository is about 0.3 GB to clone. Our factory zip is 3.7 GB and its
unpacked copy another 3.9 GB. Keep the factory zip: it is the way back.

## 2. Where things live

- Clone upstream into `~/projects/phone/upstream/` (gitignored here), not into a new folder in `~/projects/`:
  `omamobile/` and `linux-omamobile/`, both as forks under `flyboy-byte`, with `origin` the fork and `upstream` the maintainer's.
- Point the kernel tools at it: `KERNEL_BASE=~/projects/phone/upstream/kernel` (DOCUMENTED default is `~/omamobile-kernel`).
  Overrides go in upstream's gitignored `omamobile.local.conf`.
- Raw evidence (capture, backups, `getvar all`) goes in this repo's `private/`. It holds serials and IMEIs. Never commit it.

## 3. What gets built for the 7a

Pin each revision in the experiment record before building. Upstream's kernel release `kernel-2026.11.24` predates the 7a's keys,
charger, torch and haptics (merged 2026-12-14); a 7a bench build should use the published `omamobile` branch tip (INFERRED from
commit dates; pgattic and FlorencioJP both report building from the tip).

| # | Artifact | Command (upstream names) | Output / check |
| --- | --- | --- | --- |
| 1 | Pinned toolchain | `tools/fetch-toolchain --verify` | every entry hash-matches |
| 2 | Kernel + modules | `DEVICE=lynx bin/omamobile kernel`, then `modules` | `kernel.release`, `gs201-lynx.dtb`, `Image` with arm64 magic, `modules-<release>.tar.zst` |
| 3 | Initramfs | `DEVICE=lynx bin/omamobile initramfs` | storage guard allowlist matches `UFS_RW` |
| 4 | Boot images | `DEVICE=lynx bin/omamobile images` | `boot`, `init_boot`, `vendor_boot`, `vendor_kernel_boot`, `dtbo` `.img`, each within its partition size |
| 5 | Local signing key | `tools/local-key-init lynx` | `keys/lynx/` (never commit) |
| 6 | Published packages | `tools/fetch-published out/lynx/published` | each signature checked against upstream's keyring |
| 7 | Device package | `tools/build-packages --local lynx --import out/lynx/published packages/omamobile-device-lynx` | `omamobile-device-lynx` signed with the local key; its own `test/all` passes |
| 8 | Root image | `KERNEL_OUT=... tools/build-rootfs --local lynx` | `out/lynx/omamobile-rootfs-*.img.zst`, a `.sha256`, a `MANIFEST` |

Open questions for step 8 (UNKNOWN until I read `build-rootfs --help` and the dry run): whether `linux-omamobile` must be a
tagged package (the packager refuses development builds) or the image can use the kernel tarball via `--allow-missing`; and
whether the 7a package ships boot files for `omamobile-boot-update` (`tools/stage-boot-files`; the lynx package does not
mention them, MEASURED by grep). Resolve with a dry run, not a guess.

The guided installer, `factory-index` and `phone-provision` have no 7a support: `lynx` is not named in them (MEASURED by grep).
The 7a uses the manual path: `tools/install-phone` in repository mode. Firmware comes from `tools/extract-vendor-firmware -d lynx`
(supported, DOCUMENTED) from our own factory zip.

## 4. Verification before the install

### Already done on Device B

| Check | Result | Tag |
| --- | --- | --- |
| Model and codename | `lynx`, Pixel 7a | MEASURED, `adb getprop` |
| Board id vs descriptor | `cdt_hwid 0x00030506 00010000` = descriptor `DTBO_BOARD_ID 0x30506`, `REV 0x10000` | MEASURED |
| SoC package mode | `pkg_mode 1`, matching the descriptor's IPOP `SOC_COMPATIBLE` | MEASURED |
| Partition sizes | `boot_b` 0x4000000, `init_boot_b` 0x800000 = descriptor `AVB_FOOTERS` | MEASURED, `fastboot getvar` |
| OEM unlock | `get_unlock_ability` 1; unlocked 2026-12-15 | MEASURED |
| Factory image | SHA-256 matched Google's; `flash-all.sh` exit 0, no errors. It wrote **slot A's** bootloader, radio and boot images only, plus the shared `super`, `userdata` and `metadata` | MEASURED |
| Stock chains `boot` and `init_boot` | `vbmeta` chain locations 2 and 4, as the 7 Pro | MEASURED, `avbtool info_image` |

### A finding to resolve before building images

Stock `CP3A.261005.002.A1` carries rollback index **1791158400** (security patch 2026-10-05) in `vbmeta`, `boot` and
`init_boot` (MEASURED). The 7a descriptor builds footers with **1783209600** (2026-07-05), the older `CP2A` value, on purpose:
"never above stock's". That is **lower** than this phone's stock, not higher.
- On the 7 Pro, upstream tested exactly this (CP2A footers on a phone with CP3A on slot A) and it booted: libavb treats an
  index below the stored one as an error that an unlocked boot may continue past (DOCUMENTED, `device/cheetah/NOTES.md`,
  2026-10-29). Whether the 7a's ABL behaves the same is UNKNOWN. Whether ABL stores indexes while unlocked is also UNKNOWN there.
- Do not raise the index in the descriptor on our own: a higher stored index locks older stock out of slot A. If the first boot
  falls back to slot A, that is data for a PR, not a reason to edit the number.

### On the laptop, no phone

1. `command -v` loop over every tool in section 1, including `fsck.erofs`, `mkdtboimg.py` (after fetch-toolchain), `qemu-aarch64-static`.
2. Docker works without sudo and runs aarch64: `docker run --rm --platform linux/arm64 alpine uname -m` prints `aarch64`
   (INFERRED to work once the binfmt package is installed).
3. `tools/fetch-toolchain --verify` passes.
4. Upstream's own gates pass on a clean clone before any change: `tools/pr-check origin/main`, `tests/all`, `tests/packages`
   (none needs a phone, DOCUMENTED). A failure here is an environment problem, not ours.
5. Kernel build produces `gs201-lynx.dtb`; `bin/omamobile images` output is byte-for-byte reproducible when built twice
   (DOCUMENTED as upstream's release check; a good sanity test for our setup).
6. `avbtool info_image` on our built `boot.img` and `init_boot.img`: chain and footer values match the descriptor; images fit
   their partitions; no vendor blobs under `git status`.
7. Root image: `sha256sum -c`, read the `MANIFEST`, no Google file in it.
8. `tools/install-phone --verify-only`, then `--dry-run`. It prints every `fastboot` command. Only `*_b` images, `userdata`,
   `--set-active=b`, reboot. Nothing else. Stop if anything else appears.

### Done on the phone, 2026-12-15 (MEASURED)

Android boots from slot A, so the way back works. Slot A is no longer marked unbootable. Both slots read `lynx-17.0-15902555`
(slot B before the flash, slot A after, while each ran). `--bootloader-slots-match lynx-17.0-15902555` is justified.
Still to do from the list below: step 4 (copy the factory zip) and steps 5 to 8.

### On the phone (needs Logan present)

1. Boot Android once, finish setup, turn USB debugging on. Confirms slot A (stock) is a working way back.
2. `fastboot getvar` for both slots after `current-slot` is `a`: `version-bootloader`, `slot-successful`, `slot-unbootable`,
   `slot-retry-count`. Expect slot A no longer unbootable after the factory flash (INFERRED).
3. **Bootloader match.** Slot B was measured at `lynx-17.0-15902555` before the flash (MEASURED, 2026-12-15). Slot A was then
   written with the same version (MEASURED, flash log: `bootloader_a`, pack `lynx-17.0-15902555`). Confirm by reading A while it runs. Then pass
   `--bootloader-slots-match lynx-17.0-15902555` to `install-phone`. The 7a has no `BOOTLOADER_SLOT_PROBE`; do not run the
   slot round trip ourselves, it is the maintainer's to enable.
4. Copy the factory zip somewhere safe. Needed for firmware extraction and as the restore path.
5. Know the way back: Volume Down + Power for fastboot; `fastboot --set-active=a`; never choose "Factory data reset" on the
   recovery screen (it wipes the Arch root); never relock the bootloader.
6. Installing erases `userdata`. The unlock already wiped the phone on 2026-12-15; check nothing new on it matters before installing.
7. After the first Linux boot, before any radio, PMIC, AoC or Trusty work: `tools/nv-backup -d lynx DIR`, then `--check`.
   A stock Android boot has already happened since the unlock, so the backup is of the post-boot state. Keep it in `private/`.
8. `tools/phone-smoke`, report kept (names no phone). First Linux evidence for the PR.

## 5. Approvals

Upstream requires the human's go before every reboot, flash, `push`, overlay boot or irreversible write, and announcements for
anything that changes the screen, haptics or torch. The install in section 4 (phone step 6) erases `userdata`, so it needs
Logan's go at that moment. No kernel commit gets a `Signed-off-by` from me.
