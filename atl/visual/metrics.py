"""Dynamic-tolerant visual and interaction regression analysis for ATL runs."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Optional

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, uniform_filter

from artifacts import CaseArtifacts, Label

# Patterns normalized away before comparing dynamic text labels.
CLOCK_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?\b", re.I)
REL_TIME_RE = re.compile(
    r"\b\d+\s*(?:s|sec|secs|second|seconds|m|min|mins|minute|minutes|h|hr|hrs|hour|hours|d|day|days|w|wk|wks|week|weeks|mo|month|months|y|yr|yrs|year|years)\s+ago\b",
    re.I,
)
COUNT_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*[KMB]?\s*(?:watching|views?|likes?|subscribers?|subs?|comments?|results?)\b",
    re.I,
)
HISTORY_COUNT_RE = re.compile(r"\(\d+\)")
NUM_RE = re.compile(r"\b\d[\d,]*\b")
ACTION_LABEL_RE = re.compile(
    r"^(?:ok|cancel|save|send|submit|done|next|apply|search|stage|reset|retry|confirm|delete|close|continue|sign in|log in|login|add|create|post|reply|home|explore|subscriptions|library|settings|you|menu|subscribe|details)$",
    re.I,
)
ELLIPSIS_RE = re.compile(r"(?:\.{3}|…)\s*$")
DATE_RE = re.compile(
    r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,\s*\d{4})?\b",
    re.I,
)

# Case-name hints for known dynamic/video/GL baseline apps.
KNOWN_DYNAMIC_NAMES = re.compile(r"(?:newpipe|youtube-home|youtube-search|feed|list|clock|calendar)", re.I)
KNOWN_ANIMATED_NAMES = re.compile(r"(?:gles3|glmark|youtube-video|video|player|anim)", re.I)

# Severity levels.
PASS = "PASS"
WARN = "WARN"
FAIL = "FAIL"

# Finding categories requested by the task.
CAT_LAYOUT = "layout_breakage"
CAT_MISSING = "missing_content"
CAT_CLIPPING = "clipping"
CAT_SCALING = "wrong_scaling"
CAT_KEYBOARD = "keyboard_overlap"
CAT_INTERACTION = "failed_interaction"
CAT_DYNAMIC = "dynamic_tolerated"


@dataclass
class Finding:
    severity: str  # FAIL | WARN | INFO
    category: str
    message: str
    evidence: dict[str, object] = field(default_factory=dict)


@dataclass
class CaseConfig:
    mode: str = "auto"  # auto | static | dynamic | video
    shadow_offset: int = 20
    dynamic_regions: list[tuple[int, int, int, int]] = field(default_factory=list)
    ignore_labels: list[str] = field(default_factory=list)
    expected_labels: list[str] = field(default_factory=list)
    keyboard_height: int = 0
    scale_tolerance: float = 0.12
    motion_min_pct: float = 0.5
    audio_min_db: float = -35.0
    max_shift_px: float = 40.0
    check_initial_redraw: bool = True


@dataclass
class CaseComparison:
    name: str
    mode: str
    status: str  # PASS | WARN | FAIL
    findings: list[Finding] = field(default_factory=list)
    metrics: dict[str, object] = field(default_factory=dict)
    before_shot: Optional[Path] = None
    after_shot: Optional[Path] = None
    before_state: str = "missing"
    after_state: str = "missing"
    apk_changed: bool = False
    new_fill_calls: int = 0
    before_size: Optional[tuple[int, int]] = None
    after_size: Optional[tuple[int, int]] = None


def load_rgb(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), dtype=np.uint8)


def quant_color_count(rgb: np.ndarray, step: int = 8) -> int:
    q = (rgb // step).reshape(-1, 3)
    # Pack 3 channels into a single uint32 for fast unique counting.
    packed = (q[:, 0].astype(np.uint32) << 16) | (q[:, 1].astype(np.uint32) << 8) | q[:, 2].astype(np.uint32)
    return int(np.unique(packed).size)


def exact_color_count(rgb: np.ndarray) -> int:
    flat = rgb.reshape(-1, 3)
    # Downsample only if gigantic (> 2M px) to stay memory-safe.
    if flat.shape[0] > 2_000_000:
        flat = flat[::2]
    packed = (flat[:, 0].astype(np.uint32) << 16) | (flat[:, 1].astype(np.uint32) << 8) | flat[:, 2].astype(np.uint32)
    return int(np.unique(packed).size)


def to_gray(rgb: np.ndarray) -> np.ndarray:
    return (
        0.299 * rgb[..., 0].astype(np.float32)
        + 0.587 * rgb[..., 1].astype(np.float32)
        + 0.114 * rgb[..., 2].astype(np.float32)
    )


def edge_map(gray: np.ndarray) -> np.ndarray:
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = np.abs(gray[:, 2:] - gray[:, :-2]) * 0.5
    gy[1:-1, :] = np.abs(gray[2:, :] - gray[:-2, :]) * 0.5
    return np.hypot(gx, gy)


def mask_regions(arr: np.ndarray, regions: list[tuple[int, int, int, int]]) -> np.ndarray:
    h, w = arr.shape[:2]
    keep = np.ones((h, w), dtype=bool)
    for x1, y1, x2, y2 in regions:
        cx1, cy1 = max(0, min(w, x1)), max(0, min(h, y1))
        cx2, cy2 = max(0, min(w, x2)), max(0, min(h, y2))
        if cx2 > cx1 and cy2 > cy1:
            keep[cy1:cy2, cx1:cx2] = False
    return keep


def global_ssim(a_gray: np.ndarray, b_gray: np.ndarray, keep: Optional[np.ndarray] = None) -> float:
    """Fast local SSIM using uniform_filter (no skimage needed)."""
    c1 = (0.01 * 255.0) ** 2
    c2 = (0.03 * 255.0) ** 2
    win = 11
    mu1 = uniform_filter(a_gray, win)
    mu2 = uniform_filter(b_gray, win)
    mu1_sq = mu1 * mu1
    mu2_sq = mu2 * mu2
    mu1_mu2 = mu1 * mu2
    sig1_sq = np.maximum(0.0, uniform_filter(a_gray * a_gray, win) - mu1_sq)
    sig2_sq = np.maximum(0.0, uniform_filter(b_gray * b_gray, win) - mu2_sq)
    sig12 = uniform_filter(a_gray * b_gray, win) - mu1_mu2
    num = (2.0 * mu1_mu2 + c1) * (2.0 * sig12 + c2)
    den = (mu1_sq + mu2_sq + c1) * (sig1_sq + sig2_sq + c2)
    smap = num / np.maximum(den, 1e-6)
    if keep is not None and keep.any():
        return float(smap[keep].mean())
    return float(smap.mean())


def grid_edge_density(edges: np.ndarray, rows: int = 10, cols: int = 6) -> np.ndarray:
    h, w = edges.shape
    grid = np.zeros((rows, cols), dtype=np.float32)
    for r in range(rows):
        y1, y2 = (r * h) // rows, ((r + 1) * h) // rows
        for c in range(cols):
            x1, x2 = (c * w) // cols, ((c + 1) * w) // cols
            cell = edges[y1:y2, x1:x2]
            if cell.size:
                grid[r, c] = float((cell > 12.0).mean())
    return grid


def grid_content_correlation(a_edges: np.ndarray, b_edges: np.ndarray, rows: int = 10, cols: int = 6) -> tuple[float, float, int]:
    """Returns (cosine_sim, missing_cell_ratio, missing_cells) comparing edge grids."""
    ga = grid_edge_density(a_edges, rows, cols)
    gb = grid_edge_density(b_edges, rows, cols)
    va, vb = ga.ravel(), gb.ravel()
    na, nb = float(np.linalg.norm(va)), float(np.linalg.norm(vb))
    if na < 1e-5 and nb < 1e-5:
        return 1.0, 0.0, 0
    if na < 1e-5 or nb < 1e-5:
        return 0.0, 1.0 if nb < 1e-5 else 0.0, int((ga > 0.05).sum()) if nb < 1e-5 else 0
    cos = float(np.dot(va, vb) / (na * nb))
    # Active cells in 'before' that lost >75% of their edge energy in 'after'.
    active = ga > 0.06
    active_count = int(active.sum())
    if active_count == 0:
        return cos, 0.0, 0
    missing = active & (gb < ga * 0.25) & ((ga - gb) > 0.05)
    missing_count = int(missing.sum())
    return cos, missing_count / active_count, missing_count


def normalize_label_text(text: str) -> str:
    t = text.strip()
    t = CLOCK_RE.sub("<TIME>", t)
    t = REL_TIME_RE.sub("<AGO>", t)
    t = DATE_RE.sub("<DATE>", t)
    t = COUNT_RE.sub("<COUNT>", t)
    t = HISTORY_COUNT_RE.sub("(<N>)", t)
    t = re.sub(r"\s+", " ", t)
    return t


def normalize_overlap_key(text: str) -> str:
    """Stronger normalization so changing counters (e.g. a11y '111,097' -> '111,098') match."""
    return NUM_RE.sub("<NUM>", normalize_label_text(text))


def is_dynamic_text(text: str) -> bool:
    norm = normalize_label_text(text)
    return any(tok in norm for tok in ("<TIME>", "<AGO>", "<DATE>", "<COUNT>", "(<N>)"))


def is_ignored_label(text: str, ignore_patterns: list[str]) -> bool:
    return any(re.search(pat, text) for pat in ignore_patterns)


def frame_motion_pct(path_a: Path, path_b: Path, fuzz: int = 12) -> float:
    a = load_rgb(path_a).astype(np.int16)
    b = load_rgb(path_b).astype(np.int16)
    if a.shape != b.shape:
        return 100.0
    diff = np.abs(a - b).max(axis=2)
    return float((diff > fuzz).mean() * 100.0)


def detect_mode(name: str, before: CaseArtifacts, after: CaseArtifacts, cfg: CaseConfig) -> str:
    if cfg.mode != "auto":
        return cfg.mode
    if KNOWN_ANIMATED_NAMES.search(name):
        return "video"
    if KNOWN_DYNAMIC_NAMES.search(name):
        return "dynamic"
    # If before had audio peak above threshold and multiple tap frames moving, treat as video.
    if before.audio_peak_db is not None and before.audio_peak_db > cfg.audio_min_db and len(before.tap_paths) >= 2:
        if frame_motion_pct(before.tap_paths[-2], before.tap_paths[-1]) >= cfg.motion_min_pct:
            return "video"
    return "static"


def estimate_scale_from_labels(
    before_labels: list[Label],
    after_labels: list[Label],
    shadow: int,
    h: int,
) -> tuple[Optional[float], int]:
    """Estimate uniform scale factor using pairwise distances of matched anchors."""
    b_map: dict[str, list[tuple[int, int]]] = {}
    a_map: dict[str, list[tuple[int, int]]] = {}
    for lb in before_labels:
        key = normalize_label_text(lb.text)
        x, y = lb.adjusted(shadow)
        if 0 <= y <= h * 1.5 and len(key) >= 2:
            b_map.setdefault(key, []).append((x, y))
    for lb in after_labels:
        key = normalize_label_text(lb.text)
        x, y = lb.adjusted(shadow)
        if 0 <= y <= h * 1.5 and len(key) >= 2:
            a_map.setdefault(key, []).append((x, y))

    # Keep only unique 1-to-1 matched anchors (avoids duplicate list labels like "Live").
    anchors: list[tuple[tuple[int, int], tuple[int, int]]] = []
    for key, b_pts in b_map.items():
        a_pts = a_map.get(key)
        if a_pts and len(b_pts) == 1 and len(a_pts) == 1:
            anchors.append((b_pts[0], a_pts[0]))
    if len(anchors) < 3:
        return None, len(anchors)

    # Measure pairwise ratios (cap to 25 anchors for speed).
    anchors = anchors[:25]
    ratios_y: list[float] = []
    ratios_all: list[float] = []
    for i in range(len(anchors)):
        bx1, by1 = anchors[i][0]
        ax1, ay1 = anchors[i][1]
        for j in range(i + 1, len(anchors)):
            bx2, by2 = anchors[j][0]
            ax2, ay2 = anchors[j][1]
            bd = float(np.hypot(bx2 - bx1, by2 - by1))
            ad = float(np.hypot(ax2 - ax1, ay2 - ay1))
            if bd >= 80.0:
                ratios_all.append(ad / bd)
            bdy = abs(by2 - by1)
            ady = abs(ay2 - ay1)
            if bdy >= 80.0:
                ratios_y.append(ady / bdy)
    ratios = ratios_y if len(ratios_y) >= 3 else ratios_all
    if len(ratios) < 3:
        return None, len(anchors)
    med = float(np.median(ratios))
    spread = float(np.std(ratios))
    # Only trust a consistent uniform scaling signal (or very clear median).
    if spread > 0.35:
        return None, len(anchors)
    return round(med, 3), len(anchors)


def estimate_scale_from_profile(a_edges: np.ndarray, b_edges: np.ndarray) -> tuple[Optional[float], float, float]:
    """Compare vertical edge-energy profiles across candidate scale factors.

    Returns (best_scale, corr_at_1x, corr_at_best).
    """
    pa = gaussian_filter(a_edges.mean(axis=1), sigma=4.0)
    pb = gaussian_filter(b_edges.mean(axis=1), sigma=4.0)
    if pa.std() < 1e-3 or pb.std() < 1e-3:
        return None, 1.0, 1.0

    def corr(x: np.ndarray, y: np.ndarray) -> float:
        xs, ys = x - x.mean(), y - y.mean()
        d = float(np.linalg.norm(xs) * np.linalg.norm(ys))
        return float(np.dot(xs, ys) / d) if d > 1e-6 else 0.0

    c1 = corr(pa, pb)
    best_s, best_c = 1.0, c1
    n = len(pa)
    idx = np.arange(n, dtype=np.float32)
    for s in (0.65, 0.72, 0.80, 0.88, 1.15, 1.25, 1.35, 1.45, 1.60, 1.75):
        src_idx = idx / s
        valid = src_idx < (n - 1)
        if valid.sum() < n * 0.45:
            continue
        sampled = np.interp(src_idx[valid], idx, pa)
        c = corr(sampled, pb[valid])
        if c > best_c:
            best_s, best_c = s, c
    return best_s, c1, best_c


def detect_bottom_overlay_keyboard(rgb: np.ndarray, prev_rgb: Optional[np.ndarray] = None) -> int:
    """Heuristically detect an on-screen keyboard band at the bottom of a screenshot.

    Returns height in pixels of the suspected keyboard band, or 0 if none found.
    Keyboards tend to span full width, occupy 25-55% of height at the bottom,
    have a sharp horizontal top boundary, and have uniform row-by-row color/key density.
    """
    h, w = rgb.shape[:2]
    gray = to_gray(rgb)
    # Candidate top edge between 45% and 76% of screen height.
    row_diff = np.abs(np.diff(gray, axis=0)).mean(axis=1)
    y_lo, y_hi = int(h * 0.45), int(h * 0.76)
    window = row_diff[y_lo:y_hi]
    if window.size == 0:
        return 0
    best_rel = int(np.argmax(window))
    # np.diff[i] measures gray[i+1] - gray[i], so the band starts at i + 1.
    seam_top = y_lo + best_rel
    edge_y = seam_top + 1
    edge_strength = float(window[best_rel])
    if edge_strength < 18.0:
        return 0

    band = rgb[edge_y:, :]
    bh = h - edge_y
    if bh < int(h * 0.22):
        return 0

    # If we have a pre-keyboard shot, confirm this bottom band actually changed sharply.
    if prev_rgb is not None and prev_rgb.shape == rgb.shape:
        delta = np.abs(rgb[edge_y:, :].astype(np.int16) - prev_rgb[edge_y:, :].astype(np.int16)).max(axis=2)
        if float((delta > 15).mean()) < 0.55:
            return 0

    # Check horizontal uniformity of the top seam (keyboard spans whole screen width).
    seam = np.abs(gray[edge_y, :] - gray[seam_top, :])
    if float((seam > 10.0).mean()) < 0.70:
        return 0

    # Check key-grid texture: keyboards aren't solid blank color AND aren't noisy video.
    edges = edge_map(to_gray(band))
    ed = float((edges > 15.0).mean())
    row_vars = band.mean(axis=2).var(axis=1)
    # Periodic horizontal rows of keys produce moderate-to-high variance or crisp borders.
    if ed < 0.015 or ed > 0.35 or float(row_vars.mean()) < 15.0:
        return 0

    return bh


def _detect_media_region(a_rgb: np.ndarray, b_rgb: np.ndarray) -> Optional[tuple[int, int, int, int]]:
    """Detect a single large contiguous changed rectangle (e.g., video/GL player surface)."""
    if a_rgb.shape != b_rgb.shape:
        return None
    h, w = a_rgb.shape[:2]
    diff = np.abs(a_rgb.astype(np.int16) - b_rgb.astype(np.int16)).max(axis=2) > 18
    frac = float(diff.mean())
    if frac < 0.08 or frac > 0.80:
        return None
    ys, xs = np.where(diff)
    if ys.size == 0:
        return None
    y1, y2 = int(np.percentile(ys, 2)), int(np.percentile(ys, 98))
    x1, x2 = int(np.percentile(xs, 2)), int(np.percentile(xs, 98))
    bw, bh = x2 - x1, y2 - y1
    if bw < w * 0.45 or bh < h * 0.15:
        return None
    # Check that most changes are concentrated inside the bounding box.
    inside = diff[y1:y2, x1:x2]
    if inside.size == 0 or float(inside.mean()) < 0.50:
        return None
    return (x1, y1, x2, y2)


def _check_interactions(
    before: CaseArtifacts,
    after: CaseArtifacts,
    mode: str,
    cfg: CaseConfig,
    findings: list[Finding],
    metrics: dict[str, object],
) -> None:
    # 1) State / crash regressions.
    b_ok = before.state in ("up", "closed")
    a_ok = after.state in ("up", "closed")
    if b_ok and not a_ok:
        findings.append(
            Finding(FAIL, CAT_INTERACTION, f"App state regressed: {before.state!r} -> {after.state!r}")
        )
    elif not a_ok and after.state != before.state:
        findings.append(
            Finding(FAIL, CAT_INTERACTION, f"App failed to stay up: {after.state!r}")
        )

    # 2) New fatal crashes / abort signatures in log.
    new_fatals = sorted(set(after.fatal_signatures) - set(before.fatal_signatures))
    if new_fatals:
        findings.append(
            Finding(FAIL, CAT_INTERACTION, f"New fatal crash signature in log: {', '.join(new_fatals)}")
        )

    # 3) Probe CHECK lines (e.g. atl/probes/* log "CHECK ok" / "CHECK WRONG" / "CHECK FAIL").
    b_bad = [c for c in before.checks if c.status != "ok"]
    a_bad = [c for c in after.checks if c.status != "ok"]
    b_bad_set = {(c.status, c.detail) for c in b_bad}
    new_bad = [c for c in a_bad if (c.status, c.detail) not in b_bad_set]
    if new_bad:
        sample = "; ".join(f"{c.status} {c.detail}".strip() for c in new_bad[:3])
        findings.append(
            Finding(FAIL, CAT_INTERACTION, f"New failed probe CHECK(s): {len(new_bad)} ({sample})")
        )
    b_ok_count = sum(1 for c in before.checks if c.status == "ok")
    a_ok_count = sum(1 for c in after.checks if c.status == "ok")
    if b_ok_count > 0 and a_ok_count < b_ok_count and not new_bad:
        findings.append(
            Finding(
                FAIL,
                CAT_INTERACTION,
                f"Fewer passing probe CHECK lines: {b_ok_count} -> {a_ok_count}",
            )
        )
    if before.checks or after.checks:
        metrics["probe_checks_ok"] = f"{b_ok_count}->{a_ok_count}"
        metrics["probe_checks_bad"] = f"{len(b_bad)}->{len(a_bad)}"

    # 4) Click sequence regressions.
    if before.clicks:
        b_texts = [c.text for c in before.clicks]
        a_texts = [c.text for c in after.clicks]
        missing_clicks = [t for t in b_texts if t not in a_texts]
        if missing_clicks:
            findings.append(
                Finding(
                    FAIL,
                    CAT_INTERACTION,
                    f"Missing interaction click(s): {', '.join(missing_clicks[:3])}",
                )
            )
        elif len(after.clicks) < len(before.clicks):
            findings.append(
                Finding(
                    FAIL,
                    CAT_INTERACTION,
                    f"Fewer clicks completed: {len(before.clicks)} -> {len(after.clicks)}",
                )
            )

    # 5) Unresponsive tap detection (compare shot->tap1 and consecutive tap frames).
    if before.shot_path and after.shot_path and before.tap_paths and after.tap_paths:
        b_seq = [before.shot_path, *before.tap_paths]
        a_seq = [after.shot_path, *after.tap_paths]
        n = min(len(b_seq), len(a_seq))
        for i in range(n - 1):
            b_change = frame_motion_pct(b_seq[i], b_seq[i + 1], fuzz=12)
            a_change = frame_motion_pct(a_seq[i], a_seq[i + 1], fuzz=12)
            # Only flag when 'before' reacted clearly (>=2.5% pixels) and 'after' barely budged (<0.25%).
            if b_change >= 2.5 and a_change < 0.25:
                # Skip video-frame pairs at end of video case (handled below as frozen video).
                if mode == "video" and i >= n - 2:
                    continue
                findings.append(
                    Finding(
                        FAIL,
                        CAT_INTERACTION,
                        f"Tap step {i + 1} had no visible effect ({a_change:.2f}% px changed vs {b_change:.2f}% before)",
                        {"step": i + 1, "before_pct": round(b_change, 2), "after_pct": round(a_change, 2)},
                    )
                )

    # 6) Video motion & audio checks.
    if mode == "video":
        if len(before.tap_paths) >= 2 and len(after.tap_paths) >= 2:
            b_mot = frame_motion_pct(before.tap_paths[-2], before.tap_paths[-1], fuzz=12)
            a_mot = frame_motion_pct(after.tap_paths[-2], after.tap_paths[-1], fuzz=12)
            metrics["video_motion_pct"] = f"{b_mot:.2f}%->{a_mot:.2f}%"
            if b_mot >= cfg.motion_min_pct and a_mot < cfg.motion_min_pct * 0.5:
                findings.append(
                    Finding(
                        FAIL,
                        CAT_INTERACTION,
                        f"Video picture stopped moving ({a_mot:.2f}% changed vs {b_mot:.2f}% before)",
                    )
                )
        if before.audio_peak_db is not None and after.audio_peak_db is not None:
            metrics["audio_peak_db"] = f"{before.audio_peak_db:.1f}->{after.audio_peak_db:.1f}"
            if before.audio_peak_db > cfg.audio_min_db and after.audio_peak_db <= cfg.audio_min_db:
                findings.append(
                    Finding(
                        FAIL,
                        CAT_INTERACTION,
                        f"Video audio dropped to silence ({after.audio_peak_db:.1f} dB vs {before.audio_peak_db:.1f} dB before)",
                    )
                )

    # 7) New exception class (class name only; never raw log message).
    new_exc = sorted(set(after.exception_classes) - set(before.exception_classes))
    if new_exc and not a_ok:
        findings.append(
            Finding(WARN, CAT_INTERACTION, f"New exception class: {', '.join(new_exc[:3])}")
        )
    elif new_exc:
        metrics["new_exceptions"] = len(new_exc)


def _check_labels_and_geometry(
    before: CaseArtifacts,
    after: CaseArtifacts,
    w: int,
    h: int,
    mode: str,
    cfg: CaseConfig,
    findings: list[Finding],
    metrics: dict[str, object],
) -> None:
    shadow = cfg.shadow_offset
    b_labels = [lb for lb in before.labels if not is_ignored_label(lb.text, cfg.ignore_labels)]
    a_labels = [lb for lb in after.labels if not is_ignored_label(lb.text, cfg.ignore_labels)]

    # Expected labels (if configured explicitly).
    if cfg.expected_labels:
        a_texts = {lb.text for lb in a_labels}
        for want in cfg.expected_labels:
            if want not in a_texts:
                findings.append(Finding(FAIL, CAT_MISSING, f"Expected label missing: {want!r}"))

    if not b_labels and not a_labels:
        return

    # 1) Uniform scaling check via pairwise label-anchor distances.
    scale_est, n_anchors = estimate_scale_from_labels(b_labels, a_labels, shadow, h)
    if scale_est is not None:
        metrics["anchor_scale"] = scale_est
        metrics["matched_anchors"] = n_anchors
        if abs(scale_est - 1.0) > cfg.scale_tolerance:
            findings.append(
                Finding(
                    FAIL,
                    CAT_SCALING,
                    f"Layout scaled {scale_est:.2f}x relative to before ({n_anchors} matched anchors)",
                    {"scale": scale_est, "anchors": n_anchors},
                )
            )

    # 2) Label matching for clipping, truncation, shifts, overlap, missing content.
    def group_by_norm(items: list[Label]) -> dict[str, list[Label]]:
        g: dict[str, list[Label]] = {}
        for lb in items:
            g.setdefault(normalize_label_text(lb.text), []).append(lb)
        return g

    b_norm = group_by_norm(b_labels)
    a_norm = group_by_norm(a_labels)

    clipped_labels: list[str] = []
    shifted_labels: list[str] = []
    truncated_labels: list[str] = []
    missing_stable: list[str] = []
    dynamic_churn = 0

    for key, b_list in b_norm.items():
        if key in a_norm:
            a_list = a_norm[key]
            # Check exact 1-to-1 anchor movement and viewport clipping.
            if len(b_list) == 1 and len(a_list) == 1:
                bl, al = b_list[0], a_list[0]
                bx, by = bl.adjusted(shadow)
                ax, ay = al.adjusted(shadow)
                b_in = (0 <= bx <= w) and (0 <= by <= h)
                a_out = (ax < -2) or (ax > w + 2) or (ay < -2) or (ay > h + 2)
                is_chrome = (by < h * 0.14) or bool(ACTION_LABEL_RE.match(bl.text))
                if b_in and a_out and (mode == "static" or is_chrome):
                    clipped_labels.append(f"{al.text!r} ({bx},{by} -> {ax},{ay})")
                elif b_in and mode != "dynamic":
                    dist = float(np.hypot(ax - bx, ay - by))
                    if dist > cfg.max_shift_px:
                        shifted_labels.append(f"{al.text!r} moved {dist:.0f}px")
                # Truncation / ellipsis regression (e.g., "16:54:09" -> "16:54:...").
                if not ELLIPSIS_RE.search(bl.text) and ELLIPSIS_RE.search(al.text):
                    truncated_labels.append(f"{bl.text!r} -> {al.text!r}")
        else:
            # Check if an ellipsis-truncated version of this label exists in 'after'.
            bl = b_list[0]
            if len(bl.text) >= 5 and not ELLIPSIS_RE.search(bl.text):
                matched_trunc = None
                for al in a_labels:
                    if ELLIPSIS_RE.search(al.text):
                        prefix = ELLIPSIS_RE.sub("", al.text).strip()
                        if len(prefix) >= 3 and bl.text.startswith(prefix):
                            matched_trunc = al.text
                            break
                if matched_trunc:
                    truncated_labels.append(f"{bl.text!r} -> {matched_trunc!r}")
                    continue

            # Ignore expected dynamic content churn (timestamps, live feeds, view counts).
            if is_dynamic_text(bl.text):
                dynamic_churn += 1
                continue
            bx, by = bl.adjusted(shadow)
            if 0 <= bx <= w and 0 <= by <= h:
                if mode in ("dynamic", "video"):
                    # In dynamic feeds/videos, only treat top-bar chrome or known action/nav labels as stable.
                    # Scrollable live lists frequently hold long titles and creator names down to y=h.
                    in_top_bar = by < h * 0.14 and len(bl.text) <= 28
                    is_action = bool(ACTION_LABEL_RE.match(bl.text))
                    if in_top_bar or is_action:
                        missing_stable.append(bl.text)
                    else:
                        dynamic_churn += 1
                else:
                    missing_stable.append(bl.text)

    if dynamic_churn:
        metrics["dynamic_label_churn"] = dynamic_churn

    if clipped_labels:
        findings.append(
            Finding(
                FAIL,
                CAT_CLIPPING,
                f"Label(s) pushed outside viewport ({w}x{h}): {', '.join(clipped_labels[:4])}",
                {"clipped": clipped_labels},
            )
        )

    if truncated_labels:
        findings.append(
            Finding(
                FAIL,
                CAT_CLIPPING,
                f"Text truncated with ellipsis: {', '.join(truncated_labels[:4])}",
                {"truncated": truncated_labels},
            )
        )

    # Also detect brand-new visible truncation inside 'after' when before had no ellipsis at same spot.
    if missing_stable:
        # In static mode, missing >0 stable labels is a failure (tolerate single dynamic label only if >=50% chrome kept? No, static probes should keep labels).
        label_word = "chrome label(s)" if mode in ("dynamic", "video") else "label(s)"
        findings.append(
            Finding(
                FAIL,
                CAT_MISSING,
                f"Missing {len(missing_stable)} {label_word}: {', '.join(repr(t) for t in missing_stable[:4])}",
                {"missing": missing_stable},
            )
        )

    # Only report anchor shifts when it's not already explained by uniform scaling.
    if shifted_labels and (scale_est is None or abs(scale_est - 1.0) <= cfg.scale_tolerance):
        findings.append(
            Finding(
                FAIL if len(shifted_labels) >= 2 else WARN,
                CAT_LAYOUT,
                f"Label position shift(s): {', '.join(shifted_labels[:4])}",
                {"shifted": shifted_labels},
            )
        )

    # 3) Collapsed / overlapping distinct labels in 'after' that were separated in 'before'.
    # Uses stronger counter normalization so an existing label + accessibility description pair
    # (e.g. '111K' and 'like this video along with 111,098 other people') doesn't look newly collapsed.
    def label_overlaps(items: list[Label]) -> set[tuple[str, str]]:
        seen: set[tuple[str, str]] = set()
        vis = [lb for lb in items if 0 <= lb.adjusted(shadow)[1] <= h and len(lb.text) >= 2]
        for i in range(len(vis)):
            x1, y1 = vis[i].adjusted(shadow)
            t1 = normalize_overlap_key(vis[i].text)
            for j in range(i + 1, len(vis)):
                t2 = normalize_overlap_key(vis[j].text)
                if t1 == t2:
                    continue
                x2, y2 = vis[j].adjusted(shadow)
                if abs(x1 - x2) < 18 and abs(y1 - y2) < 12:
                    pair = (t1, t2) if t1 < t2 else (t2, t1)
                    seen.add(pair)
        return seen

    new_overlaps = sorted(label_overlaps(a_labels) - label_overlaps(b_labels))
    if new_overlaps:
        sample = ", ".join(f"{a!r}/{b!r}" for a, b in new_overlaps[:3])
        findings.append(
            Finding(FAIL, CAT_LAYOUT, f"Overlapping/collapsed labels in after: {sample}")
        )


def _check_keyboard_overlap(
    before: CaseArtifacts,
    after: CaseArtifacts,
    after_rgb: np.ndarray,
    w: int,
    h: int,
    cfg: CaseConfig,
    findings: list[Finding],
    metrics: dict[str, object],
) -> None:
    kbd_h = max(cfg.keyboard_height, after.keyboard_gap_px)
    source = "resize.log/config" if kbd_h > 0 else ""

    if kbd_h == 0 and after.tap_paths:
        prev_rgb = load_rgb(after.shot_path) if after.shot_path else None
        detected = detect_bottom_overlay_keyboard(after_rgb, prev_rgb=prev_rgb)
        if detected > 0:
            kbd_h = detected
            source = "detected overlay"

    if kbd_h <= 0:
        return

    metrics["keyboard_zone_px"] = kbd_h
    metrics["keyboard_source"] = source
    safe_bottom = h - kbd_h
    shadow = cfg.shadow_offset

    # Check action/interactive labels (or labels previously visible inside safe area) covered by keyboard.
    b_map = {normalize_label_text(lb.text): lb.adjusted(shadow) for lb in before.labels}
    covered: list[str] = []
    for lb in after.labels:
        ax, ay = lb.adjusted(shadow)
        if ay <= safe_bottom or ay > h:
            continue
        is_action = bool(ACTION_LABEL_RE.match(lb.text))
        was_visible = normalize_label_text(lb.text) in b_map
        # If the keyboard came from resize.log, ANY action or previously-safe label left in the gap is a bug.
        if is_action or (was_visible and before.keyboard_gap_px == 0 and after.keyboard_gap_px > 0):
            covered.append(f"{lb.text!r} (y={ay} > {safe_bottom})")
        elif is_action or (source == "detected overlay" and was_visible):
            covered.append(f"{lb.text!r} (y={ay} > {safe_bottom})")

    if covered:
        findings.append(
            Finding(
                FAIL,
                CAT_KEYBOARD,
                f"Content covered by keyboard zone ({source}, y>{safe_bottom}): {', '.join(covered[:4])}",
                {"keyboard_height": kbd_h, "safe_bottom": safe_bottom, "covered": covered},
            )
        )


def _check_initial_redraw(
    before: CaseArtifacts,
    after: CaseArtifacts,
    findings: list[Finding],
    metrics: dict[str, object],
) -> None:
    """Detect ATL's classic lost-redraw/clip-leak bug: shot.png incomplete until first tap.

    Only flags a regression when 'before' did NOT already have a blank initial shot (for example,
    apps launched with a short SECS=4 warmup followed by an s:BYTES wait tap).
    """
    if not after.shot_path or not after.tap_paths:
        return
    s0 = load_rgb(after.shot_path)
    s1 = load_rgb(after.tap_paths[0])
    if s0.shape != s1.shape:
        return
    c0 = quant_color_count(s0)
    c1 = quant_color_count(s1)
    e0 = float((edge_map(to_gray(s0)) > 12.0).mean())
    e1 = float((edge_map(to_gray(s1)) > 12.0).mean())

    # If before's shot.png was also blank/empty, this app intentionally waits after initial capture.
    if before.shot_path and before.tap_paths:
        bs0 = load_rgb(before.shot_path)
        bc0 = quant_color_count(bs0)
        be0 = float((edge_map(to_gray(bs0)) > 12.0).mean())
        if bc0 <= 4 or be0 < 0.005:
            return

    if c0 <= 4 and c1 >= 25:
        metrics["initial_redraw"] = f"blank({c0})->drawn({c1})"
        findings.append(
            Finding(
                FAIL,
                CAT_MISSING,
                f"First screen blank ({c0} colors) until first tap ({c1} colors): lost redraw",
            )
        )
    elif e0 < 0.005 and e1 > 0.03:
        metrics["initial_redraw"] = f"empty({e0:.3f})->drawn({e1:.3f})"
        findings.append(
            Finding(
                FAIL,
                CAT_MISSING,
                f"First screen nearly empty (edge density {e0:.3f}) until first tap ({e1:.3f}): lost redraw",
            )
        )


def compare_cases(
    name: str,
    before: CaseArtifacts,
    after: CaseArtifacts,
    cfg: Optional[CaseConfig] = None,
) -> CaseComparison:
    cfg = cfg or CaseConfig()
    mode = detect_mode(name, before, after, cfg)
    findings: list[Finding] = []
    metrics: dict[str, object] = {}

    apk_changed = (
        before.apk_prefix != "?"
        and after.apk_prefix != "?"
        and before.apk_prefix != after.apk_prefix
    )
    new_fills = len(after.fill_calls - before.fill_calls)
    if new_fills:
        metrics["new_fill_calls"] = new_fills
    if apk_changed:
        findings.append(
            Finding(
                WARN,
                CAT_DYNAMIC,
                f"APK changed between runs ({before.apk_prefix} -> {after.apk_prefix})",
            )
        )

    # Interaction checks run even if screenshots are missing.
    _check_interactions(before, after, mode, cfg, findings, metrics)

    # Check screenshot presence.
    b_shot = before.final_shot_path
    a_shot = after.final_shot_path
    if a_shot is None:
        findings.append(Finding(FAIL, CAT_MISSING, "After run has no valid screenshot"))
        return CaseComparison(
            name=name,
            mode=mode,
            status=FAIL,
            findings=findings,
            metrics=metrics,
            before_shot=b_shot,
            after_shot=None,
            before_state=before.state,
            after_state=after.state,
            apk_changed=apk_changed,
            new_fill_calls=new_fills,
        )
    if b_shot is None:
        findings.append(Finding(WARN, CAT_MISSING, "Before run has no valid screenshot; checking after only"))
        a_rgb = load_rgb(a_shot)
        ah, aw = a_rgb.shape[:2]
        ac = exact_color_count(a_rgb)
        if ac <= 2:
            findings.append(Finding(FAIL, CAT_MISSING, f"After screenshot is blank ({ac} colors)"))
        status = FAIL if any(f.severity == FAIL for f in findings) else (WARN if any(f.severity == WARN for f in findings) else PASS)
        return CaseComparison(
            name=name,
            mode=mode,
            status=status,
            findings=findings,
            metrics=metrics,
            before_shot=None,
            after_shot=a_shot,
            before_state=before.state,
            after_state=after.state,
            apk_changed=apk_changed,
            new_fill_calls=new_fills,
            after_size=(aw, ah),
        )

    b_rgb = load_rgb(b_shot)
    a_rgb = load_rgb(a_shot)
    bh, bw = b_rgb.shape[:2]
    ah, aw = a_rgb.shape[:2]
    metrics["resolution"] = f"{bw}x{bh}" if (bw, bh) == (aw, ah) else f"{bw}x{bh}->{aw}x{ah}"

    # Initial redraw check (shot.png vs tap1.png).
    if cfg.check_initial_redraw:
        _check_initial_redraw(before, after, findings, metrics)

    # Color / blankness check.
    bc = exact_color_count(b_rgb)
    ac = exact_color_count(a_rgb)
    metrics["colors"] = f"{bc}->{ac}"
    if bc > 8 and ac <= 2:
        findings.append(
            Finding(FAIL, CAT_MISSING, f"After screenshot is blank ({ac} colors vs {bc} before)")
        )
    elif bc >= 60 and ac < max(10, bc * 0.15):
        findings.append(
            Finding(FAIL, CAT_MISSING, f"Severe color drop ({ac} vs {bc} before): possible missing paint or content")
        )

    # Resolution mismatch (wrong scaling).
    if (bw, bh) != (aw, ah):
        findings.append(
            Finding(
                FAIL,
                CAT_SCALING,
                f"Screenshot resolution changed: {bw}x{bh} -> {aw}x{ah}",
            )
        )
        # Resize only for rough structural continuation; still check labels against after dims.
        a_cmp_rgb = np.asarray(Image.fromarray(a_rgb).resize((bw, bh), Image.Resampling.BILINEAR), dtype=np.uint8)
        w, h = aw, ah
    else:
        a_cmp_rgb = a_rgb
        w, h = bw, bh

    # Dynamic mask (explicit regions + auto-detected video/GL surface when in video mode).
    regions = list(cfg.dynamic_regions)
    if mode == "video" and not regions:
        auto_media = _detect_media_region(b_rgb, a_cmp_rgb)
        if auto_media is not None:
            regions.append(auto_media)
            metrics["auto_media_region"] = auto_media
    keep = mask_regions(b_rgb, regions) if regions else None

    b_gray = to_gray(b_rgb)
    a_gray = to_gray(a_cmp_rgb)
    b_edges = edge_map(b_gray)
    a_edges = edge_map(a_gray)

    # Raw pixel delta (informational only — NEVER used alone to fail!).
    px_diff = float((np.abs(b_rgb.astype(np.int16) - a_cmp_rgb.astype(np.int16)).max(axis=2) > 15).mean() * 100.0)
    metrics["px_diff_pct"] = round(px_diff, 2)

    ssim_val = global_ssim(b_gray, a_gray, keep=keep)
    metrics["ssim"] = round(ssim_val, 3)

    # Fast exact-match short-circuit for static screenshots with identical labels.
    grid_cos, missing_ratio, missing_cells = grid_content_correlation(b_edges, a_edges)
    metrics["edge_grid_cos"] = round(grid_cos, 3)
    metrics["missing_cells"] = missing_cells

    # Check top/bottom chrome bands (where static nav bars & titles live even in dynamic feeds).
    top_end = int(bh * 0.14)
    bot_start = int(bh * 0.88)
    top_ssim = global_ssim(b_gray[:top_end], a_gray[:top_end])
    bot_ssim = global_ssim(b_gray[bot_start:], a_gray[bot_start:])
    metrics["top_ssim"] = round(top_ssim, 3)
    metrics["bot_ssim"] = round(bot_ssim, 3)

    # Profile-based scaling check (catches scaling even when labels are absent or sparse!).
    prof_scale, corr_1x, corr_best = estimate_scale_from_profile(b_edges, a_edges)
    if (
        mode != "video"
        and prof_scale is not None
        and abs(prof_scale - 1.0) >= 0.15
        and corr_best > 0.72
        and (corr_best - corr_1x) >= 0.22
    ):
        metrics["profile_scale"] = prof_scale
        findings.append(
            Finding(
                FAIL,
                CAT_SCALING,
                f"Vertical layout profile appears scaled ~{prof_scale:.2f}x (corr {corr_1x:.2f} at 1x -> {corr_best:.2f} at {prof_scale:.2f}x)",
                {"scale": prof_scale, "corr_1x": round(corr_1x, 2), "corr_best": round(corr_best, 2)},
            )
        )

    # Label geometry checks (clipping, truncation, scaling, shifts, overlaps, missing chrome).
    _check_labels_and_geometry(before, after, w, h, mode, cfg, findings, metrics)

    # Keyboard overlap check.
    _check_keyboard_overlap(before, after, a_rgb, w, h, cfg, findings, metrics)

    # Structural image checks (skip blank if already flagged above).
    if ac > 2:
        if mode == "static":
            # In static mode, tolerate tiny AA/brightness jitter (ssim >= 0.90) while catching missing/broken layout.
            if missing_ratio >= 0.25 and missing_cells >= 2:
                findings.append(
                    Finding(
                        FAIL,
                        CAT_MISSING,
                        f"Missing visual content in {missing_cells} grid region(s) ({missing_ratio * 100:.0f}% of active area)",
                        {"missing_cells": missing_cells, "missing_ratio": round(missing_ratio, 2)},
                    )
                )
            # Only fail on global SSIM when we aren't already flagging uniform scaling or missing content.
            already_struct = any(f.category in (CAT_SCALING, CAT_MISSING) for f in findings)
            if ssim_val < 0.78 and not already_struct:
                findings.append(
                    Finding(
                        FAIL,
                        CAT_LAYOUT,
                        f"Significant structural visual change (SSIM {ssim_val:.2f}, edge grid cosine {grid_cos:.2f})",
                        {"ssim": round(ssim_val, 3), "edge_grid_cos": round(grid_cos, 3)},
                    )
                )
            elif 0.78 <= ssim_val < 0.90 and grid_cos < 0.88 and not already_struct:
                findings.append(
                    Finding(
                        WARN,
                        CAT_LAYOUT,
                        f"Moderate visual drift (SSIM {ssim_val:.2f}, edge grid cosine {grid_cos:.2f})",
                    )
                )
            # Right-edge button/content truncation check (e.g., Subscribe button pushed off right edge).
            right_x = int(bw * 0.82)
            b_right_edge = float((b_edges[:, right_x:] > 12.0).mean())
            a_right_edge = float((a_edges[:, right_x:] > 12.0).mean())
            bg_col = np.median(b_rgb.reshape(-1, 3), axis=0)
            b_right_fg = float((np.abs(b_rgb[:, right_x:].astype(np.int16) - bg_col).max(axis=2) > 25).mean())
            a_right_fg = float((np.abs(a_cmp_rgb[:, right_x:].astype(np.int16) - bg_col).max(axis=2) > 25).mean())
            right_edge_lost = b_right_edge >= 0.04 and a_right_edge < b_right_edge * 0.25
            right_fg_lost = b_right_fg >= 0.12 and a_right_fg < b_right_fg * 0.45
            if right_edge_lost or right_fg_lost:
                findings.append(
                    Finding(
                        FAIL,
                        CAT_CLIPPING,
                        f"Right-edge UI content disappeared (edge {a_right_edge:.3f}/{b_right_edge:.3f}, fg {a_right_fg:.2f}/{b_right_fg:.2f}): possible horizontal clipping",
                    )
                )
            # Bottom-edge chrome loss.
            b_bot_edge = float((b_edges[bot_start:, :] > 12.0).mean())
            a_bot_edge = float((a_edges[bot_start:, :] > 12.0).mean())
            if b_bot_edge >= 0.04 and a_bot_edge < b_bot_edge * 0.25 and not any(f.category == CAT_KEYBOARD for f in findings):
                findings.append(
                    Finding(
                        FAIL,
                        CAT_CLIPPING,
                        f"Bottom-edge content disappeared ({a_bot_edge:.3f} vs {b_bot_edge:.3f} edge density)",
                    )
                )
        elif mode == "dynamic":
            # Tolerate changed feed thumbnails/titles/clocks; still protect chrome bands & overall density!
            b_top_e = float((b_edges[:top_end] > 12.0).mean())
            a_top_e = float((a_edges[:top_end] > 12.0).mean())
            b_bot_e = float((b_edges[bot_start:] > 12.0).mean())
            a_bot_e = float((a_edges[bot_start:] > 12.0).mean())
            if b_top_e >= 0.03 and a_top_e < b_top_e * 0.25:
                findings.append(
                    Finding(FAIL, CAT_MISSING, f"Top chrome bar missing or blank (edge density {a_top_e:.3f} vs {b_top_e:.3f})")
                )
            if b_bot_e >= 0.03 and a_bot_e < b_bot_e * 0.25:
                findings.append(
                    Finding(FAIL, CAT_MISSING, f"Bottom chrome bar missing or blank (edge density {a_bot_e:.3f} vs {b_bot_e:.3f})")
                )
            # If overall content area dropped sharply compared to before, it's missing content (not feed churn).
            b_all_e = float((b_edges > 12.0).mean())
            a_all_e = float((a_edges > 12.0).mean())
            if b_all_e >= 0.03 and a_all_e < b_all_e * 0.30:
                findings.append(
                    Finding(FAIL, CAT_MISSING, f"Dynamic screen lost most visual content (edge density {a_all_e:.3f} vs {b_all_e:.3f})")
                )
            if not any(f.severity == FAIL for f in findings) and px_diff >= 3.0:
                findings.append(
                    Finding(
                        "INFO",
                        CAT_DYNAMIC,
                        f"Dynamic content changed ({px_diff:.1f}% px) while chrome & layout stayed intact",
                    )
                )
        elif mode == "video":
            # For animated/video/GL cases, verify frame isn't blank/collapsed and surrounding chrome stayed intact.
            b_all_e = float((b_edges > 12.0).mean())
            a_all_e = float((a_edges > 12.0).mean())
            if b_all_e >= 0.02 and a_all_e < b_all_e * 0.20:
                findings.append(
                    Finding(FAIL, CAT_MISSING, f"Animated/video screen lost visual content (edge density {a_all_e:.3f} vs {b_all_e:.3f})")
                )
            # If auto-detected media region leaves top/bottom chrome, verify chrome right edge / bottom didn't clip.
            if regions:
                ry1 = regions[0][1]
                ry2 = regions[0][3]
                if bh - ry2 >= 48:
                    b_sub = float((b_edges[ry2:, int(bw * 0.80):] > 12.0).mean())
                    a_sub = float((a_edges[ry2:, int(bw * 0.80):] > 12.0).mean())
                    if b_sub >= 0.04 and a_sub < b_sub * 0.25:
                        findings.append(
                            Finding(FAIL, CAT_CLIPPING, "Right-edge control below video disappeared (possible page-too-wide clipping)")
                        )
            if not any(f.severity == FAIL for f in findings) and px_diff >= 3.0:
                findings.append(
                    Finding(
                        "INFO",
                        CAT_DYNAMIC,
                        f"Video/animation frame changed ({px_diff:.1f}% px) as expected",
                    )
                )

    # Also check initial shot (before taps) for missing paint when both exist & differ from final shot.
    if (
        before.shot_path
        and after.shot_path
        and before.shot_path != b_shot
        and after.shot_path != a_shot
    ):
        b0 = load_rgb(before.shot_path)
        a0 = load_rgb(after.shot_path)
        if b0.shape == a0.shape:
            c_b0, c_a0 = exact_color_count(b0), exact_color_count(a0)
            if c_b0 > 8 and c_a0 <= 2:
                findings.append(
                    Finding(FAIL, CAT_MISSING, f"Initial shot.png blank ({c_a0} colors vs {c_b0} before)")
                )

    if any(f.severity == FAIL for f in findings):
        status = FAIL
    elif any(f.severity == WARN for f in findings):
        status = WARN
    else:
        status = PASS

    return CaseComparison(
        name=name,
        mode=mode,
        status=status,
        findings=findings,
        metrics=metrics,
        before_shot=b_shot,
        after_shot=a_shot,
        before_state=before.state,
        after_state=after.state,
        apk_changed=apk_changed,
        new_fill_calls=new_fills,
        before_size=(bw, bh),
        after_size=(aw, ah),
    )
