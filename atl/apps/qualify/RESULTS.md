# Nine apps on the laptop, 2026-12-30

`python3 atl/apps/qualify/qualify.py [app...]` runs each app twice on the same data (job, window narrowed in the middle, close, open again)
and writes `matrix.md` with a picture and a log for every checked cell, under `~/.cache/atl-gem/qualify`. One script per app is in `apps/`.

Image for every row: `atl-test-phone@cf235c80fb51`, amd64 container, checks on, scripts on ATL tree `699bdf9`.

The full run was stopped after Gallery (ATL work paused). **Not reached in it:** KeePassDX, Mastodon, Music Player and OpenTracks.
Their rows are from single runs earlier the same day on the same image, while the scripts were still being written.

| app | run | primary | saved | reopen | width |
|---|---|---|---|---|---|
| Aegis | full | pass | pass | pass | pass |
| AntennaPod | full | pass | pass | pass | pass |
| Breezy Weather | full | pass | pass | pass | pass |
| Element | full | FAIL | not checked | not checked | not checked |
| Fossify Gallery | full | not checked | pass | pass, after a crash | FAIL |
| KeePassDX | single | FAIL | pass | FAIL | not checked |
| Mastodon | single | pass | not checked | not checked | pass |
| Fossify Music Player | single | pass | pass | pass | pass |
| OpenTracks | single | pass | pass | pass | pass |

## Failures and first cause seen
- **Gallery:** narrowing the window with a picture open aborts ATL. `TextureView.getSurfaceTexture()` is missing
  (called from `GifTextureView.onDetachedFromWindow`), and the JNI caller goes on with the exception pending. The picture opens;
  a double tap from the virtual mouse changed nothing, so zoom is not checked.
- **KeePassDX:** the vault file is made and the password accepted, then the vault view spins for good, both after making it and
  after unlocking it again. Nothing is logged; cause not established.
- **Element:** "SSL Error." for `https://matrix.org/`, so no sign-in methods. The app logs no detail; cause not established.
  Mastodon's HTTPS works in the same image.

## Seen in earlier runs, not in the passing ones
- Music Player: abort with `View.onDetachedFromWindow()` called on a null object (native stack: `root_changed_cb`, `WrapperWidget.c`), and
  once a missing `AudioEffect.release()` in `PlaybackService.onDestroy`. So its row is not proof it is stable.
- KeePassDX: when saving failed, showing the error crashed on a missing `AccessibilityManager.getRecommendedTimeoutMillis(int, int)`.

## Not verified
The phone and arm64; repeat runs (one pass per row); zoom; rotation (the width change is the window shrinking by 140 px, KeePassDX from
1080 to 540); GPS (OpenTracks records without it). AntennaPod, Breezy Weather, Element and Mastodon depend on live services.
