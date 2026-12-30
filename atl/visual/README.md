# ATL visual & interaction regression tool

Compares screenshots and test artifacts between two ATL runs (`baseline.sh`,
`test-apks.sh`, or single run folders) without brittle pixel-perfect matching.

## What it flags

| Category | Examples caught |
|---|---|
| `layout_breakage` | Collapsed/overlapping labels, large anchor shifts, major structural change (SSIM + edge grid) |
| `missing_content` | Blank screenshots (even when `labels` exist), half-drawn screens / clip leaks, lost initial redraw until first tap, missing chrome bars or stable labels |
| `clipping` | Labels pushed off viewport edges, new ellipsis truncation (`16:54:09` → `16:54:...`), right-edge button loss, bottom-edge loss |
| `wrong_scaling` | Resolution mismatch, uniform anchor-distance scale drift (e.g. `1.36x`), stretched vertical edge-energy profile |
| `keyboard_overlap` | Action/previously-visible labels covered by a `resize.log` bottom gap, `--keyboard-height`, or detected bottom keyboard overlay |
| `failed_interaction` | State/crash regression (`text "..." never appeared`, `stopped after tap N`), missing `clicks`, unresponsive tap frames, probe `CHECK WRONG`/`CHECK FAIL`, frozen or silent video, new fatal log signature |

## Dynamic content tolerated

- Changing clocks, relative dates, counters (`16:54:09`, `2 hours ago`, `84K watching`, `HISTORY (1)` → `HISTORY (2)`).
- Reordered/changed live feed titles and thumbnails in dynamic apps (`newpipe`, `youtube-home`, `youtube-search`, or `mode: "dynamic"`), while still checking chrome bars and action labels.
- Video and GL animation frame changes (`gles3`, `youtube-video`, or `mode: "video"`), while checking non-blankness, motion, audio, and surrounding chrome.
- Small anti-aliasing, brightness (+4 RGB), and 1–2 px jitter.
- Warmup blank `shot.png` when `before` was also blank before an `s:BYTES` wait tap.
- Pre-existing overlapping label + accessibility description pairs whose counter changes (`111K` / `like this video along with 111,097 other people`).

## Requirements

Uses installed Python packages only: `numpy`, `Pillow`, `scipy` (and `pytest` for tests). No extra dependencies, no Docker, no phone access.

## Usage

```sh
# Compare two baseline.sh outputs and write a self-contained HTML report
python3 atl/visual/compare_runs.py BEFORE AFTER --html report.html

# Compare two test-apks.sh outputs (or single run folders)
python3 atl/visual/compare_runs.py RUN_A RUN_B --text report.txt --json report.json

# Filter cases or override mode / keyboard height
python3 atl/visual/compare_runs.py BEFORE AFTER --only dragtree --keyboard-height 320
```

Optional `--config FILE.json` supports `defaults` and per-case overrides in `cases.<name>`:
`mode` (`auto`|`static`|`dynamic`|`video`), `dynamic_regions` (`[[x1,y1,x2,y2], ...]`),
`ignore_labels`, `expected_labels`, `keyboard_height`, `shadow_offset` (default `20`),
`scale_tolerance`, `motion_min_pct`, `audio_min_db`, `max_shift_px`, `check_initial_redraw`.

Exit codes: `0` pass/warn only, `1` one or more `FAIL` findings, `2` invalid input.

Reports never embed raw logs or identifiers (exception class names only).

## Tests

```sh
pytest -v atl/visual/tests/test_visual.py
```

All tests generate synthetic images and logs in `tmp_path`. They cover both
must-fail regressions across all six categories and must-pass false-alarm
rejections.

## Historical evaluation

Re-run the labelled historical evaluation (85 pairs from past `baseline.sh` and
`panel` runs; no third-party screenshots are committed):

```sh
python3 atl/visual/evaluate.py --manifest atl/visual/eval_manifest.json
```
