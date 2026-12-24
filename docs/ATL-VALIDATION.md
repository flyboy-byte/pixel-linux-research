# ATL validation workflow

2026-12-23 • isolated branch atl/validation from atl/probe 84f5621. Host only.
Run from atl/. All private output belongs in ignored results/. Do not distribute the SDK-filled jar.
Use trusted APKs only. The interactive launcher now keys storage by APK SHA-256.
Old results/data stays untouched. New APK versions start clean. ATL_DATA no longer selects a folder.

## Ownership and optional changes

Claude owns atl/probe, phone work and the shared test runner. Do not apply these
changes there. The runner, baseline, launcher and Fill.java changes discussed below
are parked in atl/patches/validation-host.patch, unapplied. In a disposable validation
checkout with these files present, from the repo root at 84f5621, use
`git apply --check atl/patches/validation-host.patch` before applying locally.
The host patch assumes a laptop CPU quota and requires atl/runtime.sh. For later
integration preserve Claude’s ARM limits and startup changes. Reports work directly
on saved outputs. The runtime patch is separate and targets ATL 9cac450.

## 1. Freeze the inputs

Choose one APK version per app before changing ATL. Keep known controls separate from unseen apps.
Write down one observable action per app, expected result, network requirement and startup budget.
For a new panel include native Android, Compose, React Native, Flutter and native media.
Record a fixed panel before patching. Keep failures in the denominator.
Use the unfilled api-impl.jar from the matching patched build, never build/fill/api-impl.jar.
The runner records hashes but cannot establish matching source provenance from a jar alone.

## 2. Compare startup offline

    python compare.py matrix results/panel-01 ../../atl-src/build/api-impl.jar \
      ../../wt-atl/atl/probe/out/probe.apk ../../wt-atl/atl/results/apks/drag-tree*.apk

Uses existing local atl-test and atl-test-patched images by ID. The middle run mounts the
unfilled Java implementation over the patched image. All three runs use cold caches,
no network, no microG and normal verification. Check manifest.json, cases.jsonl and summary.md.
Exit 1 if any case fails the drawing threshold, including expected failures in plain ATL.
A draw candidate means alive with a screenshot of at least 100 colors. Inspect the image.
Blank, late and low-color screens require investigation. Never infer persistence or input.
If startup timing changes, rerun all three arms with the same --seconds and a new directory.

## 3. Triage

    python compare.py report ../../wt-atl/atl/results/base{2,3} > results/gaps.md

For complete passing baseline directories. Collapse YouTube scenarios across runs.
For matrices the ranking unit is an APK filename. Review permission and data integrity
calls first, even with only one app. Flags are a name heuristic. Check each API contract.
A discovery-only draw identifies a candidate dependency. Reproduce with one implementation
and rerun the frozen panel. Count transfer only when a previously unseen app completes
its predefined action on the unfilled build without an app-specific workaround.

## 4. Functional checks and release decisions

Run baseline.sh in a fresh directory. ONLY=compose selects a single offline case.
The full baseline includes networked diagnostics and YouTube debug overrides.
Before calling an app supported, check its primary action, restart with the same private data,
verify the exact saved value, and repeat without debug overrides. Keep separate results for
keyboard, touch, resume and ARM. Block promotion on missing evidence, unexplained permission
success, data loss or a regression on a previously working action.

## 5. Isolation checks before general use

The test runner drops capabilities, forbids privilege gain, limits GPU access to renderD128
and removes shared writable caches. Interactive mode still connects to the host compositor.
Build images still contain developer tools and sudo configuration. No release sandbox yet.
Use a separate runtime image and disposable test data. Verify each app can save its own
sentinel, cannot read a sibling sentinel, and cannot use a disabled network or host services.
Require independent evidence for each boundary before accepting untrusted APKs.

## First laptop run

x86_64, 25 s. Plain f71cf72966f0, patched 5e95724dcb2d, unfilled jar 1c60f0e4484a.
Probe a990577b drew in all three. DragTree af8b5958 exited 10 on plain ATL with a missing
sensor interface. Both patched arms drew with 733 colors, zero generated calls observed.
No race, save or restore exercised. A 7 s cold probe captured one color during compilation.
Compose passed separately. Missing APK and reused output directory returned nonzero.
Saved base2/base3 yielded 3 NewPipe and 40 YouTube playback placeholders in each run.
Only the three-argument EditText constructor overlapped across those apps.

## Laptop and ARM handoff

Run these from atl/. A laptop run has no authority over a phone. For ARM, use
the existing approved bench procedure and collect its baseline separately.

1. Run `./preflight.sh` on the build host. It checks all three local image
   architectures, non-root writable home, render node access, runtime binaries
   and jar hashes. Compare the IDs to the intended build. Reusing an old tag
   can pass these checks. A successful image build alone proves no app behavior.
2. Run `./persistence.sh results/save-01 ../../wt-atl/atl/probe/out/probe.apk ../../atl-src/build/api-impl.jar`
   on the laptop. The second and third arguments are the trusted probe and
   matching unfilled JAR. The only data shared between launches is an explicit
   private directory. Require the exact random text, count 2 on reload, count 4
   on the next save and a separate control starting empty. A timeout, nonzero
   exit, unexpected generated call or missing event stops the check. This tests
   SharedPreferences in the probe. It does not prove application isolation.
3. Compare complete baseline folders with
   `python baseline_diff.py ../../wt-atl/atl/results/base2 ../../wt-atl/atl/results/base3`.
   Replace the second directory with a local copy of the ARM run when available.
   The comparison reads existing data only. Exit 1 means investigate a failure,
   missing evidence, or new placeholder signature. Exit 2 means invalid input.
   Review APK hash prefixes before attributing differences to architecture.
   A zero exit allows existing placeholders. It cannot certify a release.

The 11-case diagnostic baseline is separate from the offline startup matrix.
The historical baseline includes debug switches for YouTube and network access.
Use the same runner revision for controlled comparisons. Historical results with
different cache behavior or timings are observational.

### Follow-up evidence, 2026-12-23

- The three laptop image checks passed. The probe on the unfilled runtime
  passed both cross-process assertions and the fresh-directory control.
- Comparing base2 with base3 returned identical APK prefixes and placeholder
  sets in all 11 scenarios. The ARM results have not been compared.
- Four previously exercised sample APKs were chosen as controls, including
  the known Flower Finder failure. They cannot establish transfer to new apps.
  Regenerate the local report with `python compare.py summary results/controls-01`.
- Flower Finder (2bbdec43) failed on both plain and unfilled builds during
  SavedStateRegistryController.performRestore in ComponentActivity.onCreate.
  The later JNI abort followed an already pending IllegalStateException.
  The earlier one-color screenshot missed the distinction between a blank
  window and a crashed process. The underlying lifecycle cause remains unknown.
  Next diagnostic is a minimal AndroidX activity logging lifecycle state just
  before and after super.onCreate on stock Android and ATL, with matched versions.
- Final results for controls-01 at 25 seconds per case, x86_64. Compose,
  GLES3 JNI and AdaptiveIconDemo cleared the rendering threshold on all three
  builds. Flower Finder crashed with the same exception on all three including
  discovery. No generated calls were logged. The matrix correctly returned 1.

## 2026-12-23 laptop findings after the first panel

Flower Finder 2bbdec43, four conditions. Default min SDK 21. Stock here means
the local unfilled build before the fragment patch, not Android.

| Fragment timing | SDK 21 | SDK 24 |
|---|---|---|
| Original | Saved-state restarter exception | Same exception |
| After host onCreate returns | Missing rose drawable | 11 flowers, Rose opens with description |

The APK contains rose.png only under drawable-v24. Delaying onActivityCreated
until the host finishes onCreate removes the earlier exception. The SDK override
is opt-in for that APK hash alone. Other fragment lifecycles, including replacement
and reentrant transactions, need review. No ARM claim. Source base 9cac45091a03d1a0cd849b0b094ef0b5fa4db0b0.
Private fragment-01 image c4ca59c7b073 used for the 14-sample run. 10 processes
remained up with nonblank screenshots, including Unity (functionality unknown).
Tunnel and SDL exited and both VR apps crashed. No sound or input in that panel.
The separate Rose detail check used the same jar mounted over the patched image.
A second private rebuild succeeded. No upstream submission.

DragTree af8b5958 reached LATE and HISTORY (1) on the unfilled build. First run
reported runner failure during a script edit. Its database held a five-second
late result and a separate process loaded the matching history. A clean repeat
passed the interaction. Reload of the second run was not tested.

Discovery-only Fill.java change checked with javap. Generated checkOpNoThrow
returned SDK MODE_ERRORED (2). Existing ATL implementations are unaffected.
No YouTube rerun. check-boundary.sh passed for the private image with separate
writable data, temporary homes, no external network interface, read-only root
and zero effective capabilities. This is a container policy check only.
