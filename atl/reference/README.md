# Android Behaviour Reference Probes

Small standalone test apps that record what real Android (API 35 x86_64 headless emulator, Pixel 6 profile) does for core activity behaviours and diff ATL (`atl-test-patched`) against those streams.

Complements `atl/probes/` without duplicating `fragments`, `services`, `system`, `awake`, or `turned`.

## Probes

| Scenario | Package / Activity | What it checks |
|---|---|---|
| `lifecycle` | `ref.lifecycle/.MainActivity` + `SecondActivity` | Two-activity launch/finish callback order (B waits 3000 ms so `A:onStop` + `A:onSaveInstanceState` settle), `changing`/`finishing` flags |
| `lifecycle-immediate` | `ref.lifecycle/.MainActivity` (`mode=immediate`) + `SecondActivity` | Two-activity flow where B calls `finish()` immediately inside `onResume()` (no `A:onStop` / `A:onRestart`) |
| `results` | `ref.results/.MainActivity` + `ResultActivity` | `startActivityForResult` / `onActivityResult` ordering and payloads (`RESULT_OK` + extras, `RESULT_CANCELED` + extra, finish without `setResult`, `RESULT_FIRST_USER + 7`) |
| `savedstate` | `ref.savedstate/.MainActivity` | `onSaveInstanceState` / `onRestoreInstanceState` / `onCreate(Bundle)` across `recreate()` (int, String, boolean, nested Bundle, `ArrayList<String>`, `EditText` view state by resource ID), plus verifying `onSaveInstanceState` is skipped on `finish()` |
| `config-default` | `ref.config/.DefaultActivity` | Rotation and display resize without `android:configChanges` (normalized `orient`, `aspect`, `gen`, `sizeChanged`) |
| `config-handled` | `ref.config/.HandledActivity` | Rotation and display resize with `orientation\|screenSize\|smallestScreenSize\|keyboardHidden` |
| `bgfg-home` | `ref.bgfg/.MainActivity` (`scenario=bgfg-home`) | Backgrounding/foregrounding via Home (or Sway workspace switch), `PowerManager.isInteractive()` |
| `bgfg-screenoff` | `ref.bgfg/.MainActivity` (`scenario=bgfg-screenoff`) | Screen off/on (`KEYCODE_SLEEP`/`KEYCODE_WAKEUP` or Sway `output power off/on`), `ACTION_SCREEN_OFF`/`ACTION_SCREEN_ON` broadcasts |

No binaries are committed: `build.sh` generates a 16x16 PNG icon at build time (ATL aborts without an icon) and signs with a gitignored throwaway `debug.keystore`.

## Build and Run

```bash
# Build all probe APKs (uses plain Android SDK tools, no Gradle)
./build.sh

# Fast check: run ATL and diff against committed expected/ streams
./compare.sh --vs-expected all

# Single scenario on both emulator (stopped first) and ATL, printing the diff
./compare.sh results

# Re-record expected/ from the headless Android 35 emulator
./compare.sh --record all

# Run only one side
./compare.sh --android-only lifecycle
./compare.sh --atl-only lifecycle
```

Environment overrides: `IMAGE` (default `atl-test-patched`), `ATL_ARGS` (default `--sdk-int=29`), `EMU_PORT` (default `5556`), `EMU_MEM` (default `2560`), `REF_TMP` (default `~/.cache/atl-gem`), `OUT_DIR` (keep run outputs instead of deleting on exit), `KEEP_AVD=1`.

The script never touches physical devices (`adb` is strictly pinned to `emulator-$EMU_PORT`) and never runs the emulator and Docker container at the same time.

## Recorded Diffs vs ATL (`--sdk-int=29`)

Expected files in `expected/*.txt` were recorded from a real headless Android 35 emulator (`system-images;android-35;default;x86_64`, Pixel 6, 2560 MB RAM, animations disabled).

### Verified on `atl-test-lc` (lifecycle probes only in this pass)

- **`lifecycle` (MATCH: 21 events):** Matches Android 35 identically (`2/2` stable runs on emulator).
- **`lifecycle-immediate` (DIFF: 17 vs 16 events):** Stable `3/3` runs on Android 35; `atl-test-lc` skips `B:onPause changing=false finishing=true` between `B:finish()` and `A:onResume`.

### Earlier baseline on `atl-test-patched`

- **`lifecycle` (DIFF: 17 vs 19 events, prior 900 ms build):** ATL stopped `A` before creating `B`, omitted `A:onRestart`, and called `B:onStop` before `A:onStart`/`A:onResume`.
- **`results` (DIFF: 67 vs 63 events):** ATL stopped `A` before `R:onCreate`, fired `A:onActivityResult` immediately inside `R:setResult()` (before `R:finish()`/`R:onPause`), omitted `A:onRestart`, and dropped `onActivityResult` when `R` finished without calling `setResult()` (request 103). The probe includes a 250 ms fallback in `onResume` (`A:missingActivityResult`) so request 104 still runs.
- **`savedstate` (DIFF: 16 vs 14 events):** ATL's `recreate()` set `changing=false finishing=true`, skipped `onSaveInstanceState`, dropped the `Bundle` (`saved=false`), and skipped `onRestoreInstanceState` (including `EditText` state). The probe guards against an infinite recreate loop via a static launch counter (`droppedState=true`).
- **`config-default` (DIFF: 21 vs 3 events) / `config-handled` (DIFF: 7 vs 3 events):** Verified via `swaymsg -t get_tree` that HEADLESS-1 resized `540x1100` -> `1100x540` -> `800x450` -> `540x1100`; ATL fired no `onConfigurationChanged` and no activity recreation.
- **`bgfg-home` (DIFF: 9 vs 3 events) / `bgfg-screenoff` (DIFF: 11 vs 3 events):** Verified via `swaymsg -t get_workspaces` / `get_outputs` that workspace 1 lost focus/visibility and output power toggled `false`/`true`; ATL fired no `onPause`, `onStop`, `onSaveInstanceState`, `onRestart`, `onWindowFocusChanged(false)`, `SCREEN_OFF`, or `SCREEN_ON`.

## Limits

- **API version mismatch:** Expected results are from Android 35 (API 35) while ATL defaults to `--sdk-int=29` (Android 10). Both are API 28+ (`onSaveInstanceState` after `onStop`).
- **Two-activity `lifecycle` stop timing:** The original 900 ms wait raced Android 35's `A:onStop` timing; raising the wait to 3000 ms made `A:onStop` -> `A:onSaveInstanceState` -> `A:onRestart` -> `A:onStart` deterministic (2/2 identical). `lifecycle-immediate` covers the no-stop case (3/3 identical).
- **`config-default` `wm size` override:** On the Pixel 6 API 35 emulator, rotation (`user_rotation 1` / `0`) recreated `DefaultActivity` (`gen=1 -> 2 -> 3`, `wDp/hDp` `411x818` <-> `818x411`), whereas `wm size 900x1600` (`529x343`, `smallestDp` `411 -> 343`) and `wm size reset` delivered `onConfigurationChanged` to `gen=2` without recreating.
- **Desktop vs Android lifecycle mapping:** Headless Sway workspace switching and `output power off/on` approximate Home and screen power-off; they do not replicate Android's full task manager or power manager.
- **Not tested:** Physical devices (Phone A / Phone B / Pixel 7a), multi-window/split-screen, process death under memory pressure, `PersistableBundle`, and `configChanges` flags beyond `orientation|screenSize|smallestScreenSize|keyboardHidden`.
- **Resource cost:** First cold boot of the API 35 emulator takes ~2 minutes with `-wipe-data`, caps RAM at 2560 MB, and stores temp files under `~/.cache/atl-gem/` (not `/tmp`, which is a small tmpfs on this laptop).
