# Pixel Linux Research

Independent research supporting [Omamobile](https://github.com/derekross/omamobile), not a new distribution. Initial target: two Google Pixel 7 devices (`panther`, Tensor G2/gs201): Device A is the maintainer's old phone with OEM unlocking grayed out; Device B is an incoming second phone intended as the Omamobile bench. Its bootloader eligibility is unverified. Pixel 7 Pro (`cheetah`) is the reference platform, not a drop-in equivalent.

## Objective

Use AI-assisted, evidence-driven interoperability research to close hardware support gaps and contribute narrowly scoped, reproducible changes upstream. Reuse Omamobile's build, packaging, remote testing and contribution infrastructure before adding anything here.

Start with [the upstream agent instructions](https://github.com/derekross/omamobile/blob/main/AGENTS.md), then read AGENTS.md, docs/UPSTREAM.md, docs/STATUS.md and docs/WORKFLOW.md in this repository. No phone has been tested and no driver has been implemented here.

## Repository contents

- AGENTS.md: operating contract for coding agents.
- [docs/DEVICES-AND-UNLOCK.md](docs/DEVICES-AND-UNLOCK.md): two-device roles and OEM unlocking eligibility investigation.
- docs/UPSTREAM.md: authoritative references and source setup.
- docs/STATUS.md: provisional hardware baseline and candidate work.
- docs/WORKFLOW.md: experiment and contribution procedure.
- scripts/collect-baseline.sh: local, read-only Linux diagnostic collection.
- experiments/TEMPLATE.md: reproducible experiment record.
- patches/: reviewed candidate patches only, if needed outside upstream forks.

## First milestone

Investigate Device A's OEM unlock eligibility independently. Receive Device B, confirm ownership and bootloader unlock eligibility; verify exact codename and upstream install/recovery instructions. Record a stock Android reference and a known-good Omamobile baseline. Select one upstream issue that has not already been solved. Do not start with a new distro, a custom agent framework or a new driver without comparing existing work.

## Licensing

No third-party code or proprietary firmware is bundled. Original documentation and scripts can be licensed once the maintainer selects a license; contributed upstream patches must follow the target project's licensing and contribution rules. Do not redistribute vendor binaries or private logs.
