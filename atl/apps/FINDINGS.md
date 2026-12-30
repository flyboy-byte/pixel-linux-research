atl=90cdcbe series-tree=5b842f9ad image=atl-test-lc@a791cbfc7921 arch=amd64 where=container checks-on date=2026-12-30

# Panel App Workflow Audit (Round 3, 14 Unmet Apps)

All runs used `IMAGE=atl-test-lc`, `JOBS=1`, `SCREEN=540x1100` (plus `SCREEN=1080x1100` to bypass KeePassDX's clipped GTK save dialog), synthetic media only, and no real accounts. Screenshots and raw logs are intentionally excluded from git.

## Per-app results

| # | App (package) | `panel.tsv` job | Outcome | Step reached / failure evidence |
|---|---|---|---|---|
| 1 | K-9 Mail (`com.fsck.k9`) | account set-up reaches the server check | **PASS (job met)** | Typed synthetic `test@example.invalid`, tapped `Next`, reached server check (`Configuration not found / Configure manually`). Stopped there (no real account). Minor visual flaw: strikethrough line over `Email address` label. |
| 2 | Fossify Music Player (`org.fossify.musicplayer`) | a song plays | **FAIL (crash)** | Found synthetic `Test Tone` (`00:10`). Tapping it crashes `ExoPlayer:Playback` (`System.exit(10)`): `NoSuchMethodError: android.media.AudioTrack.addOnRoutingChangedListener(AudioRouting.OnRoutingChangedListener, Handler)V`. Also logged `Unresolved exception class ... android.media.MediaCodec$CryptoException`. |
| 3 | AntennaPod (`de.danoeh.antennapod`) | a podcast is added and an episode plays | **FAIL (crash)** | Loaded live suggestions and covers (one blank grid slot), subscribed to `Up First from NPR`, opened episode, tapped `Stream`. Crashes `ExoPlayer:Playback` (`System.exit(10)`) with the exact same `NoSuchMethodError: android.media.AudioTrack.addOnRoutingChangedListener(AudioRouting.OnRoutingChangedListener, Handler)V` (`AudioTrackAudioOutput$OnRoutingChangedListenerApi24.<init>`). |
| 4 | Aegis (`com.beemdevelopment.aegis`) | a vault with one code by hand | **FAIL (crash)** | Welcome screen renders. Tapping Next (`SecurityPickerSlide.onCreateView`) aborts with `NoClassDefFoundError: android.hardware.biometrics.BiometricManager` followed by `JNI GetObjectClass called with pending exception`. |
| 5 | KeePassDX (`com.kunzisoft.keepass.libre`) | a password file is made and opened | **FAIL (crash + dialog clip)** | On `540x1100`, native GTK save dialog clips `Save` off-screen (`Return` did not confirm). With `SCREEN=1080x1100`, `Save` is reachable and `Assign a master key` opens (`Entropy` overlaps eye icon). After entering `testpass` twice and tapping `OK`, `DatabaseTaskNotificationService` (`UriUtil.persistUriPermission`) aborts with `NoClassDefFoundError: android.content.UriPermission` + `JNI CallVoidMethod called with pending exception`. |
| 6 | Fossify Gallery (`org.fossify.gallery`) | a picture opens and zooms | **FAIL (crash)** | Opens `Pictures` and shows synthetic PNG thumbnail. Tapping the thumbnail (`PhotoFragment.onResume` -> `ColorModeHelper.resetColorMode`) aborts with `NoSuchMethodError: android.view.Window.setColorMode(I)V` + `JNI GetMethodID called with pending exception`. |
| 7 | OpenTracks (`de.dennisguse.opentracks`) | the list opens and a track can be started | **FAIL (crash)** | Advances onboarding to track list (toast notes location + nearby devices permissions required). Tapping `Record` (`TrackRecordingService.startNewTrack` -> `CustomContentProvider.update`) aborts with `NoSuchMethodError: android.database.sqlite.SQLiteQueryBuilder.update(SQLiteDatabase, ContentValues, String, String[])I` + `JNI GetObjectClass called with pending exception`. |
| 8 | Mastodon (`org.joinmastodon.android`) | shows a server's public page without an account | **FAIL (crash)** | Welcome screen renders. Tapping `Pick another server` aborts with `NoSuchMethodError: android.widget.PopupMenu.getDragToOpenListener()Landroid/view/View$OnTouchListener;` + `JNI CallStaticVoidMethod called with pending exception`. Tapping `Log in` aborts with `NoSuchMethodError: android.widget.Toolbar.setContentInsetStartWithNavigation(I)V` + same JNI abort. |
| 9 | Breezy Weather (`org.breezyweather`) | weather for a typed place | **FAIL (crash)** | Typed `London`, pressed Return, live Open-Meteo/GeoNames results loaded, tapped `London, UK`, opened `Weather sources` sheet, tapped `Save`. Crashes (`System.exit(10)`) with `NoClassDefFoundError: org.breezyweather.wallpaper.Hilt_MaterialLiveWallpaperService` (DEX confirms superclass is `android.service.wallpaper.WallpaperService`). |
| 10 | Element (`im.vector.app`) | sign-in page opens and lists a server's ways to sign in | **FAIL (crash)** | Crashes on startup in `VectorApplication.onCreate` -> `DefaultMdmService.getData`: `NoSuchMethodError: android.content.RestrictionsManager.getApplicationRestrictions()Landroid/os/Bundle;` + `JNI NewStringUTF called with pending exception`. |
| 11 | Fennec (`org.mozilla.fennec_fdroid`) | a web page loads | **FAIL (exit 10)** | Tested F-Droid `x86_64` build `1620110` (repo copy in `panel-apks` is `arm64-v8a`). Gecko loads in 109 ms, then logs `Could not find profile folder.` and `XRE_main returned 1`. Also throws `NullPointerException` in `DefaultDistributionProviderChecker.queryProvider(DistributionProviderChecker.kt:29)`. Exits status 10 at 25 s. |
| 12 | VLC (`org.videolan.vlc`) | a video plays | **FAIL (stuck)** | `Next` advances onboarding pages 1–3 to `Make yourself at home`, where both `DONE` and `SKIP` ignore taps (cannot reach media library or play synthetic `test-clip.mp4`). |
| 13 | Organic Maps (`app.organicmaps`) | a map is downloaded and moves | **FAIL (stuck)** | Logs `requestPermissions([ACCESS_COARSE_LOCATION, ACCESS_FINE_LOCATION]): [-1, -1]` and stays silently on `SplashActivity`. |
| 14 | KOReader (`org.koreader.launcher.fdroid`) | a book opens and turns a page | **NOT RUN (arch)** | F-Droid ships only `x86` (32-bit), `arm64-v8a`, and `armeabi-v7a`; no `x86_64` APK exists for the `amd64` container. |

## Ranked shared causes in ATL

1. **Missing Android API 29 classes/methods in `api-impl.jar` (no-placeholder build) — blocks 9 of 14 apps**
   - **Single highest-impact method (2 apps directly, plus all Media3/ExoPlayer apps):**
     `android.media.AudioTrack.addOnRoutingChangedListener(AudioRouting.OnRoutingChangedListener, Handler)`
     Blocks **Fossify Music Player** and **AntennaPod**. Patch `0102-Framework-what-apps-really-call-and-was-missing-writ.patch` added `android.media.AudioRouting` with `addOnRoutingChangedListener`, but `AudioTrack` does not implement `AudioRouting` or declare that method.
   - **Missing API 29 classes (`NoClassDefFoundError`, 3 apps):**
     - `android.hardware.biometrics.BiometricManager` (Aegis) — note patch `0102`/`0105` references `BiometricManager` in comments without adding the class.
     - `android.content.UriPermission` (KeePassDX) — note patch `0105` added `takePersistableUriPermission` without adding `UriPermission`.
     - `android.service.wallpaper.WallpaperService` (Breezy Weather, superclass of `Hilt_MaterialLiveWallpaperService`).
   - **Missing API 29 methods (`NoSuchMethodError`, 4 apps):**
     - `android.content.RestrictionsManager.getApplicationRestrictions()` (Element)
     - `android.widget.PopupMenu.getDragToOpenListener()` and `android.widget.Toolbar.setContentInsetStartWithNavigation(int)` (Mastodon)
     - `android.database.sqlite.SQLiteQueryBuilder.update(SQLiteDatabase, ContentValues, String, String[])` (OpenTracks)
     - `android.view.Window.setColorMode(int)` (Fossify Gallery)
   - **Amplifier (6 of the 9 crashes):** ATL's JNI call sites proceed with a pending Java exception after `NoSuchMethodError`/`NoClassDefFoundError`, turning recoverable/loggable Java errors into hard ART aborts (`JNI DETECTED ERROR IN APPLICATION: ... called with pending exception`).

2. **Distinct non-API-stub startup/UI blockers — 3 apps (1 app each)**
   - Fennec (`1620110` x86_64): Gecko profile folder missing (`XRE_main returned 1`) + `NullPointerException` in `DefaultDistributionProviderChecker.queryProvider`.
   - VLC: `OnboardingActivity` `DONE` and `SKIP` buttons ignore taps on the final page (cannot enter library).
   - Organic Maps: stays silently on `SplashActivity` after location permissions return `[-1, -1]`.

3. **Native GTK save dialog wider than phone viewport (`540x1100`) — 1 app (secondary blocker)**
   - KeePassDX: `Save` button clipped off-screen; `Return` did not confirm. Bypassed with `SCREEN=1080x1100`.

4. **Container architecture gap (not an ATL bug) — 1 app**
   - KOReader: no `x86_64` APK on F-Droid.

## Reproducer for top shared cause

`atl/apps/repro-audio-routing/` builds a 13 KB probe APK that creates an `AudioTrack` and calls `addOnRoutingChangedListener(listener, handler)` exactly as AndroidX Media3/ExoPlayer does.

Run:

```bash
IMAGE=atl-test-lc ./atl/apps/repro-audio-routing/run.sh
```

Observed on `atl-test-lc@a791cbfc7921`:
- `E/AudioRoutingRepro: FAIL: java.lang.NoSuchMethodError: No virtual method addOnRoutingChangedListener(Landroid/media/AudioRouting$OnRoutingChangedListener;Landroid/os/Handler;)V in class Landroid/media/AudioTrack; or its super classes`
- Script exits `1` (`RESULT: FAIL (reproduced)`).

## What was not verified

- No testing on the physical Pixel 7a (`arm64-v8a`), so `atl/apps/FINDINGS.md` reflects container `amd64` runs only.
- KOReader was not run (no `x86_64` build on F-Droid).
- K-9 Mail was stopped at the server check (`test@example.invalid`); no real email account or server was used.
- Restart persistence was not re-verified for the 9 crashing apps or VLC/Organic Maps because none completed a save step.
- Media playback quality/audio output was not verified because both Music Player and AntennaPod crashed inside `ExoPlayer:Playback` before audio output.
- No fixes were applied to `atl/patches/` (out of scope for this round).
