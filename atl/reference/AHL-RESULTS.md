# Reference Probes on AHL (`ahl 1.0.0-beta.1`)

Compared `ahl 1.0.0-beta.1 (155f7816411c)` (Android 16 / API 36, `x86_64`, headless Sway `1080x2400 scale 2.5`, `400 dpi`) against `expected/*.txt` (Android 35 emulator, Pixel 6 profile).

## Run command

```bash
# Sway desktop driver (default; matches compare.sh ATL side)
AHL_BIN=/path/to/AppRun ./on-ahl.sh --driver sway --size 1080x2333 all

# Android shell driver (matches compare.sh Android side)
AHL_BIN=/path/to/AppRun ./on-ahl.sh --driver android --size 1080x2333 all

# Default launch (no --size) exposes the cold-start freeform -> tiled resize
AHL_BIN=/path/to/AppRun ./on-ahl.sh --driver sway all
```

`on-ahl.sh` starts its own headless Sway session, runs `ahl` with `env -i PATH=/usr/bin HOME=... XDG_RUNTIME_DIR=...` inside `dbus-run-session`, enables `ahl config logs verbose`, reuses `diff_logs.py` (`extract-android` parses AHL logs directly), and stops only the Sway and broker processes it started. `AHL_WORK` must keep `$AHL_WORK/home/.local/share/ahl` at `<= 78` bytes.

## Results matrix (Android 35 events vs AHL)

| Scenario | Android 35 | AHL sway (no `--size`) | AHL sway (`--size 1080x2333`) | AHL android (`--size 1080x2333`) | Diff cause |
|---|---:|---|---|---|---|
| `lifecycle` | 21 | DIFF (20) | **MATCH (21)** | **MATCH (21)** | No `--size`: AHL launch resize + probe uncancelled `Handler` |
| `lifecycle-immediate` | 17 | DIFF (26) | **MATCH (17)** | **MATCH (17)** | No `--size`: AHL launch resize + probe uncancelled `Handler` |
| `results` | 67 | FAIL (33) | **MATCH (67)** | **MATCH (67)** | No `--size`: AHL launch resize + probe uncancelled `Handler` |
| `savedstate` | 16 | DIFF (25) | **MATCH (16)** | **MATCH (16)** | No `--size`: AHL launch resize + probe uncancelled `Handler` |
| `config-default` | 44 | DIFF (53) | DIFF (45, +1) | DIFF (54) | Sway: AHL launch bar trim; Android: desktop/Sway mismatch |
| `config-flag-orientation` | 44 | DIFF (53) | DIFF (45, +1) | DIFF (54) | Same as `config-default` |
| `config-flag-screensize` | 44 | DIFF (53) | DIFF (45, +1) | DIFF (54) | Same as `config-default` |
| `config-flag-smallest` | 44 | DIFF (53) | DIFF (45, +1) | DIFF (54) | Same as `config-default` |
| `config-flag-orient-size` | 28 | DIFF (37) | DIFF (29, +1) | DIFF (46) | Same as `config-default` |
| `config-flag-orient-size-smallest` | 12 | DIFF (21) | DIFF (13, +1) | DIFF (30) | Same as `config-default` |
| `config-flag-screenlayout` | 12 | DIFF (13) | DIFF (13, +1) | DIFF (14) | Same as `config-default` |
| `config-handled` | 12 | DIFF (21) | DIFF (13, +1) | DIFF (30) | Same as `config-default` |
| `config-density` | 26 | DIFF (36) | DIFF (28, +2) | DIFF (27, +1) | Launch bar trim + 13 px bar height shift on scale change |
| `config-density-handled` | 18 | DIFF (29) | DIFF (20, +2) | DIFF (19, +1) | Launch bar trim + 13 px bar height shift on scale change |
| `config-fragments` | 83 | DIFF (111) | DIFF (84, +1) | DIFF (112) | Sway: launch bar trim; Android: desktop/Sway mismatch |
| `config-dialogs` | 64 | DIFF (86) | DIFF (65, +1) | DIFF (87) | Sway: launch bar trim; Android: desktop/Sway mismatch |
| `config-alertdialog` | 30 | DIFF (40) | DIFF (31, +1) | DIFF (31, +1) | Launch bar trim |
| `bgfg-home` | 9 | DIFF (11) | FAIL (3/9) | DIFF (9, 1 line) | Sway: AHL/desktop (`hasFocus` only); Android: `onCreate` vs `onRestart` |
| `bgfg-screenoff` | 11 | FAIL (11, trunc) | FAIL (3/11) | DIFF (11, order) | Sway: desktop/AHL (no `LockedHint`/sleep); Android: `SCREEN_ON` order |

## Attribution of every difference

1. **AHL cold-start launch resize (without `--size`) — AHL:**
   First launch opens apps in a default `550x1080` (`220x432 dp`, `sw<360`) freeform window; ~120–150 ms later Sway tiles the window to `1080x2333` (`432x933 dp`, `sw>=400`), forcing an extra recreate (`gen=1 -> gen=2`) in every scenario (except `config-flag-screenlayout`, which handles `screenLayout` and got an extra `onConfigurationChanged`).
2. **Uncancelled `Handler.postDelayed` after recreate — Probe:**
   Exposed by the launch resize above: `ref.lifecycle`, `ref.savedstate`, and `ref.results` do not remove delayed callbacks in `onDestroy()`, so the destroyed first instance still fires `startActivity(B)` / `finish()` / `setResult()` later. With `--size 1080x2333`, all four core probes match Android 35 identically.
3. **Initial 67 px window-bar trim (`1080x2400 -> 1080x2333`) — AHL:**
   Even with `--size 1080x2333`, AHL initially creates the activity at `1080x2400` (`hDp=960`) and ~145 ms later trims 67 px (~27 dp) for its window bar to `1080x2333` (`hDp=933`), emitting one extra `onConfigurationChanged gen=1` (`sizeChanged=true dpiChanged=false dmMatch=true`). Every subsequent callback in all 11 non-density `config-*` scenarios matches Android 35 identically (including `configChanges` matrix, `A -> F -> RF` fragment order, retained `mem=42`, `DialogFragment` state restoration, and plain `AlertDialog` dismissal).
4. **13 px window-bar height shift on Sway scale change (`config-density*`) — AHL:**
   Changing Sway `scale 2.0 -> 2.5` (`320 dpi -> 400 dpi`) shifts the 27 dp window-bar height between 54 px and 67 px (`dm` `1080x2333 <-> 1080x2346`), emitting one extra `onConfigurationChanged` (`sizeChanged=true dpiChanged=false`).
5. **Intermediate `1080x1080` square bounds in `--driver android` — Desktop/AHL mismatch:**
   Running `cmd settings put system user_rotation 1` and `cmd window size 900x1600` while Sway stays fixed at `1080x2400` causes AHL to clamp intermediate bounds to a `1080x1080` square (`aspect=square`). Driving Sway (`--driver sway`) gives exact `port -> land -> small land -> land -> port` transitions matching Android 35.
6. **`bgfg-home` under `--driver sway` — AHL + Desktop (Sway):**
   `swaymsg workspace 2` -> `workspace 1` delivers `onWindowFocusChanged hasFocus=false/true`, but AHL fires no `onPause`/`onStop`/`onSaveInstanceState`/`onRestart`.
7. **`bgfg-screenoff` under `--driver sway` — Desktop/AHL:**
   `swaymsg output HEADLESS-1 power off/on` delivers zero callbacks (not even `onWindowFocusChanged`), and `isInteractive()` stays `true`. Headless Sway does not emit logind `LockedHint` or call into AHL's sleep path.
8. **`bgfg-home` under `--driver android` — AHL (or Android 16 task reuse):**
   `KEYCODE_HOME` properly fired `onPause/onStop/onSaveInstanceState`. Re-launching with `cmd activity start-activity -W -n ref.bgfg/.MainActivity --es scenario bgfg-home` produced `B:onCreate saved=false` instead of `B:onRestart` (re-launched instead of resuming the stopped task).
9. **`bgfg-screenoff` under `--driver android` — Android 16 vs Android 35 timing:**
   `KEYCODE_SLEEP`/`KEYCODE_WAKEUP` fired all 11 events with `interactive=false/true` and both broadcasts; `B:broadcast SCREEN_ON` arrived immediately before `B:onRestart` instead of after `B:onResume`.

## Not tested

- Physical phone hardware, Hyprland/KWin/GNOME desktops, or logind `LockedHint`
- App-level `PersistableBundle`, multi-window/split-screen, or AndroidX `Fragment`/`DialogFragment`
- `on-ahl.sh` against Android 36 emulator (baseline `expected/*.txt` is Android 35)
- Fixing the probe APKs' uncancelled `Handler`s (left untouched to preserve baseline parity)
