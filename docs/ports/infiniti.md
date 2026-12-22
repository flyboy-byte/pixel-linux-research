# OnePlus 15 North America, CPH2749

2026-12-21. Offline candidate. No device access or erase authorized.
No physical tests. Neither Pixel bench is a proxy for this board.
[Omamobile probe and runbook](https://github.com/flyboy-byte/omamobile/tree/d635d8223d54fc0858274b2fc4bb7f81c0d02b73/device/infiniti)
on [branch infiniti-cph2749](https://github.com/flyboy-byte/omamobile/tree/infiniti-cph2749).
The useful next investment is verifying kernel and boot handoff, before a
root filesystem, installer or any firmware deployment.

## Source map

- [Omamobile fork base](https://github.com/flyboy-byte/omamobile/tree/f4d7e3c2c99da70cd96ea378f788aadceb64f390)
  and [upstream snapshot](https://github.com/omamobile/omamobile/tree/7d1802f061d35e2364d757dc352b462aff6fb8a7).
  Neither device directory lists infiniti. Pixel 7a illustrates the daily
  workflow. OnePlus 13 dodge documents an ABL failure mode and separate
  chainloader. Neither establishes the OnePlus 15 boot contract.
- [Android board](https://github.com/LineageOS/android_device_oneplus_infiniti/tree/17e40e7373fa3fff2525d4ea874c7ca941396ed4)
  BoardConfig.mk accepts OP60FFL1 and OP611FL1. properties/24863/build.NA.prop
  names CPH2749. The eUICC overlay checks ro.boot.prjname. Match the actual
  project and display against stock before any device test.
- [Android common](https://github.com/LineageOS/android_device_oneplus_sm8850-common/tree/8df7efa2b3fd88460f5ce79bd41231c6b0b14ac1)
  common.mk and BoardConfigCommon.mk document Virtual A/B, header v4 for
  boot and init_boot, separate DTBO and board name canoe. Build sizes in
  MiB are boot 96, init_boot 8, vendor_boot 96, dtbo 24, recovery 100.
  These are build constraints. Actual LUNs, product response, slot state,
  unlock eligibility, firmware parity and recovery on this unit are UNKNOWN.
  [Virtual A/B design](https://source.android.com/docs/core/ota/virtual_ab)
  uses snapshots for dynamic partitions. Stock and Linux cannot each count
  on a separate userdata. Preserving boot_a does not preserve user files.
- [Native Linux candidate](https://github.com/Xlie-Electronic-Customs/linux/tree/3502af364a419e9a529d1828f4fce54741fe805a)
  has arch/arm64/boot/dts/qcom/kaanapali.dtsi, kaanapali-oneplus-infiniti-common.dts,
  global and China overlays. The Makefile lists both overlays in one target.
  The global plugin uses 24863 and AA601, China uses 24831 and AD296.
  Do not assume the combined target chooses at runtime. The common DTS
  already names AA601. Verify ID on the plugin before merging.
- [Vendor kernel](https://github.com/OnePlusOSS/android_kernel_oneplus_sm8850/tree/oneplus/sm8850_b_16.0.0_oneplus_15)
  and [modules and board sources](https://github.com/OnePlusOSS/android_kernel_modules_and_devicetree_oneplus_sm8850/tree/oneplus/sm8850_b_16.0.0_oneplus_15)
  are comparison leads. Pin the exact matching release before relying on
  any value. Android configuration does not establish native Linux support.

## Host results and what would change the assessment

HOST MEASURED. On the probe checkout run tests/infiniti-probe and the
configuration command in BRINGUP-M1.md. Then from the research checkout
use the same pinned kernel source as KERNEL and a fresh private directory
as OUT. These commands do not need a phone.

```sh
cpp -nostdinc -I "$KERNEL/scripts/dtc/include-prefixes" -undef -D__DTS__ \
  -x assembler-with-cpp "$KERNEL/arch/arm64/boot/dts/qcom/kaanapali-mtp.dts" |
  dtc -@ -I dts -O dtb -o "$OUT/mtp.dtb"
python3 scripts/port-audit.py "$KERNEL" "$HOME/infiniti-config/infiniti-m1.dtb" \
  --compare "$OUT/mtp.dtb" > "$OUT/audit.json"
```

The probe DTB had 324 nodes with compatible or firmware-name. Of 196 with
enabled ancestry, 96 had a first-string source hit, 40 a fallback and 60
no literal hit. These numbers cannot be interpreted as a support percentage.
Versus kaanapali-mtp, eight compatible strings were unique to the target,
ten unique to the reference and 70 matching paths differed in enabled state.
The probe explicitly disables many devices, so those 70 are not hardware
differences. The eight include the board ID, fixed regulator, framebuffer,
AA601 panel, S3910 touch, TFA9874 amps, NXP NFC and PCI ID 17cb:110e.

| Area | Source evidence in pinned kernel | Next discriminating test |
|---|---|---|
| USB | dwc3-qcom.c matches qcom,snps-dwc3. M31 eUSB2 and QMP combo use SM8750 fallbacks. PMIH0108 repeater uses PM8550B match. | Trace regulators, role dependencies and PHY reset. QMP parent=m forced combo=m until explicitly built in. Future USB enumeration plus the ACM message would demonstrate userspace. |
| Display | panel-oneplus-aa601.c matches. Probe disables MDSS. Common framebuffer node name b8000000 disagrees with reg fc800000. | Resolve the discrepancy with matching stock reservations. Check PMIC rail sequence before any panel test. DRM_PANEL_ONEPLUS_AA601 is off in M1. |
| Touch | synaptics_tcm_spi.c matches S3910 on SPI19. Both TCM options resolved built in. Bus disabled. | Compare IRQ polarity, supplies, reset and coordinate limits, then test events independent of the compositor. |
| GPU and video | GPU ZAP and Iris firmware named below. No acceleration tested. | Check GPU, GMU, IOMMU and Mesa generation support independently. Start with software rendering. |
| Wi-Fi and Bluetooth | PCIe0 17cb:110e, WCN7850 family Bluetooth on UART18, shared PMU. | Verify PCI ID, board data, regulators and coexistence. Match firmware requests by exact path. |
| Audio, haptics, NFC | Two TFA9874 at 0x34/0x35, qcom,hv-haptics and nxp,nxp-nci-i2c have literal hits. | Confirm DSP topology, amplifier protection and calibration before powered audio. Verify interrupt and regulator wiring separately. |
| Modem | No literal driver hit for either oplus,kaanapali-mpss-pas or oplus,sm8750-mpss-pas. qcom_q6v5_pas.c has a different qcom prefix. | Investigate intentional disablement, PAS ownership and reserved memory. Reject speculative compatible edits. Do not load modem firmware or write NV. |
| Storage and power | Probe disables UFS at both DT and config levels. Charging, thermal, suspend, battery reporting, watchdog and unattended recovery unverified. | Reconcile stock memory, LUN map, thermal protection and independent recovery before even a short attended boot. |
| Other | Cameras, GNSS, fingerprint, sensors, voice and emergency calls UNKNOWN. | Require separate acceptance evidence for each. No daily-driver claim. |

## Firmware sourcing

Use Lineage's manifests and device properties to identify candidates. For
an authorized later test use the owner's exact matching stock build, record
its provenance and hashes privately, and map each file to what Linux requests.
Do not flash Android firmware as a prerequisite. The
[existing firmware collection](https://github.com/Xlie-Electronic-Customs/linux-firmware-oplus-infiniti)
is a comparison lead only. No files were imported or authenticated.

| Consumer | Names to look for, not a verified extraction map |
|---|---|
| GPU / Iris | qcom/kaanapali/OnePlus/Infiniti/gen80200_zap.mbn and vpu40_2v.mbn in the same directory |
| Bluetooth | brhbtnv20 and brhbtfw20.mbn from the DT. Check driver filename expansion. |
| SOCCP / IPA | soccp.mbn, soccp_dtb.mbn and ipa_fws.mdt |
| ADSP / CDSP | SM8550 fallback resources in qcom_q6v5_pas.c name adsp.mdt, adsp_dtb.mdt, cdsp.mdt and cdsp_dtb.mdt. Check split segments and signatures. |

A file name match is insufficient. Require the correct version, board data,
loader format, dependencies, licensing and a rollback plan. Never carry
per-unit NV, calibration, keys or identifiers between phones. No firmware
is bundled in the USB probe.

## Remaining offline work

Cross-build Image.gz with the reviewed BusyBox applets, inspect the embedded
archive and run DT schema validation. Compare the stock v4 headers, DTBO
selection and memory fixups against the candidate. Resolve whether this
specific ABL can accept a temporary payload and supply the selected DTB.
Unknown handoff keeps this branch offline. Any eventual hardware study
needs a new owner decision and recovery plan independent of the Pixel work.
