"""Synthetic pass/fail tests for ATL visual & interaction regression tooling.

All test images and logs are generated locally in tmp_path (no real app data).
"""
from __future__ import annotations

import json
from pathlib import Path
import sys
import wave

import numpy as np
from PIL import Image, ImageDraw
import pytest

VISUAL_DIR = Path(__file__).resolve().parents[1]
if str(VISUAL_DIR) not in sys.path:
    sys.path.insert(0, str(VISUAL_DIR))

from artifacts import load_suite  # noqa: E402
from compare_runs import compare_directories, main as cli_main  # noqa: E402
from metrics import (  # noqa: E402
    CAT_CLIPPING,
    CAT_INTERACTION,
    CAT_KEYBOARD,
    CAT_LAYOUT,
    CAT_MISSING,
    CAT_SCALING,
    CaseConfig,
    FAIL,
    PASS,
    compare_cases,
)

W, H = 540, 1100
SHADOW = 20


def _draw_phone_ui(
    *,
    width: int = W,
    height: int = H,
    bg: tuple[int, int, int] = (18, 20, 26),
    header_color: tuple[int, int, int] = (34, 40, 52),
    show_header: bool = True,
    show_footer: bool = True,
    show_body_cards: bool = True,
    show_right_button: bool = True,
    shift_px: int = 0,
    scale: float = 1.0,
    brightness_offset: int = 0,
    draw_keyboard: bool = False,
    keyboard_h: int = 340,
    card_colors: list[tuple[int, int, int]] | None = None,
    right_button_color: tuple[int, int, int] = (230, 80, 60),
    top_blank_half: bool = False,
) -> Image.Image:
    im = Image.new("RGB", (width, height), bg)
    d = ImageDraw.Draw(im)

    def sy(y: float) -> int:
        return int(round(y * scale)) + shift_px

    def sx(x: float) -> int:
        return int(round(x * scale))

    if show_header:
        d.rectangle([0, 0, width, sy(90)], fill=header_color)
        d.rectangle([sx(20), sy(26), sx(170), sy(64)], fill=(235, 240, 248))
        d.rectangle([sx(460), sy(28), sx(516), sy(62)], fill=(90, 170, 250))

    if show_body_cards:
        cols = card_colors or [
            (70, 120, 190),
            (190, 110, 70),
            (80, 165, 115),
            (150, 95, 175),
        ]
        for i, col in enumerate(cols):
            y1 = sy(140 + i * 170)
            y2 = sy(270 + i * 170)
            d.rounded_rectangle([sx(24), y1, sx(516), y2], radius=12, fill=(32, 36, 46), outline=(88, 96, 116), width=2)
            # Thumbnail block
            d.rectangle([sx(40), y1 + int(16 * scale), sx(180), y2 - int(16 * scale)], fill=col)
            # Simulated text bars
            d.rectangle([sx(200), y1 + int(24 * scale), sx(420), y1 + int(46 * scale)], fill=(220, 224, 232))
            d.rectangle([sx(200), y1 + int(62 * scale), sx(360), y1 + int(78 * scale)], fill=(140, 148, 164))
            if show_right_button:
                d.rounded_rectangle([sx(445), y1 + int(34 * scale), sx(505), y1 + int(90 * scale)], radius=8, fill=right_button_color)

    if show_footer:
        fy = sy(990)
        if fy < height:
            d.rectangle([0, fy, width, height], fill=(28, 32, 42))
            for j in range(4):
                bx = sx(32 + j * 126)
                if bx < width and fy + int(22 * scale) < height:
                    d.rounded_rectangle([bx, fy + int(22 * scale), bx + sx(92), fy + int(74 * scale)], radius=8, fill=(210, 214, 222))

    if top_blank_half:
        d.rectangle([0, 0, width, height // 2], fill=bg)

    if draw_keyboard:
        ky = height - keyboard_h
        d.rectangle([0, ky, width, height], fill=(210, 214, 220))
        d.line([0, ky, width, ky], fill=(80, 84, 92), width=3)
        # Draw rows of keys.
        for r in range(4):
            ry = ky + 20 + r * 74
            for c in range(8):
                rx = 12 + c * 65
                d.rounded_rectangle([rx, ry, rx + 56, ry + 54], radius=6, fill=(250, 251, 253), outline=(140, 146, 156), width=1)

    if brightness_offset != 0:
        arr = np.asarray(im, dtype=np.int16) + brightness_offset
        im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    return im


def _write_wav(path: Path, amplitude: int = 8000, seconds: float = 0.5, sr: int = 16000) -> None:
    t = np.linspace(0, seconds, int(sr * seconds), endpoint=False)
    sig = (np.sin(2 * np.pi * 440.0 * t) * amplitude).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(sig.tobytes())


def _write_run(
    run_dir: Path,
    *,
    shot: Image.Image | None = None,
    taps: list[Image.Image] | None = None,
    labels: list[tuple[int, int, str]] | None = None,
    clicks: list[str] | None = None,
    state: str = "up",
    log: str = "",
    resize_gap: int = 0,
    wav_amp: int | None = None,
) -> Path:
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "state").write_text(state + "\n", encoding="utf-8")
    (run_dir / "log").write_text(log, encoding="utf-8")
    if shot is not None:
        shot.save(run_dir / "shot.png")
    if taps:
        for i, im in enumerate(taps, 1):
            im.save(run_dir / f"tap{i}.png")
    if labels is not None:
        # Store with ATL's 20px shadow offset so parser strips it as in real runs.
        lines = [f"{x + SHADOW} {y + SHADOW} {text}" for x, y, text in labels]
        (run_dir / "labels").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if clicks is not None:
        (run_dir / "clicks").write_text("\n".join(clicks) + "\n", encoding="utf-8")
    if resize_gap > 0:
        (run_dir / "resize.log").write_text(f"swaymsg gaps bottom all set {resize_gap}\n", encoding="utf-8")
    if wav_amp is not None:
        _write_wav(run_dir / "sound.wav", amplitude=wav_amp)
    return run_dir


def _base_labels() -> list[tuple[int, int, str]]:
    return [
        (95, 45, "MyApp"),
        (488, 45, "Menu"),
        (260, 175, "Item Alpha"),
        (260, 345, "Item Beta"),
        (260, 515, "Item Gamma"),
        (260, 685, "Item Delta"),
        (78, 1035, "Home"),
        (204, 1035, "Search"),
        (330, 1035, "Library"),
        (456, 1035, "Settings"),
    ]


def _cmp(b_dir: Path, a_dir: Path, name: str = "app", cfg: CaseConfig | None = None):
    _, bc = load_suite(b_dir)
    _, ac = load_suite(a_dir)
    b = next(iter(bc.values()))
    a = next(iter(ac.values()))
    return compare_cases(name, b, a, cfg)


def _has_fail(res, category: str) -> bool:
    return res.status == FAIL and any(f.severity == FAIL and f.category == category for f in res.findings)


# ---------------------------------------------------------------------------
# MUST-PASS TESTS (false alarms rejected)
# ---------------------------------------------------------------------------

def test_pass_identical_static(tmp_path: Path) -> None:
    img = _draw_phone_ui()
    b = _write_run(tmp_path / "b", shot=img, labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=img, labels=_base_labels())
    res = _cmp(b, a)
    assert res.status == PASS, res.findings


def test_pass_tolerates_brightness_and_tiny_jitter(tmp_path: Path) -> None:
    b_img = _draw_phone_ui()
    a_img = _draw_phone_ui(brightness_offset=4, shift_px=2)
    b = _write_run(tmp_path / "b", shot=b_img, labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=a_img, labels=[(x, y + 2, t) for x, y, t in _base_labels()])
    res = _cmp(b, a)
    assert res.status == PASS, res.findings


def test_pass_tolerates_clock_and_counter_changes(tmp_path: Path) -> None:
    img = _draw_phone_ui()
    b_labels = _base_labels() + [(260, 860, "16:54:09"), (120, 910, "HISTORY (1)")]
    a_labels = _base_labels() + [(260, 860, "16:55:42"), (120, 910, "HISTORY (2)")]
    b = _write_run(tmp_path / "b", shot=img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=img, labels=a_labels)
    res = _cmp(b, a)
    assert res.status == PASS, res.findings


def test_pass_tolerates_dynamic_network_feed(tmp_path: Path) -> None:
    b_img = _draw_phone_ui(card_colors=[(70, 120, 190), (190, 110, 70), (80, 165, 115), (150, 95, 175)])
    a_img = _draw_phone_ui(card_colors=[(220, 80, 130), (40, 180, 210), (200, 175, 45), (90, 90, 230)])
    b_labels = [
        (95, 45, "NewPipe"),
        (260, 205, "Stream One LIVE"),
        (260, 240, "84K watching"),
        (260, 375, "Stream Two"),
        (260, 410, "2 hours ago"),
        (78, 1035, "Home"),
        (456, 1035, "OK"),
    ]
    a_labels = [
        (95, 45, "NewPipe"),
        (260, 205, "Completely Different Video Title"),
        (260, 240, "60K watching"),
        (260, 375, "Another Fresh Upload"),
        (260, 410, "5 minutes ago"),
        (78, 1035, "Home"),
        (456, 1035, "OK"),
    ]
    b = _write_run(tmp_path / "b", shot=b_img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=a_img, labels=a_labels)
    res = _cmp(b, a, name="newpipe")
    assert res.status == PASS, res.findings
    assert res.metrics["px_diff_pct"] > 5.0  # confirm pixel-perfect compare would have screamed


def test_pass_tolerates_video_frame_change_with_motion_and_audio(tmp_path: Path) -> None:
    def frame(bar_x: int, color: tuple[int, int, int]) -> Image.Image:
        im = _draw_phone_ui(show_body_cards=False)
        d = ImageDraw.Draw(im)
        # Video viewport area
        d.rectangle([0, 110, W, 520], fill=(20, 25, 35))
        d.rectangle([bar_x, 140, bar_x + 180, 490], fill=color)
        # Subscribe button sitting at right edge below video
        d.rounded_rectangle([430, 560, 524, 620], radius=8, fill=(230, 230, 235))
        return im

    v_labels = [(95, 45, "Player"), (475, 590, "Subscribe"), (78, 1035, "Home")]
    b = _write_run(tmp_path / "b", shot=frame(20, (220, 70, 60)), taps=[frame(80, (220, 70, 60)), frame(220, (60, 180, 240))], labels=v_labels, wav_amp=9000)
    a = _write_run(tmp_path / "a", shot=frame(100, (50, 200, 110)), taps=[frame(160, (50, 200, 110)), frame(320, (240, 190, 40))], labels=v_labels, wav_amp=8500)
    res = _cmp(b, a, name="youtube-video")
    assert res.status == PASS, res.findings


def test_pass_tolerates_gles3_animation(tmp_path: Path) -> None:
    def gl_frame(angle_shift: int) -> Image.Image:
        im = Image.new("RGB", (W, H), (10, 12, 18))
        d = ImageDraw.Draw(im)
        d.polygon([(270 + angle_shift, 220), (110, 760), (430, 760)], fill=(40, 200, 120))
        d.polygon([(270 - angle_shift, 300), (150, 700), (390, 700)], fill=(220, 80, 160))
        return im

    b = _write_run(tmp_path / "b", shot=gl_frame(-60))
    a = _write_run(tmp_path / "a", shot=gl_frame(70))
    res = _cmp(b, a, name="gles3")
    assert res.status == PASS, res.findings


def test_pass_keyboard_reflow_above_gap(tmp_path: Path) -> None:
    b_img = _draw_phone_ui()
    a_img = _draw_phone_ui(show_footer=False)
    b_labels = [(95, 45, "Form"), (270, 960, "Save")]
    a_labels = [(95, 45, "Form"), (270, 620, "Save")]
    b = _write_run(tmp_path / "b", shot=b_img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=a_img, labels=a_labels, resize_gap=360)
    cfg = CaseConfig(mode="dynamic")
    res = _cmp(b, a, name="form", cfg=cfg)
    assert not _has_fail(res, CAT_KEYBOARD), res.findings


def test_pass_dynamic_feed_reordered_titles_and_a11y_counter(tmp_path: Path) -> None:
    # Mimics real NewPipe / YouTube feed churn + pre-existing a11y overlap with changing number.
    b_img = _draw_phone_ui(card_colors=[(70, 120, 190), (190, 110, 70), (80, 165, 115), (150, 95, 175)])
    a_img = _draw_phone_ui(card_colors=[(220, 80, 130), (40, 180, 210), (200, 175, 45), (90, 90, 230)])
    b_labels = [
        (95, 45, "NewPipe"),
        (335, 740, "Live Stream Alpha 2026"),
        (335, 1020, "Some Long Dynamic Video Title Sitting At Bottom"),
        (200, 500, "111K"),
        (202, 501, "like this video along with 111,097 other people"),
        (78, 1035, "Home"),
    ]
    a_labels = [
        (95, 45, "NewPipe"),
        (335, 1140, "Live Stream Alpha 2026"),  # scrolled down in live feed
        (335, 1020, "Brand New Stream Title At Bottom"),
        (200, 500, "111K"),
        (202, 501, "like this video along with 111,098 other people"),
        (78, 1035, "Home"),
    ]
    b = _write_run(tmp_path / "b", shot=b_img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=a_img, labels=a_labels)
    res = _cmp(b, a, name="newpipe")
    assert res.status == PASS, res.findings


def test_pass_both_runs_blank_warmup_shot(tmp_path: Path) -> None:
    # Mimics YouTube baseline: SECS=4 blank shot.png followed by s:BYTES wait tap1.png.
    blank = Image.new("RGB", (W, H), (0, 0, 0))
    drawn = _draw_phone_ui()
    b = _write_run(tmp_path / "b", shot=blank, taps=[drawn], labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=blank, taps=[drawn], labels=_base_labels())
    res = _cmp(b, a, name="youtube-home")
    assert res.status == PASS, res.findings


# ---------------------------------------------------------------------------
# MUST-FAIL TESTS (every regression category)
# ---------------------------------------------------------------------------

def test_fail_blank_after_even_with_labels(tmp_path: Path) -> None:
    b = _write_run(tmp_path / "b", shot=_draw_phone_ui(), labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=Image.new("RGB", (W, H), (0, 0, 0)), labels=_base_labels())
    res = _cmp(b, a)
    assert _has_fail(res, CAT_MISSING), res.findings


def test_fail_missing_content_half_screen_clip_leak(tmp_path: Path) -> None:
    b = _write_run(tmp_path / "b", shot=_draw_phone_ui(), labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=_draw_phone_ui(top_blank_half=True), labels=_base_labels())
    res = _cmp(b, a)
    assert _has_fail(res, CAT_MISSING), res.findings


def test_fail_lost_initial_redraw_until_tap(tmp_path: Path) -> None:
    blank = Image.new("RGB", (W, H), (0, 0, 0))
    drawn = _draw_phone_ui()
    b = _write_run(tmp_path / "b", shot=drawn, taps=[drawn], labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=blank, taps=[drawn], labels=_base_labels())
    res = _cmp(b, a)
    assert _has_fail(res, CAT_MISSING), res.findings
    assert "initial_redraw" in res.metrics


def test_fail_layout_breakage_collapsed_overlapping_labels(tmp_path: Path) -> None:
    b_img = _draw_phone_ui()
    a_labels = [
        (95, 45, "MyApp"),
        (488, 45, "Menu"),
        (260, 200, "Item Alpha"),
        (262, 202, "Item Beta"),   # collapsed on top of Item Alpha
        (261, 204, "Item Gamma"),  # collapsed on top too
        (260, 685, "Item Delta"),
        (78, 1035, "Home"),
        (204, 1035, "Search"),
        (330, 1035, "Library"),
        (456, 1035, "Settings"),
    ]
    b = _write_run(tmp_path / "b", shot=b_img, labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=b_img, labels=a_labels)
    res = _cmp(b, a)
    assert _has_fail(res, CAT_LAYOUT), res.findings


def test_fail_clipping_label_pushed_off_bottom(tmp_path: Path) -> None:
    b_img = _draw_phone_ui()
    a_labels = list(_base_labels())
    a_labels[-1] = (456, 1260, "Settings")  # pushed off 1100px bottom
    b = _write_run(tmp_path / "b", shot=b_img, labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=b_img, labels=a_labels)
    res = _cmp(b, a)
    assert _has_fail(res, CAT_CLIPPING), res.findings


def test_fail_clipping_text_ellipsis_truncation(tmp_path: Path) -> None:
    b_img = _draw_phone_ui()
    b_labels = _base_labels() + [(270, 860, "16:54:09")]
    a_labels = _base_labels() + [(270, 860, "16:54:...")]
    b = _write_run(tmp_path / "b", shot=b_img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=b_img, labels=a_labels)
    res = _cmp(b, a)
    assert _has_fail(res, CAT_CLIPPING), res.findings


def test_fail_clipping_right_edge_button_missing(tmp_path: Path) -> None:
    b = _write_run(tmp_path / "b", shot=_draw_phone_ui(show_right_button=True))
    a = _write_run(tmp_path / "a", shot=_draw_phone_ui(show_right_button=False))
    res = _cmp(b, a)
    assert _has_fail(res, CAT_CLIPPING), res.findings


def test_fail_wrong_scaling_uniform_enlargement(tmp_path: Path) -> None:
    s = 1.4
    b_img = _draw_phone_ui(scale=1.0)
    a_img = _draw_phone_ui(scale=s)
    b_labels = [(95, 45, "Header"), (260, 180, "Card One"), (260, 380, "Card Two"), (260, 580, "Card Three")]
    a_labels = [(int(x * s), int(y * s), t) for x, y, t in b_labels]
    b = _write_run(tmp_path / "b", shot=b_img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=a_img, labels=a_labels)
    res = _cmp(b, a)
    assert _has_fail(res, CAT_SCALING), res.findings
    assert res.metrics["anchor_scale"] == pytest.approx(1.4, abs=0.05)


def test_fail_wrong_scaling_resolution_mismatch(tmp_path: Path) -> None:
    b = _write_run(tmp_path / "b", shot=_draw_phone_ui(width=540, height=1100))
    a = _write_run(tmp_path / "a", shot=_draw_phone_ui(width=1080, height=2200))
    res = _cmp(b, a)
    assert _has_fail(res, CAT_SCALING), res.findings


def test_fail_keyboard_overlap_resize_gap(tmp_path: Path) -> None:
    b_img = _draw_phone_ui()
    a_labels = [(95, 45, "Dialog"), (200, 920, "Cancel"), (400, 920, "OK")]
    b = _write_run(tmp_path / "b", shot=b_img, labels=a_labels)
    a = _write_run(tmp_path / "a", shot=b_img, labels=a_labels, resize_gap=320)
    res = _cmp(b, a)
    assert _has_fail(res, CAT_KEYBOARD), res.findings


def test_fail_keyboard_overlap_detected_overlay(tmp_path: Path) -> None:
    before_img = _draw_phone_ui()
    after_img = _draw_phone_ui(draw_keyboard=True, keyboard_h=340)
    labels = [(95, 45, "Login"), (270, 900, "Submit")]
    b = _write_run(tmp_path / "b", shot=before_img, taps=[before_img], labels=labels)
    a = _write_run(tmp_path / "a", shot=before_img, taps=[after_img], labels=labels)
    res = _cmp(b, a)
    assert _has_fail(res, CAT_KEYBOARD), res.findings


def test_fail_interaction_state_and_missing_click(tmp_path: Path) -> None:
    img = _draw_phone_ui()
    b = _write_run(tmp_path / "b", shot=img, clicks=["1 Search YouTube: 270 242"], state="up")
    a = _write_run(tmp_path / "a", shot=img, clicks=[], state='text "Search YouTube" never appeared')
    res = _cmp(b, a)
    assert _has_fail(res, CAT_INTERACTION), res.findings


def test_fail_interaction_unresponsive_tap(tmp_path: Path) -> None:
    s0 = _draw_phone_ui(card_colors=[(70, 120, 190), (190, 110, 70), (80, 165, 115), (150, 95, 175)])
    s1 = _draw_phone_ui(card_colors=[(230, 200, 40), (40, 200, 230), (230, 60, 120), (80, 220, 120)])
    b = _write_run(tmp_path / "b", shot=s0, taps=[s1], labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=s0, taps=[s0], labels=_base_labels())
    res = _cmp(b, a)
    assert _has_fail(res, CAT_INTERACTION), res.findings


def test_fail_interaction_probe_check_wrong(tmp_path: Path) -> None:
    img = _draw_phone_ui()
    b = _write_run(tmp_path / "b", shot=img, log="CHECK ok   focus lost\nCHECK ok   password mask\n")
    a = _write_run(tmp_path / "a", shot=img, log="CHECK ok   focus lost\nCHECK WRONG password mask: plain, want dots\n")
    res = _cmp(b, a)
    assert _has_fail(res, CAT_INTERACTION), res.findings


def test_fail_interaction_video_frozen_and_silent(tmp_path: Path) -> None:
    def frame(bar_x: int) -> Image.Image:
        im = _draw_phone_ui(show_body_cards=False)
        d = ImageDraw.Draw(im)
        d.rectangle([0, 110, W, 520], fill=(20, 25, 35))
        d.rectangle([bar_x, 140, bar_x + 180, 490], fill=(60, 180, 240))
        return im

    b = _write_run(tmp_path / "b", shot=frame(20), taps=[frame(80), frame(260)], wav_amp=9000)
    a = _write_run(tmp_path / "a", shot=frame(20), taps=[frame(80), frame(80)], wav_amp=0)
    res = _cmp(b, a, name="youtube-video")
    assert _has_fail(res, CAT_INTERACTION), res.findings
    msgs = " ".join(f.message for f in res.findings)
    assert "stopped moving" in msgs
    assert "silence" in msgs


def test_fail_dynamic_missing_chrome_bar(tmp_path: Path) -> None:
    b_img = _draw_phone_ui(show_header=True)
    a_img = _draw_phone_ui(show_header=False, card_colors=[(220, 80, 130), (40, 180, 210), (200, 175, 45), (90, 90, 230)])
    b = _write_run(tmp_path / "b", shot=b_img, labels=[(95, 45, "NewPipe"), (78, 1035, "Home")])
    a = _write_run(tmp_path / "a", shot=a_img, labels=[(78, 1035, "Home")])
    res = _cmp(b, a, name="newpipe")
    assert _has_fail(res, CAT_MISSING), res.findings


# ---------------------------------------------------------------------------
# END-TO-END CLI & REPORT TESTS (baseline.sh + test-apks.sh layouts)
# ---------------------------------------------------------------------------

def test_cli_baseline_layout_generates_html_text_json(tmp_path: Path) -> None:
    def make_baseline(root: Path, fail_probe: bool) -> None:
        root.mkdir(parents=True, exist_ok=True)
        (root / "baseline.txt").write_text("PASS  probe\nPASS  newpipe\n", encoding="utf-8")
        p_img = Image.new("RGB", (W, H), (0, 0, 0)) if fail_probe else _draw_phone_ui()
        _write_run(root / "probe" / "probe", shot=p_img, labels=_base_labels())
        (root / "probe" / "summary.tsv").write_text("probe\tup\tcolours 100\taabbccdd\t\n", encoding="utf-8")
        np_cols = [(200, 90, 90), (80, 170, 190), (140, 190, 80), (170, 100, 180)] if fail_probe else None
        _write_run(root / "newpipe" / "NewPipe", shot=_draw_phone_ui(card_colors=np_cols), labels=[(95, 45, "NewPipe"), (78, 1035, "Home")])
        (root / "newpipe" / "summary.tsv").write_text("NewPipe\tup\tcolours 900\t11223344\t\n", encoding="utf-8")

    b_dir = tmp_path / "before"
    a_dir = tmp_path / "after"
    make_baseline(b_dir, fail_probe=False)
    make_baseline(a_dir, fail_probe=True)

    html_out = tmp_path / "report.html"
    text_out = tmp_path / "report.txt"
    json_out = tmp_path / "report.json"

    rc = cli_main([
        str(b_dir), str(a_dir),
        "--html", str(html_out),
        "--text", str(text_out),
        "--json", str(json_out),
        "--quiet",
    ])
    assert rc == 1
    assert html_out.is_file() and "data:image/png;base64," in html_out.read_text(encoding="utf-8")
    assert text_out.is_file() and "[FAIL] probe" in text_out.read_text(encoding="utf-8")
    data = json.loads(json_out.read_text(encoding="utf-8"))
    assert data["summary"] == {"pass": 1, "warn": 0, "fail": 1, "total": 2}


def test_cli_test_apks_layout_clean_pass(tmp_path: Path) -> None:
    def make_test_apks(root: Path) -> None:
        root.mkdir(parents=True, exist_ok=True)
        _write_run(root / "demo", shot=_draw_phone_ui(), labels=_base_labels())
        (root / "summary.tsv").write_text("demo\tup\tcolours 250\tdeadbeef\t\n", encoding="utf-8")

    b_dir = tmp_path / "run1"
    a_dir = tmp_path / "run2"
    make_test_apks(b_dir)
    make_test_apks(a_dir)

    rc = cli_main([str(b_dir), str(a_dir), "--quiet"])
    assert rc == 0


def test_real_demo_erased_white_band_fails_and_names_region(tmp_path: Path) -> None:
    """Reproducer from supervisor review: real base65/demo shot with band (0,300,540,420) erased."""
    fixture = VISUAL_DIR / "tests" / "fixtures" / "demo_shot.png"
    assert fixture.is_file()
    demo_img = Image.open(fixture).convert("RGB")
    mutated = demo_img.copy()
    ImageDraw.Draw(mutated).rectangle([0, 300, 540, 420], fill=(255, 255, 255))

    def make_suite(root: Path, img: Image.Image) -> None:
        root.mkdir(parents=True, exist_ok=True)
        (root / "baseline.txt").write_text("PASS  demo\n", encoding="utf-8")
        _write_run(root / "demo" / "demo_app", shot=img, labels=[(54, 55, "hello PoC world!"), (64, 72, "second one (static)")])
        (root / "demo" / "summary.tsv").write_text("demo_app\tup\tcolours 120\taabbccdd\t\n", encoding="utf-8")
        img.save(root / "demo.png")

    b_dir = tmp_path / "before"
    a_dir = tmp_path / "after"
    make_suite(b_dir, demo_img)
    make_suite(a_dir, mutated)

    # Unmutated copy must pass cleanly.
    u_dir = tmp_path / "unmutated"
    make_suite(u_dir, demo_img)
    assert cli_main([str(b_dir), str(u_dir), "--quiet"]) == 0

    # Erased band must FAIL and name the region coordinates.
    out_json = tmp_path / "out.json"
    rc = cli_main([str(b_dir), str(a_dir), "--json", str(out_json), "--quiet"])
    assert rc == 1
    report = json.loads(out_json.read_text(encoding="utf-8"))
    demo_case = report["cases"][0]
    assert demo_case["status"] == FAIL
    msgs = " ".join(f["message"] for f in demo_case["findings"] if f["severity"] == FAIL)
    assert "(0,300)-(540,421)" in msgs or "(0,300)-(540,420)" in msgs, msgs
    assert "11.0%" in msgs, msgs


def test_fail_partial_initial_screen_before_tap(tmp_path: Path) -> None:
    """Static multi-step run with half-drawn shot.png that recovers after tap1 must FAIL."""
    full = _draw_phone_ui()
    half = _draw_phone_ui(top_blank_half=True)
    b = _write_run(tmp_path / "b", shot=full, taps=[full], labels=_base_labels())
    a = _write_run(tmp_path / "a", shot=half, taps=[full], labels=_base_labels())
    res = _cmp(b, a, name="static_app")
    assert _has_fail(res, CAT_MISSING), res.findings
    assert "initial_screen_diff" in res.metrics


def test_pass_dynamic_warmup_blank_shot_recovers(tmp_path: Path) -> None:
    """Dynamic/video warmup blank shot.png that recovers cleanly should WARN, not FAIL."""
    blank = Image.new("RGB", (W, H), (0, 0, 0))
    drawn = _draw_phone_ui()
    v_labels = [(95, 45, "Player"), (78, 1035, "Home")]
    b = _write_run(tmp_path / "b", shot=drawn, taps=[drawn, _draw_phone_ui(card_colors=[(220, 80, 120), (40, 180, 210), (190, 175, 45), (90, 90, 230)])], labels=v_labels, wav_amp=8000)
    a = _write_run(tmp_path / "a", shot=blank, taps=[drawn, _draw_phone_ui(card_colors=[(80, 210, 130), (210, 120, 60), (70, 130, 220), (180, 80, 190)])], labels=v_labels, wav_amp=8000)
    res = _cmp(b, a, name="youtube-video")
    assert res.status != FAIL, res.findings
    assert "warmup_shot_blank" in res.metrics


def test_pass_dynamic_partial_labels_dump_unchanged_pixels(tmp_path: Path) -> None:
    """Missing chrome labels in dynamic mode are ignored when local pixels are unchanged."""
    img = _draw_phone_ui()
    b_labels = [(95, 45, "Header"), (78, 1035, "Home"), (204, 1035, "Explore"), (330, 1035, "Subscriptions")]
    a_labels = [(95, 45, "Header")]
    b = _write_run(tmp_path / "b", shot=img, labels=b_labels)
    a = _write_run(tmp_path / "a", shot=img, labels=a_labels)
    res = _cmp(b, a, name="youtube-home")
    assert res.status == PASS, res.findings
    assert res.metrics.get("stale_label_dumps") == 3


def test_pass_dynamic_filter_chip_and_early_settle(tmp_path: Path) -> None:
    """Dynamic filter chip below top bar (y=0.11*h) and early-settled tail wait should PASS."""
    s0 = Image.new("RGB", (W, H), (0, 0, 0))
    s1 = _draw_phone_ui(show_body_cards=False)
    s2 = _draw_phone_ui(card_colors=[(70, 120, 190), (190, 110, 70), (80, 165, 115), (150, 95, 175)])
    # Small tail diff (~4.6% of screen: two card thumbnails finish loading)
    s3 = _draw_phone_ui(card_colors=[(220, 120, 70), (60, 210, 180), (80, 165, 115), (150, 95, 175)])
    b_labels = [(95, 45, "Search"), (120, 120, "Shopping"), (78, 1035, "Home")]
    a_labels = [(95, 45, "Search"), (78, 1035, "Home")]
    b = _write_run(tmp_path / "b", shot=s0, taps=[s1, s2, s3], labels=b_labels, clicks=["1 Search: 200 45"])
    a = _write_run(tmp_path / "a", shot=s0, taps=[s1, s3, s3], labels=a_labels, clicks=["1 Search: 200 45"])
    res = _cmp(b, a, name="youtube-search")
    assert res.status == PASS, res.findings
    assert res.metrics.get("early_settled_step") == 3


