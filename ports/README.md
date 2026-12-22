# Mobile Linux port studies

Use one profile for each board variant and experiment. A profile defines
what the experiment needs. A report records what a particular set of
inputs provided. A hardware result belongs in a dated experiment log.

## Pick the smallest useful run

| Time available | Work to do | What you get |
|---|---|---|
| A few minutes | Run `scripts/phone port list` and `scripts/phone port catalog "$OMA" --soc sdm845` | Existing profiles and nearby Omamobile descriptors. A descriptor alone says nothing about working hardware. |
| One focused session | Study one model and resolve its first gap | A saved report, a narrow change to test and a before/after comparison |
| Maintaining a shared change | Replay all five profiles | A comparison across Tensor G2, SDM845 and SM8850, with two SDM845 controls |

All commands run on the host. Only use reviewed public sources. Building
Kconfig executes the selected kernel's build scripts. These commands do
not use adb, fastboot, SSH, a network lookup or a stock image. Source
checkout is separate. The existing bench commands outside `phone port`
can access hardware.

## Reproduce the five studies

Use Linux with Bash, Python 3.9+, Git, a C toolchain with cpp, make, flex,
bison, m4 and device-tree-compiler (dtc, fdtget, fdtoverlay). Run from
the research repository root. Use fresh checkouts outside this repository.
The full checkouts can be large. Fetch only the relevant tree for a single
study. If a server declines a shallow fetch by SHA, fetch the containing
branch and check out the identical commit.

```sh
mkdir -p private upstream
checkout_pin() {
    git init -q "$1" &&
    git -C "$1" fetch --depth=1 "$2" "$3" &&
    git -C "$1" checkout --detach FETCH_HEAD
}
checkout_pin upstream/oma https://github.com/flyboy-byte/omamobile.git d635d8223d54fc0858274b2fc4bb7f81c0d02b73
checkout_pin upstream/pixel https://github.com/flyboy-byte/linux-omamobile.git ec98bdbef9ba39686b8fdf6748914d31b2089178
checkout_pin upstream/qcom https://github.com/Xlie-Electronic-Customs/linux.git 3502af364a419e9a529d1828f4fce54741fe805a
scripts/port-replay upstream/oma upstream/pixel upstream/qcom private/run-01
```

Use a fresh output directory per run. The replay compiles four plain
board trees, calls the dedicated CPH2749 overlay builder, runs Kconfig with
Linux dummy tools and saves seven JSON reports. The two extra reports
hold the SDM845 results before adding the USB fragment. The compiler
warnings from the source trees remain visible. No kernel Image is built.

## What the host tests found on 2026-12-21

| Profile | Shared result | Keep board-specific |
|---|---|---|
| lynx and cheetah | GS201 USB PHY, DWC3 and UFS have source matches and the requested built-ins | Touch and panel checks differ. These plain trees exclude local overlays and the running Pixel kernel changes. |
| enchilada and fajita | With the shared config QUSB2 resolves to m. The single option in [the fragment](fragments/sdm845-usb.config) gives y on both studies. | The OnePlus 6 matches panel-samsung-sofef00.c and the 6T matches panel-samsung-s6e3fc2x01.c. Verify supply and reset wiring separately. |
| infiniti | The CPH2749 probe resolves both PHYs built in. UFS and remoteproc remain disabled. | The global overlay, project 24863, AA601, ABL behavior and unresolved modem match are specific to this investigation. |

The SDM845 test asks for USB before modules can be loaded. A system that
loads the PHY from an initramfs may legitimately use m. This finding
does not establish a bug in either shipping phone. Two controllers share
compatible strings on each SDM845 board. The profile selects usb_1 and
its PHY by DT label so the wrong controller cannot satisfy the check.

## Check one change

```sh
mkdir -p private
base=upstream/oma/kernel/configs/omamobile.config
scripts/port-config upstream/qcom private/base "$base"
scripts/port-config upstream/qcom private/trial "$base" ports/fragments/sdm845-usb.config
scripts/phone port study ports/enchilada.json upstream/qcom --config private/base/.config --save private/before.json
scripts/phone port study ports/enchilada.json upstream/qcom --config private/trial/.config --save private/after.json --strict
scripts/phone port compare private/before.json private/after.json
```

Expect only the config hash to change among recorded inputs and the
usb-phy check to go from gap to consistent. Compare reports across models
by stable check ID too. An added or removed check means different coverage.
The comparison prints changed firmware names and check evidence. It does
not compare every DT property. Use `--sibling other.dtb` with study for
a compatible-set and effective-status diff in the report.

## Add a device

Find an exact board DTS or compile a public reference DTB using the
board's own tooling. Use the native kernel checkout you want to evaluate.
Start with [the screening card](../skills/mobile-linux/references/port-screening.md)
to record the actual SKU, recovery unknowns and nearest reference. Example
with variables set to your kernel and compiled public DTB:

```sh
mkdir -p private
scripts/phone port new candidate "$KERNEL" "$DTB" --variant "retail model and region" \
  --soc sm8850 --reference "$SOURCE_URL" > private/candidate.json
scripts/phone port study private/candidate.json "$KERNEL" --dtb "$DTB" --save private/candidate-study.json
```

The draft takes the ordered root compatible list and clean Git revision,
then seeds inspect-only checks for common peripherals and firmware nodes.
Other buses and unusual node names need manual review. If nothing matches,
add your first check manually. Before committing a profile, replace the
placeholder identity and follow-up, verify the regional ID independently
and review the checks against source. Use a trusted URL without credentials.
For plain DTS files, add a dts path relative to arch/arm64/boot/dts.
Composite DTBs require a separate builder and explicit --dtb. A supplied
DTB or config is hashed but its provenance cannot be proven from that hash.
A matching root alone cannot distinguish all regional SKUs.

A check has a unique id, compatible, expect (enabled, disabled or inspect),
optional label from a DT compiled with -@, and optional config object mapping
CONFIG symbols to y, m or n. Use labels when there are duplicate instances.
An enabled check without a label accepts any enabled match and flags
ambiguity for review. Disabled requires every selected instance disabled.
Missing nodes are gaps even for disabled checks. Missing config symbols
are unknown, including when the requested value is n.

Consistent means the selected source and requested state agree. Review
means a fallback, unresolved driver, ambiguous match, missing config or
inventory-only item needs interpretation. A gap contradicts a requirement.
Strict mode exits 2 for gaps, unknown required config or an entirely
inventory-only profile. Fallback matches can still require human review
after exit 0. Driver matching scans literal C entries and can miss macros
or include comments. Firmware names omit defaults constructed in code.
No result authorizes a phone operation or implies safe power management.

Use `python3 -m unittest discover -s tests -v` for small synthetic tests.
Keep local reports under private/ and publish only reviewed conclusions.
