# Native Groq dictation candidate

Status: prepared and checked on the laptop; **installed on Device B 2026-12-16 late** (see `docs/archive/KEYBOARD-ASSESSMENT.md`).
Logan selected light cleanup: keep his wording, slang and tone. Local speech models stay removed.

The path is Squeekboard's existing Mic key → Omamobile voice bar → Voxtype 1.3.2 → Groq Whisper
Large V3 Turbo → Groq GPT-OSS 20B cleanup → Omamobile's existing destination handling.

No replacement keyboard, custom recorder or Groq HTTP client. The old `phone-dictate` bridge and
its tests are a superseded candidate; do not install them for this direction. The dashboard now
opens the system voice settings instead of exposing an independent backend/offline switch.

## Files

- `phone-voxtype`: small service launcher. Reads only the existing Tokalot Groq key (login keyring,
  or its file-store fallback). Passes the speech key in the process environment and writes a mode
  0600 cleanup key inside systemd's runtime directory. Neither key is stored in TOML or argv.
- `phone-native-dictation`: `preview`, `apply`, `undo`. Apply checks Device B and idle bridge units,
  stages the current TOML with Voxtype's own config setter, validates the remote selection without
  models, backs up changed files privately, then installs the config, launcher and service drop-in.
  It removes only tagged phone-dictate Mic overrides and disables the local live-preview option.
  It does not start services or reload the shell. Undo restores file contents/symlinks; service
  state is restored separately by the operator.
- `cleanup-prompt.txt`: light-cleanup behavior informed by Tokalot's rules, independently worded.
  Explicit corrections, punctuation and spoken paragraphs are handled without answering the
  dictation or inventing list items. User words from Tokalot are included in the runtime setup's
  speech hint and cleanup prompt; personal words are never saved in this repository.
- Shell patch: `upstream/wt-native-groq`, branch `test/native-groq`, based on preview commit
  `2bfcdccbeb1b065d6e2621b5f503158bb97f666d`. Changes only Voice.qml, VoiceModel.js and its tests:
  remote-aware privacy text and model label, hidden local-model downloads, no local live preview.

Voxtype's actual v1.3.2 config key is `whisper.mode`, **not** `whisper.backend` as one section of its
configuration reference suggests. Its state path setting is top-level `state_file`. The generated
candidate was checked against the real binary, not just parsed as TOML.

## Checks actually run

- Seven Python native-integration tests pass, including credential handling, runtime-file permissions,
  backup/restore including symlinks, and real Voxtype config validation and remote transcription.
- The real binary test uses generated tone audio and a loopback fake HTTP server, never a microphone,
  real key or Groq. It verifies the OpenAI-compatible request path, model and bearer header without
  any downloaded model. This exercises transcription, **not** the daemon's cloud cleanup or delivery.
- 23 voice-model tests pass, including remote mode with both mode/backend spelling.
- qmlformat parses Voice.qml; Python syntax checks pass. No phone UI render/gesture test yet.
- v1.3.2 baseline laptop binary SHA256 checked against the GitHub asset digest:
  `082adb127afce8a0da5bfcb2b94fde0f57e1366e9c475a59d5c1f9ae83abeebf`.

## Attended deployment, pending approval

The approved operation must name **Device B, Pixel 7a**. No flashing or reboot is needed.

1. Confirm `/sys/firmware/devicetree/base/model` again and confirm no dictation is active. Confirm the
   phone is not being used by another session before reloading its interface. Record voxtype's prior
   enabled/active state; it was disabled/inactive at the last inspection.
2. Copy these three assets to a private staging directory on the phone, then run
   `python3 <stage>/phone-native-dictation apply` as the desktop user. The existing desktop Tokalot
   app and its settings/history are untouched.
3. Back up the installed voice plugin's Voice.qml and VoiceModel.js and the dashboard, then apply
   the reviewed shell files and native dashboard change. For an initial test, replacing these
   package files is temporary: package updates can overwrite them. Keep this patch in the upstream
   worktree; integrate into the preview/package build after the attended test rather than creating
   another distribution or silently replacing package ownership.
4. Announce the short screen interruption. Run `systemctl --user daemon-reload`, enable/start
   `voxtype`, reload Hyprland to restore the native Mic binding, and restart the Omamobile shell.
5. Check remote backend/service state without printing credentials or resolved full config. Test a
   synthetic clip through native remote transcription, then have Logan tap/hold Mic for a real phrase.
   Check Cancel, a self-correction, punctuation, app focus changes and failed-network behavior. Do not
   promise cleanup quality or native file-output integration until those actually pass.
6. If startup, the keyboard or voice bar fails: stop/disable the new voxtype service, run the setup
   tool's `undo`, restore the two plugin files and dashboard, daemon-reload, reload Hyprland and
   restart the shell. Restore prior enablement/activity. Model removal stays in place. Do not
   download a local model as a workaround.

Groq is required for recognition. If cloud cleanup times out, Voxtype's built-in fallback keeps the
raw transcript and reports the cleanup failure. No local speech or cleanup model is used. Existing
Omamobile destination behavior remains, including its separate agent/ask flows; ordinary dictation
is not given a new submit or command-execution path by this setup.
