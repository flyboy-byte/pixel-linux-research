# FOSS track

Logan's direction (2026-12-16): get a feature working as is first, document what it leans on, then work towards a free version that can ship as its own PR.

Three stages for every feature: **1. works** on our phone by any safe means, **2. documented** including every non-free dependency, **3. packageable** as a PR with no vendor files in it.

| Feature | Stage | Leans on | Path to a PR | To verify |
|---|---|---|---|---|
| USB fix | 3, PR linux-omamobile#429 | Nothing shipped. Five tuning numbers read from Google's device tree, in GPL kernel code | Already is one. Later: read such values per board from the DT instead of a new compatible, if maintainers prefer | Maintainer's view |
| Haptics | 2 | **Proprietary Cirrus firmware** copied from Logan's own factory image (`private/`, never committed) | a) an extract-from-your-own-factory-zip step, no blobs in the repo. b) better: a plain buzz from the chip's ROM, which needs driver work: today's driver does not probe without its firmware files | Whether ROM-only playback works on the CS40L26; whether any of it is in linux-firmware |
| Fastboot reboot | 1 pending flash | Nothing non-free expected, device tree only | PR after the phone test | The phone test |
| Display + GPU | 1 pending flash | Mali CSF firmware blob | Someone else's PR (#202); we contribute the test | That firmware's source and redistribution terms |
| Bluetooth | 2 | Controller firmware from the device | Config change is free (RFCOMM, already proposed upstream in #833 / #1424) | Which firmware files it loads and their terms |
| Mic key + Voxtype dictation | 1 | Voxtype and the voice bar are open source. **Groq is a paid-or-free-tier cloud service**; Logan chose cloud-only (local models removed 2026-12-16) | Groq, no local model | None for now |
| Sound card, phone mic first | 0, asked FlorencioJP on omamobile#36 | AoC firmware blob. Speakers also need Cirrus protection firmware and this phone's own calibration; a mic-only version should not | Driver and DT work is free; firmware by extraction | All of it |

Rules: no vendor files in any commit or PR. Say in each PR what non-free pieces it needs at runtime. Keep "it works for me" and "it can ship" as separate claims.
