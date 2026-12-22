# Pixel Linux Research

Independent research supporting [Omamobile](https://github.com/derekross/omamobile), not a new distribution. Two phones, both Tensor G2/gs201: Device A is the maintainer's old Pixel 7 (`panther`) with OEM unlocking grayed out; Device B is a Pixel 7a (`lynx`), received 2026-12-14, intended as the Omamobile bench. Its OEM unlocking toggle is available; the bootloader has not been unlocked or queried. Pixel 7 Pro (`cheetah`) is upstream's reference platform, not a drop-in equivalent for either.

## Objective

Use AI-assisted, evidence-driven interoperability research to close hardware support gaps and contribute narrowly scoped, reproducible changes upstream. Reuse Omamobile's build, packaging, remote testing and contribution infrastructure before adding anything here.

Start with [the upstream agent instructions](https://github.com/derekross/omamobile/blob/main/AGENTS.md), then read AGENTS.md, docs/UPSTREAM.md, docs/STATUS.md and docs/WORKFLOW.md in this repository. One phone has been tested: a Pixel 7a runs Omamobile, with the results in docs/STATUS.md. Code changes go upstream, not here.

## Research beyond the Pixel bench

[Offline screening](skills/mobile-linux/references/port-screening.md) starts
without a handset. [OnePlus 15 CPH2749](docs/ports/infiniti.md) is a source
study and host build, separate from both Pixel devices. The board audit
compares public device trees against a specified kernel.

## Repository contents

- AGENTS.md: operating contract for coding agents.
- [docs/DEVICES-AND-UNLOCK.md](docs/DEVICES-AND-UNLOCK.md): two-device roles and OEM unlocking eligibility investigation.
- docs/UPSTREAM.md: authoritative references and source setup.
- [docs/GOALS.md](docs/GOALS.md): what this is for and the milestones.
- [docs/STATUS.md](docs/STATUS.md): current state, next steps and what was sent upstream.
- [docs/LESSONS.md](docs/LESSONS.md): reusable lessons from real runs, the raw material for the skill.
- docs/WORKFLOW.md: experiment and contribution procedure.
- [docs/CONTRIBUTIONS.md](docs/CONTRIBUTIONS.md): Device B's state, who owns what upstream, and the contribution path.
- [docs/TOOLING-AND-VERIFICATION.md](docs/TOOLING-AND-VERIFICATION.md): tools to install, what gets built, and the checks before installing.
- scripts/collect-baseline.sh: local, read-only Linux diagnostic collection.
- experiments/TEMPLATE.md: reproducible experiment record.
- patches/: reviewed candidate patches only, if needed outside upstream forks.

## First milestone

Investigate Device A's OEM unlock eligibility independently. Confirm Device B ownership and bootloader unlock eligibility; verify exact codename and upstream install/recovery instructions. Record a stock Android reference and a known-good Omamobile baseline. Select one upstream issue that has not already been solved. Do not start with a new distro, a custom agent framework or a new driver without comparing existing work.

## Licensing

No third-party code or proprietary firmware is bundled. Original documentation and scripts can be licensed once the maintainer selects a license; contributed upstream patches must follow the target project's licensing and contribution rules. Do not redistribute vendor binaries or private logs.
