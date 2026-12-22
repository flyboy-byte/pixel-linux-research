# Pixel Linux Research

This repository pairs an existing Pixel 7a bench with a repeatable way to
assess new phones for [Omamobile](https://github.com/omamobile/omamobile).
The offline workflow reads public device trees, finds candidate drivers,
checks the resolved kernel configuration and compares results across boards
or revisions. The bench scripts stay separate.

## Start without a phone

```sh
scripts/phone port list
scripts/phone port catalog /path/to/omamobile --soc sdm845
```

[Run the studies or add a phone](ports/README.md) ·
[Screen a candidate before buying](skills/mobile-linux/references/port-screening.md) ·
[OnePlus 15 regional and firmware research](docs/ports/infiniti.md)

The OnePlus 6 and 6T provide a worked example. Both need the same USB PHY
option built in for our proposed early USB test. The panel drivers differ.
The workflow reproduces that distinction before either phone is connected.

## Physical bench

The Pixel 7a (`lynx`) runs Omamobile. See [bench status](docs/STATUS.md)
for dated results. The Pixel 7 (`panther`) remains the stock reference.
The other profiles are host studies only. None of the port commands grants
permission to access a device or proves a phone is ready for installation.

Review [AGENTS.md](AGENTS.md) and [the workflow](docs/WORKFLOW.md) before
changing the bench. Reusable research tools live here. Send tested device
and driver changes to the relevant upstream repositories.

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
