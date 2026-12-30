# Real app tasks on AHL and ATL (2026-12-30)

`python3 atl/apps/qualify/qualify.py --runtime atl|ahl|both [app...]` drives the same task file (`apps/<name>.py`) on both runtimes using a unified step loop (`v:`/`vt:`/`vo:`/`vob:` text matching with label + OCR fallback, fractional `p:` taps, `t:` typing, `k:`/`back:` keys, `q:` close, `a:` screenshots). Each persistence app runs twice on the same data directory to check close and cold reopen.

- **AHL:** `ahl 1.0.0-beta.1 (155f7816411c)` on host headless sway (`1080x2400 scale 2.5`), `env -i` inside `dbus-run-session`.
- **ATL:** `image=atl-test-phone@cf235c80fb51 arch=amd64 where=container (no /usr/share/atl-build) date=2026-12-30`.
- **APKs:** `wt-atl/atl/results/panel-apks` (`org.mozilla.fennec_fdroid.apk` is `arm64-v8a` only; all others include `x86_64` or are pure Java).

## Results (7 target apps)

| app | AHL primary / saved / reopen | AHL first screen (wall / Android) | AHL app / total PSS (MB) | ATL primary / saved / reopen | ATL first screen (wall) | ATL app / total PSS (MB) |
|---|---|---|---|---|---|---|
| Aegis | **pass / pass / pass** | 1.39 s (716 ms) | 70.9 / 316.7 | FAIL / **pass** / **pass** | 1.38 s | 227.2 / 317.6 |
| KeePassDX | **pass / pass / pass** | 1.23 s (523 ms) | 110.6 / 373.4 | FAIL / FAIL / not checked | 1.14 s | 312.4 / 407.0 |
| Markor | **pass / pass / pass** | 1.38 s (653 ms) | 114.8 / 337.7 | **pass** / FAIL / **pass** | 1.39 s | 259.0 / 347.7 |
| Element | **pass** (no account) | 1.55 s (832 ms) | 168.2 / 356.4 | FAIL (no account) | 25.29 s | 409.8 / 498.3 |
| Mastodon | **pass** (no account) | 1.32 s (581 ms) | 79.3 / 335.6 | **pass** (no account) | 1.90 s | 270.4 / 361.5 |
| Fennec | FAIL (`arm64-v8a` APK) | 1.78 s (1082 ms) | - / - | FAIL (`arm64-v8a` APK) | none | - / - |
| Organic Maps | **pass** (map downloaded) | 1.32 s (632 ms) | 160.9 / 357.8 | FAIL (stuck on splash) | 1.39 s | 227.5 / 311.8 |

Notes on `saved` and `reopen`:
- **Element** and **Mastodon** intentionally create no account (`not checked` for `saved`/`reopen`).
- **Organic Maps** checks reaching the rendered world map (after the location prompt and 62 MB world overview download); `saved`/`reopen` were not checked.
- **Fennec** tests the `arm64-v8a`-only APK in `panel-apks`; no `x86_64` build was available in the allowed read-only APK folders.
- `width` narrowing was skipped (`skip_width=True`) for this unified run.

## Failures and causes seen

- **AHL / Fennec:** ran under AHL's `berberis` ARM64 translator, hit four `hiddenapi` JNI denials on `GeckoThread` (`java.lang.Boolean/Integer/Long/Double.value`), and crashed with `SIGSEGV` (`si_addr=0x8`).
- **ATL / Fennec:** crashed on startup with `UnsatisfiedLinkError` for `com/sun/jna/android-x86-64/libjnidispatch.so` followed by a pending-exception JNI abort (`arm64-v8a`-only APK on `amd64` container).
- **ATL / Element:** reached `Select your server` (`https://matrix.org/`) and returned `SSL Error.` after tapping `NEXT` (AHL reached `Welcome back!` with `matrix.org` and the SSO `Continue` button).
- **ATL / Organic Maps:** stayed on the green splash screen (`Organic Maps / Map data from OpenStreetMap`) instead of advancing to the map download/world map.
- **ATL / Aegis:** saved `aegis.json` and reopened cleanly with `QualifyIssuer (QualifyName)` visible, but `run1/a-done.png` was blank after Save (did not redraw before closing).
- **ATL / Markor:** created and reopened `qualify-note.md` (`primary=pass`, `reopen=pass`), but the file on disk was 0 bytes (`QualifyMarkorBody` was not flushed/written before close).
- **ATL / KeePassDX:** stopped in the GTK Save dialog (`text "OK" never appeared`); the `Save` button remained disabled after the unified flow's `Create new vault` tap.

## Memory cost: single app measured (multi-app `--cost` sweep not reached)

- The runner implements `qualify.py --cost --runtime ahl|atl`, which keeps 0, 1, 2, 3 apps open concurrently and records total PSS and marginal delta per added app. That concurrent sweep was **not reached** before wrap-up.
- From the single-app runs above:
  - **AHL** total process-tree PSS with one app open ranged from **316.7 to 373.4 MB** (`111–125` processes), of which the app itself (`dumpsys meminfo TOTAL PSS`) was **70.9 to 168.2 MB** (implying roughly **200–255 MB** of shared AHL runtime overhead paid once).
  - **ATL** runs each app in its own process/container: total container PSS (`android-translation-layer` + helper) ranged from **311.8 to 498.3 MB** (`227.2–409.8 MB` for the ATL process alone).
  - Actual measured delta for a 2nd and 3rd concurrent app on AHL vs ATL remains **not verified** until `--cost` is run.

## Runner changes

- Added `atl/apps/qualify/ahl_driver.py` (isolated sway + `dbus-run-session` + AHL broker, `grim`, `ahl shell input tap/swipe/keyevent`, `wtype` for text because `ahl shell input` has no `text` subcommand, `dumpsys meminfo`, `/proc/*/smaps_rollup` PSS sum, regular-file snapshot of `ce/` + `Documents/` + `Download/` skipping Realm FIFOs).
- Added `atl/apps/qualify/atl_driver.py` (interactive `atl-test-phone` container agent sharing the exact same host-side step loop, first-screen polling, and PSS sum).
- Extended `atl/apps/qualify/qualify.py` with `--runtime atl|ahl|both`, `--cost`, OCR phrase bounding boxes (including white-on-color button passes and `afr` language fallback), on-screen label filtering, `vo:`/`vob:` optional/back actions, `p:` fractional coordinates, `not_see`, and graceful fallback when an ATL image has no `/usr/share/atl-build`.
- Updated `apps/{aegis,element,keepass,mastodon}.py` and added `apps/{markor,fennec,organicmaps}.py`.

## Not verified

- Concurrent multi-app `--cost` benchmark (stopped at wrap-up before running it).
- Arm64 / phone runs (all numbers here are laptop `x86_64` / `amd64` only).
- `x86_64` Fennec APK (none present in the read-only APK folders).
- Width narrowing / rotation across the 7 tasks.
- Repeat runs (one passing run per row) and audio/camera/GPS apps.
- Live-service stability for Element and Mastodon, and map download timing variability for Organic Maps.
