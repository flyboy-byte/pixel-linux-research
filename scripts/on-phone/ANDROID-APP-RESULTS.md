# `android-app`

One stdlib-only Python 3 command to manage Android apps across AHL and ATL without requiring the user to pick a runtime.

```
scripts/on-phone/android-app install APK [--runtime ahl|atl] [--allow-old-target] [--net|--no-net]
scripts/on-phone/android-app list [--json]
scripts/on-phone/android-app launch PKG [--runtime ahl|atl]
scripts/on-phone/android-app remove PKG [--keep-data]
scripts/on-phone/android-app info PKG [--json]
scripts/on-phone/android-app doctor PKG [--json]
```

## Design
- **State:** single JSON file (`$ANDROID_APP_STATE` or `$XDG_DATA_HOME/android-app/apps.json`) with `apps` (managed installs) and `failures` (last failed `install`/`launch`/`remove`, even if install failed before the app existed).
- **Default runtime rule:**
  1. Already managed by `android-app`: keep its recorded runtime; refuse cross-runtime switches (never moves data).
  2. Already installed externally (unmanaged): refuse to overwrite or install a second copy; `list` and `info` still show it, `remove` refuses to touch it.
  3. Only one runtime available: use it.
  4. Both available: prefer AHL (required for split bundles `.apks`/`.xapk`/`.apkm`, and for `arm64-v8a`-only APKs on `x86_64`).
  5. 32-bit-only APKs are rejected early.
- **No duplicate icons:** `android-app` never writes its own `.desktop` entry. It relies on the chosen runtime's entry (`io.github.Jimbambuli.AHL.<pkg>.desktop` or `<pkg>.desktop`) and flags any pre-existing dual entries in `list` and `info` without modifying unmanaged files.
- **Doctor:** shows the last recorded failure plus fatal/crash lines from AHL's app log (`<pkg>.log`, `<pkg>.log.1`) and `broker.log`. Filtered to skip benign `W`-level caught exceptions (e.g., `MediaPlayer` `NullPointerException` on launch) and the stock `android.xr` flag lookup warning.

## What was tested
- **Fake runtimes** (`scripts/on-phone/test_android_app.py`, 9 tests): all pass (`python3 -m unittest -v scripts/on-phone/test_android_app.py`). Covers default selection, ATL fallback, `--runtime atl --no-net`, cross-runtime switch refusal, unmanaged app protection, duplicate icon warning, split bundle handling, `--keep-data`, and `doctor` (install/launch failure + AHL crash log + benign log filtering).
- **Real AHL on laptop** (extracted Beta 1 AppImage in headless sway + `dbus-run-session`, isolated `HOME`/`XDG_RUNTIME_DIR`): `install org.fossify.clock.apk` -> `list` -> single `.desktop` entry -> `info` (12 permissions, `1.6.0`, `0 B` pre-launch, `507.9 KiB` post-launch) -> `launch` (`Status: ok`, `COLD`, `2200 ms`, screenshot confirmed rendered) -> `remove` (app, data, and `.desktop` removed). Log filter verified to return no false failure on the real `org.fossify.clock.log`.
- **Real ATL in Docker (`atl-test-phone`)** (`atl-app` and `atl-open` mounted read-only from branch `atl/probe`): `install org.fossify.clock.apk` (auto-selected ATL when only ATL was configured) -> `list` -> single `org.fossify.clock.desktop` -> `info` (same 12 permissions, `1.6.0`) -> `doctor` -> `remove` (app, data, and `.desktop` removed).

## What failed / was not tested
- **ATL `launch` in Docker:** failed cleanly with exit 1 (`atl-open` expects `XDG_RUNTIME_DIR` and `atl-wayland-box`), and `doctor` recorded the failure as expected.
- **Mixed real AHL + real ATL side-by-side on the same desktop:** not run in one live session (covered by fake-runtime tests).
- **Phone (`lynx`, `arm64`) and `files.tsv` wiring:** not tested (laptop only).
- **Real AHL crash (`FATAL EXCEPTION`):** log filter tested with synthetic logs, not a live crashing app.
- **`info` data size for AHL pre-launch:** reads `0 B` until the app runs once and populates `$AHL_HOME/apps/<pkg>`.
