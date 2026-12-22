# Screening a phone for native Linux

Start with the user's intended feature. A lab terminal needs reliable boot,
power and access. A daily phone additionally needs suspend, charging safety,
audio routing, calls, emergency behavior and carrier compatibility. Report
each independently. Never infer telephony from a modem boot or IP session.

## Evidence card for each SKU

Copy the table into docs/ports/<codename>.md. Give each claim a source
revision or dated experiment and an observation that could disprove it.
Use DOCUMENTED, REPORTED, INFERRED, UNKNOWN or MEASURED. Prefix measurements
with HOST or DEVICE. Leave a failed test in the record.

| Decision | Collect offline | Stop or redirect when |
|---|---|---|
| Exact board | Retail model, region, project ID, SoC revision, compatible list, panel variants | Codename covers several boards. Split the profiles before picking an overlay. |
| Kernel path | Search current upstream issues and tree, vendor GPL releases, downstream patches, native board DTS, firmware paths | Android support alone gives reference material. With only an SoC DTS, budget for board work. With neither, classify as SoC research. |
| Boot contract | Image headers, compression, DTB selection, memory carveouts, A/B vs single slot, rollback constraints | No proven handoff. Build offline artifacts only. Never copy a sibling's loader addresses. |
| Recovery and consent | OEM unlock eligibility for this SKU, current signed stock recovery, independent way back, owner decisions | Unknown or negative blocks hardware work only. Do not infer permission from possession. |
| First observable result | USB controller, role, PHY, clocks, regulators, interrupt controller, console and host evidence | No observable channel. Prioritize diagnostics over graphics. |
| Persistence | UFS or eMMC map, all LUNs, slot state storage, protected partitions, userdata ownership and restore rehearsal | Any unknown keeps all writes disabled. Slots are not a backup. |
| Subsystems | Match driver and configuration, firmware provenance, required services, negative control, power limits | A source match alone cannot demonstrate functionality. |

Prioritize an already supported exact board, then a close board with native
drivers and a documented boot route, then a common SoC with different board
peripherals. Keep recovery and consent as independent hard gates. A high
feature count cannot offset a missing recovery path. A single-slot design
can still qualify for a proven nonpersistent route.

## Repeatable host comparison

Use [the executable workflow](../../../ports/README.md) first. Run
`scripts/phone port list`, then catalog descriptors for the SoC. Reuse a
pinned profile or create one with `port new`. Review every generated check.
Compare the same profile before and after changing a single config fragment.
Keep firmware names and DTB hashes in private reports. Record the expected
change and whether other checks regressed. A profile flagging a requirement
does not prove the production kernel fails. Check its actual initramfs and
resolved config first.

The lower-level command below is useful for exploratory inventory.

Build the target and closest sibling from pinned public sources, one regional
overlay at a time. Never feed a private live tree to a public report. From
the research checkout with Python 3, dtc and fdtget installed:

```sh
python3 scripts/port-audit.py "$KERNEL" "$TARGET_DTB" --compare "$SIBLING_DTB" > /tmp/port-local.json
python3 -m unittest discover -s tests -p 'test_port_audit.py'
```

Keep the report private until reviewed. It includes DT paths and firmware
names. The script reads status through ancestors and scans C sources in
drivers and sound for literal .compatible entries. First and fallback name
positions in the DT list. Unresolved includes macro-generated tables,
non-OF buses and nodes requiring no driver. Comments can give false positives.
Check the actual match table, Makefile, Kconfig dependencies and final
.config. Review disabled parents even when the child says okay. The sibling
diff compares sets including disabled nodes and reports status differences
only for identical paths and ordered compatibles. It cannot compare wiring,
power sequences, memory layout or firmware ABI. Inspect those manually.

For a RAM probe start with UFS and remote processors disabled. Validate
that generic installers refuse the device. Resolve Kconfig, cross-build,
inspect initramfs contents, validate DT schemas and review the bootloader
contract separately. A configuration test does not compile the drivers.

## Reuse only what survives a second board

Share the audit, offline tests, source pinning and evidence format. Share
a SoC config fragment only after two final configs and their device trees
show the same dependencies. Keep regional overlays, load addresses, GPIOs,
power sequencing, slot management and firmware mappings local to the board.
Before promoting any generic helper, include a negative fixture from a
different family and demonstrate no change to the working Pixel path.
Send hardware claims upstream only with the exact tested revision and a
sanitized, reproducible experiment.
