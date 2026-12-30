# Android Behaviour Reference Probes

```text
atl=0c1897e+changes series-tree=30b1354ad image=atl-test-lc@a791cbfc7921 arch=amd64 where=container checks-on date=2026-12-30
```

Standalone test APKs that record real Android 35 (headless x86_64 emulator, Pixel 6 profile, animations disabled) behaviour and diff ATL (`atl-test-lc`, `--sdk-int=29`) against those normalized event streams. Complements `atl/probes/` without duplicating `fragments`, `services`, `system`, `awake`, or `turned`.

No binaries are committed: `build.sh` generates a 16x16 PNG icon at build time and signs with a gitignored throwaway `debug.keystore`.

## Build, Run, and Self-Test

```bash
# 1. Unit tests for empty / too-few / truncated / crashed stream rejection
python3 test_diff_logs.py -v

# 2. Build all probe APKs (plain Android SDK tools, no Gradle)
./build.sh

# 3. Run ATL (default IMAGE=atl-test-lc) and diff against expected/
./compare.sh --vs-expected all
./compare.sh --vs-expected config-all

# 4. Record expected/ from the headless Android 35 emulator and verify repeat stability
./compare.sh --record --repeat 2 config-all
```

Environment overrides: `IMAGE` (default `atl-test-lc`), `ATL_ARGS` (default `--sdk-int=29`), `EMU_PORT` (default `5556`), `EMU_MEM` (default `2560`), `REF_TMP` (default `~/.cache/atl-gem`), `OUT_DIR` (keep run outputs instead of deleting on exit), `KEEP_AVD=1`.

The script never touches physical devices (`adb` is strictly pinned to `emulator-$EMU_PORT`) and never runs the emulator and Docker container at the same time.

### Comparison Validity Checks (`diff_logs.py`)

`diff_logs.py diff` exits:
- `0` (`MATCH`): non-empty, meets `--min-events` (always `>= 1`), contains `--end-marker` on both sides, no crash signatures, and streams are identical.
- `1` (`DIFF`): valid, complete, crash-free streams that differ.
- `2` (`FAIL`): empty, whitespace-only, fewer than `--min-events`, missing `--end-marker` (`TRUNCATED`), or crash signature in stream or raw log (`CRASHED`) — even when both files are identical.

`compare.sh` passes per-scenario `--min-events`, `--end-marker`, and raw log paths (`--raw-a` / `--raw-b`). `test_diff_logs.py` covers 12 cases (12/12 passing).

## Status Matrix (`atl-test-lc`, `--sdk-int=29`)

| Scenario | APK / Activity | Android 35 Events (2x stability) | `atl-test-lc` Result |
|---|---|---|---|
| `lifecycle` | `lifecycle.apk` / `.MainActivity` | 21 (2/2 identical) | `MATCH` (21 events) |
| `lifecycle-immediate` | `lifecycle.apk` / `.MainActivity` (`mode=immediate`) | 17 (3/3 identical) | `MATCH` (17 events) |
| `results` | `results.apk` / `.MainActivity` | 67 | `MATCH` (67 events) |
| `savedstate` | `savedstate.apk` / `.MainActivity` | 16 | `MATCH` (16 events) |
| `config-default` | `config.apk` / `.DefaultActivity` (no flags) | 44 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-flag-orientation` | `config.apk` / `.FlagOrientationActivity` (`orientation`) | 44 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-flag-screensize` | `config.apk` / `.FlagScreenSizeActivity` (`screenSize`) | 44 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-flag-smallest` | `config.apk` / `.FlagSmallestActivity` (`smallestScreenSize`) | 44 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-flag-orient-size` | `config.apk` / `.FlagOrientSizeActivity` (`orientation\|screenSize`) | 28 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-flag-orient-size-smallest` | `config.apk` / `.FlagOrientSizeSmallestActivity` (`orientation\|screenSize\|smallestScreenSize`) | 12 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-flag-screenlayout` | `config.apk` / `.FlagScreenLayoutActivity` (`...\|screenLayout`) | 12 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-handled` | `config.apk` / `.HandledActivity` (`...\|keyboardHidden`) | 12 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-density` | `config.apk` / `.DensityDefaultActivity` (no flags) | 26 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-density-handled` | `config.apk` / `.DensityHandledActivity` (`density`) | 18 (2/2 identical) | `FAIL` (7 events, truncated) |
| `config-fragments` | `config.apk` / `.FragmentsActivity` (normal + retained) | 83 (2/2 identical) | `FAIL` (26 events, truncated) |
| `config-dialogs` | `config.apk` / `.DialogsActivity` (`DialogFragment`) | 64 (2/2 identical) | `FAIL` (19 events, truncated) |
| `config-alertdialog` | `config.apk` / `.AlertDialogActivity` (plain `AlertDialog`) | 30 (2/2 identical) | `FAIL` (9 events, truncated) |
| `bgfg-home` | `bgfg.apk` / `.MainActivity` (`scenario=bgfg-home`) | 9 | `FAIL` (3 events, too few) |
| `bgfg-screenoff` | `bgfg.apk` / `.MainActivity` (`scenario=bgfg-screenoff`) | 11 | `FAIL` (3 events, too few, truncated) |

---

## Standalone Bug Reports

Each section below is self-contained for reporting to upstream ATL. Build the relevant APK with `./build.sh <probe>`.

### 1. Configuration changes are never delivered on window resize or scale change (`config.apk`)

- **APK:** `./build.sh config` -> `config/out/config.apk`
- **Repro:** `./compare.sh --vs-expected config-default` (or any `config-*` scenario; Sway resizes `HEADLESS-1` `540x1100` -> `1100x540` -> `800x450` -> `540x1100` and toggles `scale 1.5` -> `1`, confirmed via `swaymsg -t get_tree` / `get_outputs`).
- **What fails:**
  1. No `onConfigurationChanged` callback and no activity recreation occur for any flag combination, resize, or scale change.
  2. `Configuration.smallestScreenWidthDp` is `0`, so `values-sw360dp`/`values-sw400dp` fall back to `default` (`sw<360`) on a `540x1100` dp screen.
  3. `Configuration.screenHeightDp=1100` disagrees with `DisplayMetrics.heightPixels=1053` (47 px window header).
  4. Closing the window (`swaymsg kill`) invokes `onSaveInstanceState` and calls `onDestroy` with `finishing=false` (so `:END` is never emitted).

**Android 35 `REFINFO` (`config-default`, `user_rotation 1` -> `wm size 900x1600` -> `wm size reset` -> `user_rotation 0`):**
```text
gen=1 wDp=411 hDp=818 swDp=411 dpi=420 layout=0x10000162 dm=1080x2146@420 diff=initial res=port,w<600,h>=600,sw>=400
gen=2 wDp=818 hDp=411 swDp=411 dpi=420 layout=0x10000162 dm=2146x1080@420 diff=orientation|screenSize|0x20000000 res=land,w>=600,h<600,sw>=400
gen=3 wDp=529 hDp=343 swDp=343 dpi=420 layout=0x10000162 dm=1389x900@420  diff=screenSize|smallestScreenSize|0x20000000 res=land,w<600,h<600,sw<360
gen=4 wDp=818 hDp=411 swDp=411 dpi=420 layout=0x10000162 dm=2146x1080@420 diff=screenSize|smallestScreenSize|0x20000000 res=land,w>=600,h<600,sw>=400
gen=5 wDp=411 hDp=818 swDp=411 dpi=420 layout=0x10000162 dm=1080x2146@420 diff=orientation|screenSize|0x20000000 res=port,w<600,h>=600,sw>=400
```

**ATL `REFINFO` (`config-default`):**
```text
gen=1 wDp=540 hDp=1100 swDp=0 dpi=160 layout=0x2 dm=540x1053@160 diff=initial res=port,w<600,h>=600,sw<360
```

**Android 35 trace (`config-default`, full stream in [`expected/config-default.txt`](expected/config-default.txt)):**
```text
config-default C:onCreate gen=1 saved=false retained=false orient=port aspect=tall sizeChanged=false dpiChanged=false dmMatch=true layout=default res=port,w<600,h>=600,sw>=400
config-default C:onStart gen=1
config-default C:onResume gen=1
config-default C:onPause gen=1 changing=true finishing=false
config-default C:onStop gen=1 changing=true finishing=false
config-default C:onSaveInstanceState gen=1 changing=true finishing=false
config-default C:onRetainNonConfigurationInstance gen=1
config-default C:onDestroy gen=1 changing=true finishing=false
config-default C:onCreate gen=2 saved=true retained=true prevGen=1 count=1 note=init orient=land aspect=wide sizeChanged=true dpiChanged=false dmMatch=true layout=land res=land,w>=600,h<600,sw>=400
config-default C:onStart gen=2
config-default C:onRestoreInstanceState gen=2 prevGen=1 count=1 note=init edit=typed-1
config-default C:onResume gen=2
... (gen=3 resize to sw<360, gen=4 resize back to sw>=400, gen=5 portrait, then finish() -> changing=false finishing=true -> C:END)
```

**ATL trace (`config-default`, identical shape for all `config-flag-*`, `config-handled`, `config-density*`):**
```text
config-default C:onCreate gen=1 saved=false retained=false orient=port aspect=tall sizeChanged=false dpiChanged=false dmMatch=true layout=default res=port,w<600,h>=600,sw<360
config-default C:onStart gen=1
config-default C:onResume gen=1
config-default C:onPause gen=1 changing=false finishing=false
config-default C:onStop gen=1 changing=false finishing=false
config-default C:onSaveInstanceState gen=1 changing=false finishing=false
config-default C:onDestroy gen=1 changing=false finishing=false
```

### 2. `android:configChanges` flag matrix (`config.apk`)

- **APK / Repro:** `./build.sh config`, then `./compare.sh --vs-expected config-flag-orientation` (and siblings below).
- **Android 35 results** (full traces in `expected/config-flag-*.txt`, `expected/config-handled.txt`):
  - `orientation` only (`expected/config-flag-orientation.txt`): still recreated on every step (`gen=1..5`) because `screenSize` also changed.
  - `screenSize` only (`expected/config-flag-screensize.txt`): still recreated on every step because `orientation` or `smallestScreenSize` also changed.
  - `smallestScreenSize` only (`expected/config-flag-smallest.txt`): still recreated on every step because `screenSize` also changed.
  - `orientation|screenSize` (`expected/config-flag-orient-size.txt`): survives rotation (`onConfigurationChanged gen=1 ... layout=default res=land,w>=600,h<600,sw>=400`, proving `Resources` updates while the inflated view stays `layout=default`), recreates on `wm size 900x1600` (`gen=2`, `layout=land`, `sw<360`) and `wm size reset` (`gen=3`), survives rotating back.
  - `orientation|screenSize|smallestScreenSize`, `+screenLayout`, and `config-handled` (`+keyboardHidden`): stay on `gen=1` through all 4 transitions with `cfgSynced=true` and `dmMatch=true`.
- **ATL (`atl-test-lc`):** All 8 activities emit only initial create/start/resume and close with `finishing=false` (same 7-event trace as `config-default` above).

### 3. Density changes (`config-density`, `config-density-handled`)

- **APK / Repro:** `./build.sh config`, then `./compare.sh --vs-expected config-density` and `config-density-handled`.
- **Android 35:**
  - `config-density` (no flags, [`expected/config-density.txt`](expected/config-density.txt)): recreates on both `wm density 320` (`dpi=320`, `wDp=540`, `hDp=1073`, `swDp=540`, `layout=0x10000163`) and `wm density reset` (`gen=1 -> 2 -> 3`, `edit=typed-1` preserved).
  - `config-density-handled` (`configChanges="density"`, [`expected/config-density-handled.txt`](expected/config-density-handled.txt)): receives `onConfigurationChanged` on `wm density 320` (`diff=screenSize|smallestScreenSize|screenLayout|density`), then recreates on `wm density reset` because `dm` height shifted `1080x2146 -> 1080x2176` with `0x20000000` (`CONFIG_WINDOW_CONFIGURATION`).
- **ATL (`atl-test-lc`):** Sway `output HEADLESS-1 scale 1.5` -> `1` produces no callback and no recreation (same 7-event trace as `config-default`).

### 4. Fragments across start/stop/rotation (`config-fragments`)

- **APK / Repro:** `./build.sh config`, then `./compare.sh --vs-expected config-fragments`.
- **What fails on ATL even without rotation:**
  1. `F:onStart`/`RF:onStart` and `F:onResume`/`RF:onResume` run **before** `A:onStart`/`A:onResume` (Android 35 runs `A` first, then `F`, then `RF`).
  2. Neither `F:onSaveInstanceState` nor `RF:onSaveInstanceState` runs when `A:onSaveInstanceState` runs.
  3. Window resize does not recreate `A` or `F`, nor trigger `RF` detach/reattach with retained `mem=42`.

**Android 35 trace (excerpt; full 83-event trace in [`expected/config-fragments.txt`](expected/config-fragments.txt)):**
```text
config-fragments A:onCreate gen=1 saved=false retained=false orient=port aspect=tall sizeChanged=false dpiChanged=false dmMatch=true layout=default res=port,w<600,h>=600,sw>=400
config-fragments A:fragmentsAdded
config-fragments F:onAttach inst=1
config-fragments F:onCreate inst=1 saved=false
config-fragments F:onCreateView inst=1 saved=false
config-fragments RF:onAttach inst=1 mem=0
config-fragments RF:onCreate inst=1 saved=false mem=42
config-fragments A:onStart gen=1
config-fragments F:onStart inst=1
config-fragments RF:onStart inst=1 mem=42
config-fragments A:onResume gen=1
config-fragments F:onResume inst=1
config-fragments RF:onResume inst=1 mem=42
... on rotation: F/RF/A onPause -> onStop -> onSaveInstanceState -> A:onRetainNonConfigurationInstance -> F:onDestroyView/onDestroy/onDetach -> RF:onDetach (no onDestroy) -> A:onDestroy
... recreated: F:onAttach/onCreate(inst=2,saved=true,tagVal=f-state-1) -> RF:onAttach(inst=1,mem=42, no onCreate) -> A:onCreate(gen=2,saved=true,retained=true) -> ...
```

**ATL trace (`config-fragments`):**
```text
config-fragments A:onCreate gen=1 saved=false retained=false orient=port aspect=tall sizeChanged=false dpiChanged=false dmMatch=true layout=default res=port,w<600,h>=600,sw<360
config-fragments A:fragmentsAdded
config-fragments F:onAttach inst=1
config-fragments F:onCreate inst=1 saved=false
config-fragments F:onCreateView inst=1 saved=false
config-fragments RF:onAttach inst=1 mem=0
config-fragments RF:onCreate inst=1 saved=false mem=42
config-fragments F:onStart inst=1
config-fragments RF:onStart inst=1 mem=42
config-fragments A:onStart gen=1
config-fragments F:onResume inst=1
config-fragments RF:onResume inst=1 mem=42
config-fragments A:onResume gen=1
config-fragments F:onPause inst=1
config-fragments RF:onPause inst=1
config-fragments A:onPause gen=1 changing=false finishing=false
config-fragments F:onStop inst=1
config-fragments RF:onStop inst=1
config-fragments A:onStop gen=1 changing=false finishing=false
config-fragments A:onSaveInstanceState gen=1 changing=false finishing=false
config-fragments F:onDestroyView inst=1
config-fragments F:onDestroy inst=1
config-fragments F:onDetach inst=1
config-fragments RF:onDestroy inst=1
config-fragments RF:onDetach inst=1
config-fragments A:onDestroy gen=1 changing=false finishing=false
```

### 5. `DialogFragment` and plain `AlertDialog` (`config-dialogs`, `config-alertdialog`)

- **APK / Repro:** `./build.sh config`, then `./compare.sh --vs-expected config-dialogs` and `config-alertdialog`.
- **What fails on ATL:**
  - `config-dialogs`: same reversed `onStart`/`onResume` (`DF` before `A`), missing `DF:onSaveInstanceState`, and no recreation on resize (full Android 35 64-event trace in [`expected/config-dialogs.txt`](expected/config-dialogs.txt); on Android, `DF` is recreated as `inst=2 saved=true msg=dlg-state-1` with `showing=true`).
  - `config-alertdialog`: on Android 35 ([`expected/config-alertdialog.txt`](expected/config-alertdialog.txt)), the plain `AlertDialog` is still showing at `onDestroy` (`wasShowing=true dismissed=true`) and is not recreated (`AD:afterRecreate showing=false`). On ATL, no recreation occurs on resize.

**ATL trace (`config-dialogs`):**
```text
config-dialogs A:onCreate gen=1 saved=false retained=false orient=port aspect=tall sizeChanged=false dpiChanged=false dmMatch=true layout=default res=port,w<600,h>=600,sw<360
config-dialogs A:dialogShown
config-dialogs DF:onAttach inst=1
config-dialogs DF:onCreate inst=1 saved=false
config-dialogs DF:onCreateDialog inst=1 saved=false
config-dialogs DF:onStart inst=1 showing=true
config-dialogs A:onStart gen=1
config-dialogs DF:onResume inst=1
config-dialogs A:onResume gen=1
config-dialogs A:dialogState showing=true
config-dialogs DF:onPause inst=1
config-dialogs A:onPause gen=1 changing=false finishing=false
config-dialogs DF:onStop inst=1
config-dialogs A:onStop gen=1 changing=false finishing=false
config-dialogs A:onSaveInstanceState gen=1 changing=false finishing=false
config-dialogs DF:onDestroyView inst=1
config-dialogs DF:onDestroy inst=1
config-dialogs DF:onDetach inst=1
config-dialogs A:onDestroy gen=1 changing=false finishing=false
```

### 6. Background / Home and screen off / on (`bgfg-home`, `bgfg-screenoff`)

- **APK / Repro:** `./build.sh bgfg`, then `./compare.sh --vs-expected bgfg-home` and `bgfg-screenoff`.
- **What fails on ATL:** Sway workspace switch (`workspace 2` -> `1`) and output power toggle (`output HEADLESS-1 power off` -> `on`) fire no `onPause`, `onStop`, `onSaveInstanceState`, `onRestart`, `ACTION_SCREEN_OFF`, or `ACTION_SCREEN_ON`.

**Android 35 trace (`bgfg-home`, [`expected/bgfg-home.txt`](expected/bgfg-home.txt)):**
```text
bgfg-home B:onCreate saved=false interactive=true
bgfg-home B:onStart interactive=true
bgfg-home B:onResume interactive=true
bgfg-home B:onPause interactive=true finishing=false
bgfg-home B:onStop interactive=true finishing=false
bgfg-home B:onSaveInstanceState interactive=true finishing=false
bgfg-home B:onRestart interactive=true
bgfg-home B:onStart interactive=true
bgfg-home B:onResume interactive=true
```

**ATL trace (`bgfg-home`):**
```text
bgfg-home B:onCreate saved=false interactive=true
bgfg-home B:onStart interactive=true
bgfg-home B:onResume interactive=true
```

**Android 35 trace (`bgfg-screenoff`, [`expected/bgfg-screenoff.txt`](expected/bgfg-screenoff.txt)):**
```text
bgfg-screenoff B:onCreate saved=false interactive=true
bgfg-screenoff B:onStart interactive=true
bgfg-screenoff B:onResume interactive=true
bgfg-screenoff B:onPause interactive=false finishing=false
bgfg-screenoff B:onStop interactive=false finishing=false
bgfg-screenoff B:onSaveInstanceState interactive=false finishing=false
bgfg-screenoff B:broadcast SCREEN_OFF interactive=false
bgfg-screenoff B:onRestart interactive=true
bgfg-screenoff B:onStart interactive=true
bgfg-screenoff B:onResume interactive=true
bgfg-screenoff B:broadcast SCREEN_ON interactive=true
```

**ATL trace (`bgfg-screenoff`):**
```text
bgfg-screenoff B:onCreate saved=false interactive=true
bgfg-screenoff B:onStart interactive=true
bgfg-screenoff B:onResume interactive=true
```

### 7. Passing baselines (`lifecycle`, `lifecycle-immediate`, `results`, `savedstate`)

All four match Android 35 identically on `atl-test-lc`:
- `lifecycle` (`./build.sh lifecycle`, [`expected/lifecycle.txt`](expected/lifecycle.txt)): `MATCH` (21 events).
- `lifecycle-immediate` (`./build.sh lifecycle`, [`expected/lifecycle-immediate.txt`](expected/lifecycle-immediate.txt)): `MATCH` (17 events).
- `results` (`./build.sh results`, [`expected/results.txt`](expected/results.txt)): `MATCH` (67 events).
- `savedstate` (`./build.sh savedstate`, [`expected/savedstate.txt`](expected/savedstate.txt)): `MATCH` (16 events).

## Limits

- **API version:** Expected traces are from Android 35 (API 35) while ATL defaults to `--sdk-int=29` (Android 10); both are API 28+ (`onSaveInstanceState` after `onStop`).
- **Desktop vs Android mapping:** Headless Sway output resize/scale, workspace switch, and `output power off/on` approximate rotation, display resize/density, Home, and screen off/on.
- **Not tested:** Physical devices, multi-window/split-screen, process death under memory pressure, `PersistableBundle`, AndroidX `Fragment`/`DialogFragment` (probes use framework `android.app.Fragment`/`DialogFragment`), and `configChanges` flags beyond `orientation`, `screenSize`, `smallestScreenSize`, `screenLayout`, `keyboardHidden`, and `density`.
