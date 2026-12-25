# Pixel Linux Research

Running [Omamobile](https://github.com/omamobile/omamobile) (mobile Linux) on a Pixel 7a, and sending what we fix upstream.

**[Where it stands](docs/STATUS.md)**: three tracks, with what's done, the state upstream, our contribution and the goal.

| Track | |
|---|---|
| [Hardware](docs/HARDWARE.md) | Wi-Fi, USB, modem, sound |
| [Everyday use](docs/EVERYDAY.md) | Settings, controls, the desktop |
| [Android apps](docs/ANDROID-APPS.md) | Android apps in ordinary windows, without Waydroid |

## Use this for your own phone
- **[The mobile Linux skill](skills/mobile-linux/SKILL.md)**: how the parts of a phone fit together, where bugs hide, and how to get a fix merged. Written for AI agents, readable by people.
- **[Screen a phone before you buy it](skills/mobile-linux/references/port-screening.md)**, offline, from public device trees: `scripts/phone port list`, then [ports/](ports/README.md). Worked examples: OnePlus 6 and 6T, [OnePlus 15](docs/ports/infiniti.md).

Screening says what a port would need. It doesn't prove that a phone works or is safe to flash.

Working on it: [AGENTS.md](AGENTS.md). Older plans and test logs: [docs/archive/](docs/archive/README.md).
