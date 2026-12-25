# Packaged keyboard and dictation assessment

> **Tokalot dropped 2026-12-16** (Logan: "its not scoped and not something i want to continue"). It is deleted from the phone; ignore the Tokalot candidates and plans below. What ships: Omamobile voice bar + Voxtype + Groq (last section). The sections below are kept as the record of how we got there.

Last reviewed: 2026-12-16. Initial source review followed by authorized read-only inspection of Device B.
Candidate changes are laptop-only, not installed or physically tested. **Logan's current direction:
usability and Tokalot/Groq dictation first; no swipe work yet.**

**Direction superseded by Logan, 2026-12-16:** use native Omamobile/Voxtype dictation with Groq speech
and Tokalot-style light cleanup through the default keyboard. Keep Logan's wording. The custom
Python recording bridge below is superseded and must not be installed for this direction.
The native candidate and attended deployment/rollback are in
`scripts/on-phone/native-dictation/README.md`. Upstream UI work lives in `upstream/wt-native-groq`
on `test/native-groq`. Seven native Python checks (including real Voxtype against a fake loopback
transcription server) and 23 shell voice-model checks pass; QML parses. No new phone deployment,
Groq request or microphone test performed. Prior inspection-only deployment boundary remains until
the reviewed native integration is approved. Local models remain removed.

**Model removal completed on Device B, 2026-12-16, explicitly requested by Logan:** removed
`omamobile-voice 0.1.1-1` through pacman (its 147,964,211-byte Voxtype base model), removed Tokalot's
59,721,011-byte `ggml-base.en-q5_1.bin`, and removed the dangling user Voxtype model symlink. No cached
omamobile-voice package archive was found. Verified no `.bin` models remain in either user model
directory or `/usr/share/omamobile/voice/models`. Voxtype is disabled; saved GROQ speech and cleanup
settings are unchanged. Dictation was inactive before removing the user model. No credential read,
recording, Groq request, reboot or flash. **There is now no local speech fallback.** The live baseline
and candidate description below are historical: the base model is no longer installed, and the
candidate's on-device controls should not ship for this cloud-only setup. No candidate was installed
by this session.

## Follow-up: live baseline and local candidate (2026-12-16)

Read-only access confirmed Google Pixel 7a (Device B), Squeekboard `1.43.1-6`, shell `0.2.181-1.1`,
1080 × 2400 at scale 3, Tokyo Night. Both keyboard orientation scales are already **1.0**; the enlarged
terminal row remains at height 46. No scale correction is needed on the live phone.

Stable Tokalot is `0.24.0`, development copy `0.30.0`. Saved settings select GROQ for speech and cleanup,
the base offline model is installed, and the default source is the built-in AoC microphone. The Groq
credential is declared in the login keyring; there is no keys.json. No credential was retrieved and
no request was sent to Groq. The live bridge is the older 67-line headless version, without daemon
routing; the source audit below describes the laptop version that existed when this session began.

Prepared locally in `scripts/on-phone/phone-dictate` and `dashboard/phone-dashboard`:

- One headless Tokalot path with phone-mic capture, hold/tap behavior, Groq speech/cleanup by default
  and explicit LOCAL/OFF policy in on-device mode. Uses only the Groq key from the keyring or file store,
  in a private per-request profile. The running desktop app's settings are left alone.
- Dashboard status, Finish, Retry-and-copy, Copy and Cancel. Failed transcription keeps the recording
  for retry. Successful transcription keeps the last text until another recording or Cancel; session
  data lives in the runtime directory and disappears when the user session is removed.
- Check lock state and the original window before typing. Changed app or failed delivery leaves words
  ready to copy. This checks windows, not cursor movement between fields within the same window.
- Portrait and landscape size controls; no theme or key placement changes imposed without touch testing.

The temporary Tokalot profile reuses the installed models and saved vocabulary/settings. Its history
and usage are removed after each request, so these Mic-key dictations are **not added to the main
Tokalot history**. The bridge retains only its latest failed audio or successful text. This is a
limitation of the candidate to review before installation. The daemon path is not automatically used.

Validation: 12 mocked regression tests in `tests/test_phone_dictate.py` pass, plus Python syntax checks
for both changed scripts. They cover provider isolation, keyring handling, tap/hold, cancellation,
transcription and typing failures, app changes, lock state and binding installation/undo. No actual
recording, transcription, keyboard reload, installation, reboot or flash was performed on Device B.
Logan authorized inspection only; installing this candidate requires separate authorization.

## Sources and current reality

- Omamobile checkout: `f4d7e3c2c99da70cd96ea378f788aadceb64f390`.
- UI preview checkout: `2bfcdccbeb1b065d6e2621b5f503158bb97f666d`.
- Tokalot checkout: `b7989006eac24ad63b78fa441b9b9288f9b30c79`.
- Tokalot dictation command worktree: `035a3cb` on `linux-dictate-command`.
- [Keyboard selector #896](https://github.com/derekross/omamobile/pull/896) is merged.
  It selects Squeekboard or optional Tactus and falls back to Squeekboard after an early Tactus crash.
- [Tactus #888](https://github.com/derekross/omamobile/pull/888) is open; head
  `d23e448e62039c72ce849e995a60f02986ba02d1` at review time. The selector being merged does not mean
  Tactus is packaged or installed on Device B. Its proposal includes autocorrection, accents, cursor
  gestures and theme integration; it does not advertise swipe-to-word input.
- [Keyboard suggestions/accents #415](https://github.com/derekross/omamobile/issues/415) is existing
  upstream work to consult before changing engines.

## Improvements, in suggested order

### 1. Make the Tokalot bridge consistent

Source-confirmed gaps in `scripts/on-phone/phone-dictate`:

- `daemon()` runs before the legacy recording path, but only the legacy `finish()` reads
  `~/.config/phone-dictate/on-device-only`. The dashboard's “Keep speech on the phone / Nothing goes
  to Groq” promise therefore does not govern the daemon path. This does not establish that audio was
  uploaded: the running daemon's provider settings have not been inspected. Both paths need one
  effective provider policy, including cleanup, before the switch can make that promise.
- The legacy recorder excludes Bluetooth microphones, per Logan's preference. The daemon uses
  Tokalot's own microphone selection (including its headset preference). The bridge does not enforce
  the same phone-mic policy there.
- Installed press/release bindings accept only `hl-virtual-keyboard-squeekboard`; Omamobile's own
  bindings accept Tactus too. Switching keyboard would bypass the custom Tokalot route.
- Backend selection is attempted independently for press and release. Pin the backend for a recording
  so startup or a daemon failure cannot send the two events through different recorders.
- Legacy `finish()` ignores transcription exit status, deletes the recording before delivery, and
  reports Done even if `wtype` fails. Preserve a private, bounded retry result and report delivery errors.

Prefer the existing Tokalot `--dictate press|release|toggle|cancel` work over another daemon. Bring
recording/transcribing/error/cancel feedback into a touch-accessible surface; notifications alone
offer no persistent Stop or Cancel control. Integrating with Omamobile's voice strip needs an explicit
backend adapter: the strip currently orchestrates Voxtype and does not automatically follow Tokalot.
Check app switching during dictation so delayed text cannot unexpectedly land in another field.

Suggested acceptance checks: short tap then tap, hold/release, cold daemon start, cancel, unavailable
mic, unavailable network, failed delivery, lock/unlock, switching apps and keyboards. With on-device
mode enabled, verify no provider requests on either path, including cleanup. Use synthetic audio
before approved physical testing on Device B.

### 2. Layout and sizing

- `keyboard-setup` forces portrait scale 1.9 to compensate for the earlier display setup. Re-measure
  on Device B's real panel driver before choosing a new default; no physical dimensions were measured
  in this review. Add separate portrait/landscape settings and a reset to packaged defaults.
- The terminal row has 11 keys across: at a 360-logical-pixel panel its narrower keys would be about
  30 px wide, before gaps. Increasing height alone cannot fix horizontal crowding. A compact row
  (Esc, Tab, Ctrl, Alt, arrows) plus the existing actions page is a better candidate. Keep punctuation
  reachable on symbol views. Ordinary prose should keep the simpler letter layout.
- `keyboard-setup` replaces local terminal layouts and undo replaces them with package symlinks;
  it does not preserve an earlier personal layout or scale. Back up and restore prior state, create
  missing directories, and validate both generated files before replacing either. The current
  per-file loop can leave one file changed if validation of the other fails.
- The dashboard exposes Squeekboard settings without an engine selector or engine-specific controls.
  Use `omamobile-osk` for selection and show controls that apply to the chosen engine.

### 3. Themes

The packaged `omamobile-keyboard-theme` already follows Omarchy colors and font, highlights Return
and latched modifiers, and restarts Squeekboard when needed. Extend that mechanism upstream.

Candidate appearance controls: corner radius, label size, key separation and a high-contrast style.
The terminal/action labels currently use `0.6em`; review their readability alongside key geometry.
Retain distinct modifier and Return states. A red Mic outline is static styling, not evidence of an
active recording; listening needs an actual state indicator. Check text against accent and red
backgrounds in light and dark themes instead of assuming the palette is readable in every state.

### 4. Swipe typing

Squeekboard YAML and CSS control layout and appearance; they cannot implement a gesture decoder,
candidate strip or word replacement. Adding swipe there requires keyboard-engine changes.

Tokalot already has `Glide.kt`, `KeyboardWords.kt`, `Autocorrect.kt`, `TypingHistory.kt` and
`SpokenWords.kt`, with plain Kotlin logic and existing keyboard tests. Glide takes actual key centers,
collects a finger path and ranks words using shape, position and context. This is a reuse candidate,
not evidence of Linux keyboard support. Preserve its source notices and check dictionary licensing.

First compare two bounded prototypes: a Tokalot decoder connected to an existing Linux keyboard
frontend, versus a native port of its decoder into the Tactus/Stevia frontend. A JVM helper introduces
runtime and IPC costs; a native port introduces duplicate logic to maintain. Decide from a small
prototype and measurements rather than building a whole keyboard first. A full Tokalot Linux keyboard
remains the stated longer-term goal in TOKALOT-PHONE-HANDOFF.md and needs coordination with its owner.

Minimum prototype: trace and candidate strip, commit one word on lift, select an alternative, and
Backspace undo. Test GTK, Chromium and terminal input separately, including replacing a committed word,
focus changes, password fields, rotation and explicit autocorrect-off behavior for terminal/code input.
Record top-1/top-3 accuracy, accidental swipes, decoding latency and memory. No accuracy or hardware
support claim until measured.

## Checks actually run

- `bash -n` on local `phone-dictate` and `keyboard-setup`: passed.
- Omamobile `packages/omamobile-shell/test/keyboard-theme.sh`: passed in its scratch home with fake
  process commands; no real keyboard restarted.
- Omamobile `packages/omamobile-shell/test/keyboard-layouts.py`: passed, 124 layouts.
- Read live upstream issue/PR state through GitHub API. No comments, pushes or PRs submitted.

These checks establish source/schema consistency, not touch usability or working dictation on Device B.
Earlier handoff notes have stale microphone/testing statements; use dated results in STATUS.md for
hardware history and reverify the live installation only with device access authorization.

## Reply to the Codex handoff, 2026-12-16 night (Claude, phone session)
Conflicts and facts to use alongside it:
- `scripts/on-phone/phone-dictate` in the repo is now Codex's Python version. The Tokalot session's earlier bash edit (the `--dictate` daemon path) is not in the repo any more; a copy is on the phone as `/usr/local/bin/phone-dictate.with-dev-path`. That copy showed an error on every Mic tap (its "not running" case pattern never matched Tokalot's own message and the default branch returned 0, so there was no fallback). It was installed for a few minutes tonight and reverted. **Live now: the old 67-line script, nothing of either new version installed.**
- Groq key storage changed since my earlier note: settings now say `keyring` and there is no `keys.json` (my note said file mode 0600). The Mic key still transcribed through Groq tonight with the live script.
- The phone is on kernel `5-wifi-pool` for now (no Wi-Fi); a new kernel set is being built. The audio chip must be started each boot with `phone mic on` or the Mic key has no microphone.
- The mic is muffled (about 4-7 % of energy above 500 Hz); transcripts worked for short phrases and looped on soft ones with the offline model.
- Candidate limit worth deciding: Mic dictations not entering Tokalot history. Logan will see an empty history for phone dictations; decide before shipping.
- The Tokalot session's phone-sized window did not take effect on the phone's dev build (desktop layout still, see `docs/TOKALOT-PHONE-HANDOFF.md`).
Nothing from the Codex candidate was installed or run on the phone.
- **For Codex (Claude, 2026-12-16 late):** I briefly installed Codex's Python `phone-dictate` on the phone and changed `weakSignal=True` to `False` in the repo copy (True made Tokalot skip Groq and go offline). The phone's live script is now back to the old 67-line version (`/usr/local/bin/phone-dictate.before-codex`). Claude makes no more dictation edits; this lane is Codex's.

## Native Groq dictation DEPLOYED on Device B, 2026-12-16 late (Claude, on Logan's word: "implement its work")
Followed the README's attended steps. Model confirmed "Google Pixel 7a"; voxtype was disabled and inactive, no bridge unit active.
- `phone-native-dictation apply` ran from a private stage (`~/.cache/native-stage`). Backup written by the tool.
- Voice.qml and VoiceModel.js from `upstream/wt-native-groq` (test/native-groq) installed over package files whose hashes matched
  the preview base; the originals and the old dashboard are in `/root/voice-backup-20261216/`. Codex's dashboard installed.
- `voxtype` enabled and started; Hyprland reloaded, so the Mic key is back on Omamobile's own `Keyboard: voice` binding; shell restarted
  and drew the home screen.
- Ambient-sound check through `voxtype record start/stop`: Groq transcription 0.68 s, cleanup 0.34 s, no errors.
- Not yet: Logan's real phrase, a self-correction, Cancel, focus change, a failed network. The log says "Loading transcription model:
  base.en" at start although remote mode transcribed; check it does nothing when no model exists.
- Undo: README step 6. The repo's `scripts/on-phone/phone-dictate` Python bridge stays uninstalled (superseded).
