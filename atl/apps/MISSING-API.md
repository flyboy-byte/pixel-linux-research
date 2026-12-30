atl=5489242+changes series-tree=ffdee5652 image=atl-test-gem-api@1e583b3ac1e6 arch=amd64 where=container checks-on date=2026-12-30

# Missing API 29 Additions (Round 4)

One commit (`ad28d87`) in the private source copy on top of `5516931`, exported as [0001-api-impl-add-API-29-classes-and-methods-blocking-9-p.patch](0001-api-impl-add-API-29-classes-and-methods-blocking-9-p.patch).
Built into `atl-test-gem-api@1e583b3ac1e6` (`PATCHED_IMAGE=atl-test-gem-api ./rebuild-patched.sh`, checks on, `amd64` container, `JOBS=1`).

## What was added

Primary 9 APIs from `atl/apps/FINDINGS.md`:
- `android.media.AudioTrack`: implements `AudioRouting`; stores `OnRoutingChangedListener` entries under a lock, returns `false` from `setPreferredDevice` and `null` from `getPreferredDevice` / `getRoutedDevice` (no per-device routing backend).
- `android.hardware.biometrics.BiometricManager` (Apache-2.0 header): constants + `canAuthenticate()` / `canAuthenticate(int)` returning `BIOMETRIC_ERROR_NO_HARDWARE` (12), matching `BiometricPrompt`. Registered `Context.BIOMETRIC_SERVICE` in `Context` / `ContextImpl`.
- `android.content.UriPermission` (Apache-2.0 header): `Parcelable` with `INVALID_TIME`, `getUri`, `isReadPermission`, `isWritePermission`, `getPersistedTime`, `CREATOR`. Added `Intent.FLAG_GRANT_*_URI_PERMISSION`, typed `ContentResolver.getPersistedUriPermissions()`, and added `getOutgoingPersistedUriPermissions()`.
- `android.service.wallpaper.WallpaperService` (Apache-2.0 header): `SERVICE_INTERFACE`, `SERVICE_META_DATA`, `Engine`, `onBind` returning `null` (no live wallpaper host). Added `Context.WALLPAPER_SERVICE`.
- `android.content.RestrictionsManager`: standard constants, `hasRestrictionsProvider()` returning `false`, `getApplicationRestrictions()` returning an empty `Bundle`. Registered `Context.RESTRICTIONS_SERVICE` in `Context` / `ContextImpl`.
- `android.widget.PopupMenu.getDragToOpenListener()`: returns a non-consuming `View.OnTouchListener` (`onTouch` returns `false`).
- `android.widget.Toolbar.setContentInsetStartWithNavigation(int)` / `getContentInsetStartWithNavigation()`: wired to the existing `insetWithNavigation` field and `requestLayout()`.
- `android.database.sqlite.SQLiteQueryBuilder.update(SQLiteDatabase, ContentValues, String, String[])`: builds the combined `WHERE` clause, validates SQL when `mStrict` is set, and delegates to `db.update(...)`.
- `android.view.Window.setColorMode(int)` / `getColorMode()`: returns `ActivityInfo.COLOR_MODE_DEFAULT` (no wide gamut/HDR backend). Added `ActivityInfo.COLOR_MODE_*` constants.

Follow-up blockers uncovered while re-running the 9 apps (included in the same commit):
- `android.graphics.drawable.AnimatedStateListDrawable` (Apache-2.0 header, Aegis): extends `StateListDrawable`; skips transition animations.
- `android.view.ViewGroup.setLayoutAnimation` / `getLayoutAnimation` (Aegis): stores the controller field.
- `android.graphics.Bitmap.getColorSpace` and `android.graphics.ColorSpace.isWideGamut` (Fossify Gallery): stores optional `ColorSpace`, defaults to `SRGB`, reports `isWideGamut() == false`.
- `android.location.LocationProvider` (Apache-2.0 header) and `android.location.LocationManager.getProvider(String)` (OpenTracks): returns `null` when no provider is registered.
- `android.util.LogPrinter` (Apache-2.0 header, OpenTracks): delegates `println` to `Log.println`.

## Reproducer result

```bash
IMAGE=atl-test-gem-api OUT=~/.cache/atl-gem/repro-run ./atl/apps/repro-audio-routing/run.sh
```

Observed on `atl-test-gem-api@29a4d579453f`: `I/AudioRoutingRepro: PASS: AudioTrack.addOnRoutingChangedListener succeeded` (`RESULT: PASS`, exit 0).

## Per-app results

All app runs used `IMAGE=atl-test-gem-api`, `JOBS=1`, `SCREEN=540x1100` (KeePassDX also `SCREEN=1080x1100`), synthetic media only, no real accounts.

| App (`panel.tsv` job) | Before (`atl-test-lc`) | After (`atl-test-gem-api`) | What is left |
|---|---|---|---|
| **Fossify Music Player** (`a song plays`) | Crash on `AudioTrack.addOnRoutingChangedListener` | **Plays audio**: mini-player shows `Test Tone • Synth`; `sound.wav` 3.6 MB, `mean_volume: -25.3 dB`, `max_volume: -18.5 dB`, no `NoSuchMethodError` | Glide album-cover `FileNotFoundException` warnings (synthetic MP3 has no embedded cover). |
| **AntennaPod** (`a podcast is added and an episode plays`) | Crash on `AudioTrack.addOnRoutingChangedListener` | **Plays live audio**: subscribed to `Up First from NPR`, tapped visible `Stream` button; `sound.wav` 8.5 MB, `mean_volume: -29.9 dB`, `max_volume: -3.9 dB`, `up` | `WindowInsetsCompat` `getViewRootImpl` warning and Glide resource warnings; one blank grid slot on suggestions screen. |
| **Breezy Weather** (`weather for a typed place`) | Crash on `WallpaperService` after tapping `Save` | **PASS**: searched `London`, saved `London, UK`, tapped `London`; loaded live weather (`Partly cloudy`, `46°F`, `Daily forecast`, `Hourly forecast`), zero errors | Large temperature digits (`46`) clip vertically between `Partly cloudy` and `Feels like 39°`. |
| **Fossify Gallery** (`a picture opens and zooms`) | Crash on `Window.setColorMode` | **Opens image**: cleared `Window.setColorMode`, then `Bitmap.getColorSpace`, then `ColorSpace.isWideGamut`; opened `test-image.png` cleanly, zero errors | Pinch-zoom gesture not tested. |
| **OpenTracks** (`the list opens and a track can be started`) | Crash on `SQLiteQueryBuilder.update` | **PASS (recording starts)**: cleared `SQLiteQueryBuilder.update`, then `LocationManager.getProvider`, then `LogPrinter`; tapped `Record`, reached recording screen (`Total time: 00:04`, `GPS disabled: OpenTracks is recording without GPS data.`, `Stop` visible), zero errors | `TextToSpeech` socket warning (no `speech-dispatcher`); real GPS not tested. |
| **Aegis** (`a vault with one code by hand`) | Crash on `BiometricManager` | **Reaches vault UI**: cleared `BiometricManager`, then `AnimatedStateListDrawable`, then `ViewGroup.setLayoutAnimation`; completed onboarding (`None`) to `No entries found` + `Add new entry`, zero errors | Adding one TOTP code by hand and restart persistence not yet exercised. |
| **KeePassDX** (`a password file is made and opened`) | Crash on `UriPermission` (after `SCREEN=1080x1100` workaround) | **No crash; stuck on spinner**: cleared `UriPermission`; entered `testpass` twice, reached `GroupActivity` (`Navigation drawer open`, `Lock`), still showing `loading` spinner after 15 s wait, zero exceptions logged | Investigate why `GroupActivity` remains on the `loading` spinner; native GTK save dialog clip at `540x1100` remains. |
| **Mastodon** (`shows a server's public page without an account`) | Crash on `PopupMenu.getDragToOpenListener` (`Pick another server`) and `Toolbar.setContentInsetStartWithNavigation` (`Log in`) | **Offline screens pass; online TLS blocked**: with `NET=none`, both `Pick another server` (`Any language`, `General`, etc.) and `Log in` (`Welcome back`, `Server URL`, `Next`) open cleanly with zero errors. With `NET=bridge`, exits 10 at 2 s in `OkHttp Dispatcher` on `NoSuchMethodError: javax.net.ssl.SSLParameters.setApplicationProtocols([Ljava/lang/String;)V` (`core-oj-hostdex.jar`). | Needs `javax.net.ssl.SSLParameters.setApplicationProtocols` in `core-oj-hostdex.jar` (outside `api-impl.jar`). |
| **Element** (`sign-in page opens and lists a server's ways to sign in`) | Crash on startup (`RestrictionsManager.getApplicationRestrictions`) | **No crash; SSL Error**: boots to welcome screen (`Sign In`, `Create account`), opens `Select your server` (`https://matrix.org/`). Tapping `Next` with `NET=bridge` shows `SSL Error.` (no missing API logged). | Investigate TLS/`SSL Error.` against `matrix.org` (likely related to `core-oj` / wolfSSL TLS stack). |

## Not verified

- No physical Pixel 7a (`arm64-v8a`) runs; all results are `amd64` container only.
- `atl/baseline.sh` was not run against `atl-test-gem-api`.
- Restart persistence was not tested for any of the 9 apps.
- Fossify Gallery pinch-zoom and Aegis manual code entry were not tested.
- `repro-audio-routing` was run on the first `atl-test-gem-api` build (`29a4d579453f`), not re-run after the 3rd rebuild (`1e583b3ac1e6`, which only added `AnimatedStateListDrawable`, `ViewGroup.setLayoutAnimation`, `Bitmap.getColorSpace`, `ColorSpace.isWideGamut`, `LocationProvider`/`LocationManager.getProvider`, and `LogPrinter`).

**2026-12-30, later:** the Mastodon TLS blocker is from the test image's older art. On the from-source runtime (`TEST_BASE=atl-test-repro PATCHED_IMAGE=atl-test-phone ./rebuild-patched.sh`), which the 7a runs, the server list loads online. Test there.
