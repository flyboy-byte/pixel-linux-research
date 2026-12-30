"""Dynamic-tolerant visual and interaction regression analysis for ATL runs."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Optional

import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion, gaussian_filter, label, uniform_filter

from artifacts import CaseArtifacts, Label

CLOCK_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?\b", re.I)
REL_TIME_RE = re.compile(
    r"\b\d+\s*(?:s|sec|secs|second|seconds|m|min|mins|minute|minutes|h|hr|hrs|hour|hours|d|day|days|w|wk|wks|week|weeks|mo|month|months|y|yr|yrs|year|years)\s+ago\b",
    re.I,
)
COUNT_RE = re.compile(r"\b\d+(?:[.,]\d+)?\s*[KMB]?\s*(?:watching|views?|likes?|subscribers?|subs?|comments?|results?)\b", re.I)
DATE_RE = re.compile(r"\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{1,2}(?:,\s*\d{4})?\b", re.I)
HISTORY_COUNT_RE = re.compile(r"\(\d+\)")
NUM_RE = re.compile(r"\b\d[\d,]*\b")
ELLIPSIS_RE = re.compile(r"(?:\.{3}|…)\s*$")
ACTION_LABEL_RE = re.compile(
    r"^(?:ok|cancel|save|send|submit|done|next|apply|search|stage|reset|retry|confirm|delete|close|continue|sign in|log in|login|add|create|post|reply|home|explore|subscriptions|library|settings|you|menu|subscribe|details)$",
    re.I,
)
KNOWN_DYNAMIC_NAMES = re.compile(r"(?:newpipe|youtube-home|youtube-search|feed|list|clock|calendar)", re.I)
KNOWN_ANIMATED_NAMES = re.compile(r"(?:gles3|glmark|youtube-video|video|player|anim)", re.I)

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"
CAT_LAYOUT = "layout_breakage"
CAT_MISSING = "missing_content"
CAT_CLIPPING = "clipping"
CAT_SCALING = "wrong_scaling"
CAT_KEYBOARD = "keyboard_overlap"
CAT_INTERACTION = "failed_interaction"
CAT_DYNAMIC = "dynamic_tolerated"


@dataclass
class Finding:
    severity: str
    category: str
    message: str
    evidence: dict[str, object] = field(default_factory=dict)


@dataclass
class CaseConfig:
    mode: str = "auto"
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
    status: str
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


def _pack_unique_colors(arr: np.ndarray) -> int:
    packed = (arr[:, 0].astype(np.uint32) << 16) | (arr[:, 1].astype(np.uint32) << 8) | arr[:, 2].astype(np.uint32)
    return int(np.unique(packed).size)


def quant_color_count(rgb: np.ndarray, step: int = 8) -> int:
    return _pack_unique_colors((rgb // step).reshape(-1, 3))


def exact_color_count(rgb: np.ndarray) -> int:
    flat = rgb.reshape(-1, 3)
    return _pack_unique_colors(flat[::2] if flat.shape[0] > 2_000_000 else flat)


def to_gray(rgb: np.ndarray) -> np.ndarray:
    return 0.299 * rgb[..., 0].astype(np.float32) + 0.587 * rgb[..., 1].astype(np.float32) + 0.114 * rgb[..., 2].astype(np.float32)


def edge_map(gray: np.ndarray) -> np.ndarray:
    gx = np.zeros_like(gray)
    gy = np.zeros_like(gray)
    gx[:, 1:-1] = np.abs(gray[:, 2:] - gray[:, :-2]) * 0.5
    gy[1:-1, :] = np.abs(gray[2:, :] - gray[:-2, :]) * 0.5
    return np.hypot(gx, gy)


def mask_regions(shape: tuple[int, ...], regions: list[tuple[int, int, int, int]]) -> np.ndarray:
    h, w = shape[:2]
    keep = np.ones((h, w), dtype=bool)
    for x1, y1, x2, y2 in regions:
        cx1, cy1, cx2, cy2 = max(0, min(w, x1)), max(0, min(h, y1)), max(0, min(w, x2)), max(0, min(h, y2))
        if cx2 > cx1 and cy2 > cy1:
            keep[cy1:cy2, cx1:cx2] = False
    return keep


def global_ssim(a_gray: np.ndarray, b_gray: np.ndarray, keep: Optional[np.ndarray] = None) -> float:
    c1, c2, win = (0.01 * 255.0) ** 2, (0.03 * 255.0) ** 2, 11
    mu1, mu2 = uniform_filter(a_gray, win), uniform_filter(b_gray, win)
    mu1_sq, mu2_sq, mu1_mu2 = mu1 * mu1, mu2 * mu2, mu1 * mu2
    sig1_sq = np.maximum(0.0, uniform_filter(a_gray * a_gray, win) - mu1_sq)
    sig2_sq = np.maximum(0.0, uniform_filter(b_gray * b_gray, win) - mu2_sq)
    sig12 = uniform_filter(a_gray * b_gray, win) - mu1_mu2
    smap = ((2.0 * mu1_mu2 + c1) * (2.0 * sig12 + c2)) / np.maximum((mu1_sq + mu2_sq + c1) * (sig1_sq + sig2_sq + c2), 1e-6)
    return float(smap[keep].mean() if keep is not None and keep.any() else smap.mean())


def grid_content_correlation(a_edges: np.ndarray, b_edges: np.ndarray, rows: int = 10, cols: int = 6) -> tuple[float, float, int]:
    def grid(edges: np.ndarray) -> np.ndarray:
        h, w = edges.shape
        g = np.zeros((rows, cols), dtype=np.float32)
        for r in range(rows):
            for c in range(cols):
                cell = edges[(r * h) // rows : ((r + 1) * h) // rows, (c * w) // cols : ((c + 1) * w) // cols]
                if cell.size:
                    g[r, c] = float((cell > 12.0).mean())
        return g

    ga, gb = grid(a_edges), grid(b_edges)
    na, nb = float(np.linalg.norm(ga)), float(np.linalg.norm(gb))
    if na < 1e-5 and nb < 1e-5:
        return 1.0, 0.0, 0
    if na < 1e-5 or nb < 1e-5:
        return 0.0, 1.0 if nb < 1e-5 else 0.0, int((ga > 0.05).sum()) if nb < 1e-5 else 0
    cos = float(np.dot(ga.ravel(), gb.ravel()) / (na * nb))
    active = ga > 0.06
    if not active.any():
        return cos, 0.0, 0
    missing = int((active & (gb < ga * 0.25) & ((ga - gb) > 0.05)).sum())
    return cos, missing / int(active.sum()), missing


def find_changed_regions(
    b_rgb: np.ndarray,
    a_rgb: np.ndarray,
    keep: Optional[np.ndarray] = None,
    thr: int = 25,
    kernel: int = 7,
    min_pct: float = 0.8,
) -> list[dict[str, object]]:
    """Find contiguous strongly-changed regions while ignoring thin 1-2px jitter/AA."""
    diff = np.abs(a_rgb.astype(np.int16) - b_rgb.astype(np.int16)).max(axis=2) > thr
    if keep is not None:
        diff &= keep
    core = binary_erosion(diff, structure=np.ones((kernel, kernel), dtype=bool))
    if not core.any():
        return []
    lbl, count = label(core)
    counts = np.bincount(lbl.ravel())
    counts[0] = 0
    h, w = diff.shape
    pad = kernel // 2
    regions: list[dict[str, object]] = []
    for idx in np.argsort(counts)[::-1][:5]:
        if counts[idx] == 0:
            break
        ys, xs = np.where(lbl == idx)
        x1, y1 = max(0, int(xs.min()) - pad), max(0, int(ys.min()) - pad)
        x2, y2 = min(w, int(xs.max()) + pad + 1), min(h, int(ys.max()) + pad + 1)
        area_pct = float(diff[y1:y2, x1:x2].sum()) / (h * w) * 100.0
        if area_pct < min_pct:
            continue
        after_std = float(a_rgb[y1:y2, x1:x2].std())
        regions.append({"box": [x1, y1, x2, y2], "area_pct": round(area_pct, 2), "flat_after": after_std < 8.0})
    return regions


def normalize_label_text(text: str) -> str:
    t = CLOCK_RE.sub("<TIME>", text.strip())
    t = REL_TIME_RE.sub("<AGO>", t)
    t = DATE_RE.sub("<DATE>", t)
    t = COUNT_RE.sub("<COUNT>", t)
    return re.sub(r"\s+", " ", HISTORY_COUNT_RE.sub("(<N>)", t))


def normalize_overlap_key(text: str) -> str:
    return NUM_RE.sub("<NUM>", normalize_label_text(text))


def is_dynamic_text(text: str) -> bool:
    norm = normalize_label_text(text)
    return any(tok in norm for tok in ("<TIME>", "<AGO>", "<DATE>", "<COUNT>", "(<N>)"))


def frame_motion_pct(path_a: Path, path_b: Path, fuzz: int = 12) -> float:
    a, b = load_rgb(path_a).astype(np.int16), load_rgb(path_b).astype(np.int16)
    return 100.0 if a.shape != b.shape else float((np.abs(a - b).max(axis=2) > fuzz).mean() * 100.0)


def detect_mode(name: str, before: CaseArtifacts, cfg: CaseConfig) -> str:
    if cfg.mode != "auto":
        return cfg.mode
    if KNOWN_ANIMATED_NAMES.search(name):
        return "video"
    if KNOWN_DYNAMIC_NAMES.search(name):
        return "dynamic"
    if (
        before.audio_peak_db is not None
        and before.audio_peak_db > cfg.audio_min_db
        and len(before.tap_paths) >= 2
        and frame_motion_pct(before.tap_paths[-2], before.tap_paths[-1]) >= cfg.motion_min_pct
    ):
        return "video"
    return "static"


def estimate_scale_from_labels(
    before_labels: list[Label], after_labels: list[Label], shadow: int, h: int
) -> tuple[Optional[float], int]:
    def index(items: list[Label]) -> dict[str, list[tuple[int, int]]]:
        out: dict[str, list[tuple[int, int]]] = {}
        for lb in items:
            key = normalize_label_text(lb.text)
            x, y = lb.adjusted(shadow)
            if 0 <= y <= h * 1.5 and len(key) >= 2:
                out.setdefault(key, []).append((x, y))
        return out

    b_map, a_map = index(before_labels), index(after_labels)
    anchors = [(bp[0], a_map[k][0]) for k, bp in b_map.items() if len(bp) == 1 and len(a_map.get(k, ())) == 1][:25]
    if len(anchors) < 3:
        return None, len(anchors)
    ratios_y, ratios_all = [], []
    for i in range(len(anchors)):
        (bx1, by1), (ax1, ay1) = anchors[i]
        for j in range(i + 1, len(anchors)):
            (bx2, by2), (ax2, ay2) = anchors[j]
            bd = float(np.hypot(bx2 - bx1, by2 - by1))
            if bd >= 80.0:
                ratios_all.append(float(np.hypot(ax2 - ax1, ay2 - ay1)) / bd)
            if abs(by2 - by1) >= 80.0:
                ratios_y.append(abs(ay2 - ay1) / abs(by2 - by1))
    ratios = ratios_y if len(ratios_y) >= 3 else ratios_all
    if len(ratios) < 3 or float(np.std(ratios)) > 0.35:
        return None, len(anchors)
    return round(float(np.median(ratios)), 3), len(anchors)


def estimate_scale_from_profile(a_edges: np.ndarray, b_edges: np.ndarray) -> tuple[Optional[float], float, float]:
    pa = gaussian_filter(a_edges.mean(axis=1), sigma=4.0)
    pb = gaussian_filter(b_edges.mean(axis=1), sigma=4.0)
    if pa.std() < 1e-3 or pb.std() < 1e-3:
        return None, 1.0, 1.0

    def corr(x: np.ndarray, y: np.ndarray) -> float:
        xs, ys = x - x.mean(), y - y.mean()
        d = float(np.linalg.norm(xs) * np.linalg.norm(ys))
        return float(np.dot(xs, ys) / d) if d > 1e-6 else 0.0

    c1, best_s, best_c = corr(pa, pb), 1.0, corr(pa, pb)
    n = len(pa)
    idx = np.arange(n, dtype=np.float32)
    for s in (0.65, 0.72, 0.80, 0.88, 1.15, 1.25, 1.35, 1.45, 1.60, 1.75):
        src = idx / s
        valid = src < (n - 1)
        if valid.sum() >= n * 0.45:
            c = corr(np.interp(src[valid], idx, pa), pb[valid])
            if c > best_c:
                best_s, best_c = s, c
    return best_s, c1, best_c


def detect_bottom_overlay_keyboard(rgb: np.ndarray, prev_rgb: Optional[np.ndarray] = None) -> int:
    """Heuristically detect a full-width on-screen keyboard band at the bottom of the screen."""
    h = rgb.shape[0]
    gray = to_gray(rgb)
    row_diff = np.abs(np.diff(gray, axis=0)).mean(axis=1)
    y_lo, y_hi = int(h * 0.45), int(h * 0.76)
    window = row_diff[y_lo:y_hi]
    if window.size == 0:
        return 0
    best_rel = int(np.argmax(window))
    # np.diff[i] = gray[i+1] - gray[i], so the keyboard band starts at seam_top + 1.
    seam_top = y_lo + best_rel
    edge_y = seam_top + 1
    bh = h - edge_y
    if float(window[best_rel]) < 18.0 or bh < int(h * 0.22):
        return 0
    if prev_rgb is not None and prev_rgb.shape == rgb.shape:
        delta = np.abs(rgb[edge_y:].astype(np.int16) - prev_rgb[edge_y:].astype(np.int16)).max(axis=2)
        if float((delta > 15).mean()) < 0.55:
            return 0
    if float((np.abs(gray[edge_y] - gray[seam_top]) > 10.0).mean()) < 0.70:
        return 0
    band = rgb[edge_y:]
    ed = float((edge_map(to_gray(band)) > 15.0).mean())
    if ed < 0.015 or ed > 0.35 or float(band.mean(axis=2).var(axis=1).mean()) < 15.0:
        return 0
    return bh


def _detect_media_region(a_rgb: np.ndarray, b_rgb: np.ndarray) -> Optional[tuple[int, int, int, int]]:
    if a_rgb.shape != b_rgb.shape:
        return None
    h, w = a_rgb.shape[:2]
    diff = np.abs(a_rgb.astype(np.int16) - b_rgb.astype(np.int16)).max(axis=2) > 18
    frac = float(diff.mean())
    if not (0.08 <= frac <= 0.80):
        return None
    ys, xs = np.where(diff)
    y1, y2 = int(np.percentile(ys, 2)), int(np.percentile(ys, 98))
    x1, x2 = int(np.percentile(xs, 2)), int(np.percentile(xs, 98))
    if (x2 - x1) < w * 0.45 or (y2 - y1) < h * 0.15 or float(diff[y1:y2, x1:x2].mean()) < 0.50:
        return None
    return (x1, y1, x2, y2)


def _check_interactions(
    before: CaseArtifacts, after: CaseArtifacts, mode: str, cfg: CaseConfig, findings: list[Finding], metrics: dict[str, object]
) -> None:
    b_ok, a_ok = before.state in ("up", "closed"), after.state in ("up", "closed")
    if b_ok and not a_ok:
        findings.append(Finding(FAIL, CAT_INTERACTION, f"App state regressed: {before.state!r} -> {after.state!r}"))
    elif not a_ok and after.state != before.state:
        findings.append(Finding(FAIL, CAT_INTERACTION, f"App failed to stay up: {after.state!r}"))

    new_fatals = sorted(set(after.fatal_signatures) - set(before.fatal_signatures))
    if new_fatals:
        findings.append(Finding(FAIL, CAT_INTERACTION, f"New fatal crash signature in log: {', '.join(new_fatals)}"))

    b_bad = [c for c in before.checks if c.status != "ok"]
    a_bad = [c for c in after.checks if c.status != "ok"]
    b_bad_set = {(c.status, c.detail) for c in b_bad}
    new_bad = [c for c in a_bad if (c.status, c.detail) not in b_bad_set]
    b_ok_n = sum(1 for c in before.checks if c.status == "ok")
    a_ok_n = sum(1 for c in after.checks if c.status == "ok")
    if new_bad:
        sample = "; ".join(f"{c.status} {c.detail}".strip() for c in new_bad[:3])
        findings.append(Finding(FAIL, CAT_INTERACTION, f"New failed probe CHECK(s): {len(new_bad)} ({sample})"))
    elif b_ok_n > 0 and a_ok_n < b_ok_n:
        findings.append(Finding(FAIL, CAT_INTERACTION, f"Fewer passing probe CHECK lines: {b_ok_n} -> {a_ok_n}"))
    if before.checks or after.checks:
        metrics["probe_checks_ok"] = f"{b_ok_n}->{a_ok_n}"
        metrics["probe_checks_bad"] = f"{len(b_bad)}->{len(a_bad)}"

    if before.clicks:
        a_texts = {c.text for c in after.clicks}
        missing_clicks = [c.text for c in before.clicks if c.text not in a_texts]
        if missing_clicks:
            findings.append(Finding(FAIL, CAT_INTERACTION, f"Missing interaction click(s): {', '.join(missing_clicks[:3])}"))
        elif len(after.clicks) < len(before.clicks):
            findings.append(Finding(FAIL, CAT_INTERACTION, f"Fewer clicks completed: {len(before.clicks)} -> {len(after.clicks)}"))

    if before.shot_path and after.shot_path and before.tap_paths and after.tap_paths:
        b_seq, a_seq = [before.shot_path, *before.tap_paths], [after.shot_path, *after.tap_paths]
        n = min(len(b_seq), len(a_seq))
        for i in range(n - 1):
            if mode == "video" and i >= n - 2:
                continue
            bc, ac = frame_motion_pct(b_seq[i], b_seq[i + 1]), frame_motion_pct(a_seq[i], a_seq[i + 1])
            if bc >= 2.5 and ac < 0.25:
                # In dynamic multi-step runs, a small tail delta on the final wait/settle step
                # often finishes during the previous navigation step (e.g. async feed/ad load).
                if (
                    mode == "dynamic"
                    and i == n - 2
                    and i >= 1
                    and bc < 10.0
                    and a_ok
                    and not (before.clicks and len(after.clicks) < len(before.clicks))
                    and frame_motion_pct(a_seq[i - 1], a_seq[i]) >= 10.0
                ):
                    metrics["early_settled_step"] = i + 1
                    continue
                findings.append(
                    Finding(FAIL, CAT_INTERACTION, f"Tap step {i + 1} had no visible effect ({ac:.2f}% px changed vs {bc:.2f}% before)",
                            {"step": i + 1, "before_pct": round(bc, 2), "after_pct": round(ac, 2)})
                )

    if mode == "video":
        if len(before.tap_paths) >= 2 and len(after.tap_paths) >= 2:
            bm, am = frame_motion_pct(before.tap_paths[-2], before.tap_paths[-1]), frame_motion_pct(after.tap_paths[-2], after.tap_paths[-1])
            metrics["video_motion_pct"] = f"{bm:.2f}%->{am:.2f}%"
            if bm >= cfg.motion_min_pct and am < cfg.motion_min_pct * 0.5:
                findings.append(Finding(FAIL, CAT_INTERACTION, f"Video picture stopped moving ({am:.2f}% changed vs {bm:.2f}% before)"))
        if before.audio_peak_db is not None and after.audio_peak_db is not None:
            metrics["audio_peak_db"] = f"{before.audio_peak_db:.1f}->{after.audio_peak_db:.1f}"
            if before.audio_peak_db > cfg.audio_min_db and after.audio_peak_db <= cfg.audio_min_db:
                findings.append(Finding(FAIL, CAT_INTERACTION, f"Video audio dropped to silence ({after.audio_peak_db:.1f} dB vs {before.audio_peak_db:.1f} dB before)"))

    new_exc = sorted(set(after.exception_classes) - set(before.exception_classes))
    if new_exc and not a_ok:
        findings.append(Finding(WARN, CAT_INTERACTION, f"New exception class: {', '.join(new_exc[:3])}"))
    elif new_exc:
        metrics["new_exceptions"] = len(new_exc)


def _local_region_unchanged(
    b_rgb: np.ndarray, a_rgb: np.ndarray, x: int, y: int, pad_y: int = 28
) -> bool:
    """Return True when pixels in the horizontal band around a label are virtually identical."""
    if b_rgb.shape != a_rgb.shape:
        return False
    h = b_rgb.shape[0]
    y1, y2 = max(0, y - pad_y), min(h, y + pad_y)
    if y2 <= y1:
        return False
    bs, as_ = b_rgb[y1:y2], a_rgb[y1:y2]
    px_diff = float((np.abs(as_.astype(np.int16) - bs.astype(np.int16)).max(axis=2) > 15).mean() * 100.0)
    if px_diff >= 0.5:
        return False
    return global_ssim(to_gray(bs), to_gray(as_)) >= 0.985


def _check_labels_and_geometry(
    before: CaseArtifacts,
    after: CaseArtifacts,
    w: int,
    h: int,
    mode: str,
    cfg: CaseConfig,
    findings: list[Finding],
    metrics: dict[str, object],
    b_rgb: Optional[np.ndarray] = None,
    a_rgb: Optional[np.ndarray] = None,
) -> None:
    shadow = cfg.shadow_offset
    keep_lb = lambda lb: not any(re.search(pat, lb.text) for pat in cfg.ignore_labels)
    b_labels = [lb for lb in before.labels if keep_lb(lb)]
    a_labels = [lb for lb in after.labels if keep_lb(lb)]
    if cfg.expected_labels:
        a_texts = {lb.text for lb in a_labels}
        for want in cfg.expected_labels:
            if want not in a_texts:
                findings.append(Finding(FAIL, CAT_MISSING, f"Expected label missing: {want!r}"))
    if not b_labels and not a_labels:
        return

    scale_est, n_anchors = estimate_scale_from_labels(b_labels, a_labels, shadow, h)
    if scale_est is not None:
        metrics["anchor_scale"], metrics["matched_anchors"] = scale_est, n_anchors
        if abs(scale_est - 1.0) > cfg.scale_tolerance:
            findings.append(Finding(FAIL, CAT_SCALING, f"Layout scaled {scale_est:.2f}x relative to before ({n_anchors} matched anchors)",
                                    {"scale": scale_est, "anchors": n_anchors}))

    def group(items: list[Label]) -> dict[str, list[Label]]:
        g: dict[str, list[Label]] = {}
        for lb in items:
            g.setdefault(normalize_label_text(lb.text), []).append(lb)
        return g

    b_norm, a_norm = group(b_labels), group(a_labels)
    clipped, shifted, truncated, missing = [], [], [], []
    dynamic_churn = 0
    stale_label_dumps = 0
    for key, b_list in b_norm.items():
        if key in a_norm:
            if len(b_list) == 1 and len(a_norm[key]) == 1:
                bl, al = b_list[0], a_norm[key][0]
                bx, by = bl.adjusted(shadow)
                ax, ay = al.adjusted(shadow)
                b_in = (0 <= bx <= w) and (0 <= by <= h)
                a_out = (ax < -2) or (ax > w + 2) or (ay < -2) or (ay > h + 2)
                is_chrome = (by < h * 0.10) or bool(ACTION_LABEL_RE.match(bl.text))
                if b_in and a_out and (mode == "static" or is_chrome):
                    clipped.append(f"{al.text!r} ({bx},{by} -> {ax},{ay})")
                elif b_in and mode != "dynamic":
                    dist = float(np.hypot(ax - bx, ay - by))
                    if dist > cfg.max_shift_px:
                        shifted.append(f"{al.text!r} moved {dist:.0f}px")
                if not ELLIPSIS_RE.search(bl.text) and ELLIPSIS_RE.search(al.text):
                    truncated.append(f"{bl.text!r} -> {al.text!r}")
            continue
        bl = b_list[0]
        if len(bl.text) >= 5 and not ELLIPSIS_RE.search(bl.text):
            trunc = next((al.text for al in a_labels if ELLIPSIS_RE.search(al.text)
                          and len(ELLIPSIS_RE.sub("", al.text).strip()) >= 3
                          and bl.text.startswith(ELLIPSIS_RE.sub("", al.text).strip())), None)
            if trunc:
                truncated.append(f"{bl.text!r} -> {trunc!r}")
                continue
        if is_dynamic_text(bl.text):
            dynamic_churn += 1
            continue
        bx, by = bl.adjusted(shadow)
        if 0 <= bx <= w and 0 <= by <= h:
            is_top_chrome = (by < h * 0.10 and len(bl.text) <= 28)
            if mode in ("dynamic", "video") and not (is_top_chrome or ACTION_LABEL_RE.match(bl.text)):
                dynamic_churn += 1
            elif (
                mode in ("dynamic", "video")
                and b_rgb is not None
                and a_rgb is not None
                and _local_region_unchanged(b_rgb, a_rgb, bx, by)
            ):
                # Partial/async labels dump omitted text whose pixels are still visibly identical.
                stale_label_dumps += 1
            else:
                missing.append(bl.text)

    if dynamic_churn:
        metrics["dynamic_label_churn"] = dynamic_churn
    if stale_label_dumps:
        metrics["stale_label_dumps"] = stale_label_dumps
    if clipped:
        findings.append(Finding(FAIL, CAT_CLIPPING, f"Label(s) pushed outside viewport ({w}x{h}): {', '.join(clipped[:4])}", {"clipped": clipped}))
    if truncated:
        findings.append(Finding(FAIL, CAT_CLIPPING, f"Text truncated with ellipsis: {', '.join(truncated[:4])}", {"truncated": truncated}))
    if missing:
        kind = "chrome label(s)" if mode in ("dynamic", "video") else "label(s)"
        findings.append(Finding(FAIL, CAT_MISSING, f"Missing {len(missing)} {kind}: {', '.join(repr(t) for t in missing[:4])}", {"missing": missing}))
    if shifted and (scale_est is None or abs(scale_est - 1.0) <= cfg.scale_tolerance):
        findings.append(Finding(FAIL if len(shifted) >= 2 else WARN, CAT_LAYOUT, f"Label position shift(s): {', '.join(shifted[:4])}", {"shifted": shifted}))

    def overlaps(items: list[Label]) -> set[tuple[str, str]]:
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
                    seen.add((t1, t2) if t1 < t2 else (t2, t1))
        return seen

    new_overlaps = sorted(overlaps(a_labels) - overlaps(b_labels))
    if new_overlaps:
        findings.append(Finding(FAIL, CAT_LAYOUT, f"Overlapping/collapsed labels in after: {', '.join(f'{a!r}/{b!r}' for a, b in new_overlaps[:3])}"))


def _check_keyboard_overlap(
    before: CaseArtifacts, after: CaseArtifacts, after_rgb: np.ndarray, h: int, cfg: CaseConfig, findings: list[Finding], metrics: dict[str, object]
) -> int:
    kbd_h = max(cfg.keyboard_height, after.keyboard_gap_px)
    source = "resize.log/config" if kbd_h > 0 else ""
    if kbd_h == 0 and after.tap_paths:
        detected = detect_bottom_overlay_keyboard(after_rgb, load_rgb(after.shot_path) if after.shot_path else None)
        if detected > 0:
            kbd_h, source = detected, "detected overlay"
    if kbd_h <= 0:
        return 0
    metrics["keyboard_zone_px"], metrics["keyboard_source"] = kbd_h, source
    safe_bottom = h - kbd_h
    b_keys = {normalize_label_text(lb.text) for lb in before.labels}
    covered = []
    for lb in after.labels:
        _, ay = lb.adjusted(cfg.shadow_offset)
        if safe_bottom < ay <= h and (ACTION_LABEL_RE.match(lb.text) or normalize_label_text(lb.text) in b_keys):
            covered.append(f"{lb.text!r} (y={ay} > {safe_bottom})")
    if covered:
        findings.append(Finding(FAIL, CAT_KEYBOARD, f"Content covered by keyboard zone ({source}, y>{safe_bottom}): {', '.join(covered[:4])}",
                                {"keyboard_height": kbd_h, "safe_bottom": safe_bottom, "covered": covered}))
    return kbd_h


def _check_initial_redraw(
    before: CaseArtifacts, after: CaseArtifacts, mode: str, findings: list[Finding], metrics: dict[str, object]
) -> None:
    if not after.shot_path or not after.tap_paths:
        return
    s0, s1 = load_rgb(after.shot_path), load_rgb(after.tap_paths[0])
    if s0.shape != s1.shape:
        return
    bs0 = load_rgb(before.shot_path) if (before.shot_path and before.tap_paths) else None
    before_blank = False
    if bs0 is not None:
        before_blank = quant_color_count(bs0) <= 4 or float((edge_map(to_gray(bs0)) > 12.0).mean()) < 0.005
    c0, c1 = quant_color_count(s0), quant_color_count(s1)
    e0, e1 = float((edge_map(to_gray(s0)) > 12.0).mean()), float((edge_map(to_gray(s1)) > 12.0).mean())
    if c0 <= 4 and c1 >= 25:
        if before_blank:
            return
        if mode in ("dynamic", "video"):
            # Heavy network/video apps often take longer than initial SECS to draw shot.png;
            # flag as WARN (timing race) unless the final screen also fails.
            metrics["warmup_shot_blank"] = f"blank({c0})->drawn({c1})"
            findings.append(Finding(WARN, CAT_DYNAMIC, f"Warmup shot.png still blank ({c0} colors) before first tap ({c1} colors)"))
            return
        metrics["initial_redraw"] = f"blank({c0})->drawn({c1})"
        findings.append(Finding(FAIL, CAT_MISSING, f"First screen blank ({c0} colors) until first tap ({c1} colors): lost redraw"))
        return
    if e0 < 0.005 and e1 > 0.03:
        if before_blank:
            return
        if mode in ("dynamic", "video"):
            metrics["warmup_shot_blank"] = f"empty({e0:.3f})->drawn({e1:.3f})"
            findings.append(Finding(WARN, CAT_DYNAMIC, f"Warmup shot.png nearly empty ({e0:.3f}) before first tap ({e1:.3f})"))
            return
        metrics["initial_redraw"] = f"empty({e0:.3f})->drawn({e1:.3f})"
        findings.append(Finding(FAIL, CAT_MISSING, f"First screen nearly empty (edge density {e0:.3f}) until first tap ({e1:.3f}): lost redraw"))
        return
    # Static multi-step runs can have a half-drawn initial screen (clip leak / lost redraw)
    # that looks fine after the first tap forces a redraw.
    if mode == "static" and bs0 is not None and not before_blank and bs0.shape == s0.shape:
        b_edges = edge_map(to_gray(bs0))
        a_edges = edge_map(to_gray(s0))
        cos, missing_ratio, missing_cells = grid_content_correlation(b_edges, a_edges)
        regs = find_changed_regions(bs0, s0, min_pct=0.8)
        if (missing_cells >= 2 and missing_ratio >= 0.10 and cos < 0.94) or regs:
            metrics["initial_screen_diff"] = {
                "edge_grid_cos": round(cos, 3),
                "missing_cells": missing_cells,
                "missing_ratio": round(missing_ratio, 2),
                "regions": len(regs),
            }
            if missing_cells >= 2 and missing_ratio >= 0.10 and cos < 0.94:
                findings.append(
                    Finding(
                        FAIL,
                        CAT_MISSING,
                        f"Initial screen incomplete before first tap ({missing_cells} grid region(s), {missing_ratio * 100:.0f}% missing, cos {cos:.2f})",
                        metrics["initial_screen_diff"],
                    )
                )
            else:
                x1, y1, x2, y2 = regs[0]["box"]
                pct = float(regs[0]["area_pct"])
                findings.append(
                    Finding(
                        FAIL,
                        CAT_MISSING,
                        f"Initial screen differs before first tap at ({x1},{y1})-({x2},{y2}) ({pct:.1f}% of screen)",
                        regs[0],
                    )
                )


def _status(findings: list[Finding]) -> str:
    if any(f.severity == FAIL for f in findings):
        return FAIL
    return WARN if any(f.severity == WARN for f in findings) else PASS


def compare_cases(name: str, before: CaseArtifacts, after: CaseArtifacts, cfg: Optional[CaseConfig] = None) -> CaseComparison:
    cfg = cfg or CaseConfig()
    mode = detect_mode(name, before, cfg)
    findings: list[Finding] = []
    metrics: dict[str, object] = {}

    apk_changed = before.apk_prefix != "?" and after.apk_prefix != "?" and before.apk_prefix != after.apk_prefix
    new_fills = len(after.fill_calls - before.fill_calls)
    if new_fills:
        metrics["new_fill_calls"] = new_fills
    if apk_changed:
        findings.append(Finding(WARN, CAT_DYNAMIC, f"APK changed between runs ({before.apk_prefix} -> {after.apk_prefix})"))

    _check_interactions(before, after, mode, cfg, findings, metrics)

    b_shot, a_shot = before.final_shot_path, after.final_shot_path
    if a_shot is None:
        findings.append(Finding(FAIL, CAT_MISSING, "After run has no valid screenshot"))
        return CaseComparison(name, mode, FAIL, findings, metrics, b_shot, None, before.state, after.state, apk_changed, new_fills)
    if b_shot is None:
        findings.append(Finding(WARN, CAT_MISSING, "Before run has no valid screenshot; checking after only"))
        a_rgb = load_rgb(a_shot)
        ac = exact_color_count(a_rgb)
        if ac <= 2:
            findings.append(Finding(FAIL, CAT_MISSING, f"After screenshot is blank ({ac} colors)"))
        return CaseComparison(name, mode, _status(findings), findings, metrics, None, a_shot, before.state, after.state, apk_changed, new_fills,
                              after_size=(a_rgb.shape[1], a_rgb.shape[0]))

    b_rgb, a_rgb = load_rgb(b_shot), load_rgb(a_shot)
    (bh, bw), (ah, aw) = b_rgb.shape[:2], a_rgb.shape[:2]
    metrics["resolution"] = f"{bw}x{bh}" if (bw, bh) == (aw, ah) else f"{bw}x{bh}->{aw}x{ah}"

    if cfg.check_initial_redraw:
        _check_initial_redraw(before, after, mode, findings, metrics)

    bc, ac = exact_color_count(b_rgb), exact_color_count(a_rgb)
    metrics["colors"] = f"{bc}->{ac}"
    if bc > 8 and ac <= 2:
        findings.append(Finding(FAIL, CAT_MISSING, f"After screenshot is blank ({ac} colors vs {bc} before)"))
    elif bc >= 60 and ac < max(10, bc * 0.15):
        findings.append(Finding(FAIL, CAT_MISSING, f"Severe color drop ({ac} vs {bc} before): possible missing paint or content"))

    if (bw, bh) != (aw, ah):
        findings.append(Finding(FAIL, CAT_SCALING, f"Screenshot resolution changed: {bw}x{bh} -> {aw}x{ah}"))
        a_cmp_rgb = np.asarray(Image.fromarray(a_rgb).resize((bw, bh), Image.Resampling.BILINEAR), dtype=np.uint8)
        w, h = aw, ah
    else:
        a_cmp_rgb, w, h = a_rgb, bw, bh

    regions = list(cfg.dynamic_regions)
    if mode == "video" and not regions:
        auto_media = _detect_media_region(b_rgb, a_cmp_rgb)
        if auto_media is not None:
            regions.append(auto_media)
            metrics["auto_media_region"] = auto_media
    keep = mask_regions(b_rgb.shape, regions) if regions else None

    b_gray, a_gray = to_gray(b_rgb), to_gray(a_cmp_rgb)
    b_edges, a_edges = edge_map(b_gray), edge_map(a_gray)
    px_diff = float((np.abs(b_rgb.astype(np.int16) - a_cmp_rgb.astype(np.int16)).max(axis=2) > 15).mean() * 100.0)
    ssim_val = global_ssim(b_gray, a_gray, keep=keep)
    grid_cos, missing_ratio, missing_cells = grid_content_correlation(b_edges, a_edges)
    top_end, bot_start = int(bh * 0.14), int(bh * 0.88)
    metrics.update(
        px_diff_pct=round(px_diff, 2), ssim=round(ssim_val, 3), edge_grid_cos=round(grid_cos, 3),
        missing_cells=missing_cells, top_ssim=round(global_ssim(b_gray[:top_end], a_gray[:top_end]), 3),
        bot_ssim=round(global_ssim(b_gray[bot_start:], a_gray[bot_start:]), 3),
    )

    prof_scale, corr_1x, corr_best = estimate_scale_from_profile(b_edges, a_edges)
    if mode != "video" and prof_scale is not None and abs(prof_scale - 1.0) >= 0.15 and corr_best > 0.72 and (corr_best - corr_1x) >= 0.22:
        metrics["profile_scale"] = prof_scale
        findings.append(Finding(FAIL, CAT_SCALING, f"Vertical layout profile appears scaled ~{prof_scale:.2f}x (corr {corr_1x:.2f} at 1x -> {corr_best:.2f} at {prof_scale:.2f}x)",
                                {"scale": prof_scale, "corr_1x": round(corr_1x, 2), "corr_best": round(corr_best, 2)}))

    _check_labels_and_geometry(before, after, w, h, mode, cfg, findings, metrics, b_rgb=b_rgb, a_rgb=a_cmp_rgb)
    kbd_h = _check_keyboard_overlap(before, after, a_rgb, h, cfg, findings, metrics)

    if ac > 2:
        if mode == "static":
            if missing_ratio >= 0.25 and missing_cells >= 2:
                findings.append(Finding(FAIL, CAT_MISSING, f"Missing visual content in {missing_cells} grid region(s) ({missing_ratio * 100:.0f}% of active area)",
                                        {"missing_cells": missing_cells, "missing_ratio": round(missing_ratio, 2)}))
            already_scaled = any(f.category == CAT_SCALING for f in findings)
            if not already_scaled:
                changed = find_changed_regions(b_rgb, a_cmp_rgb, keep=keep)
                if kbd_h > 0:
                    safe_y = h - kbd_h
                    changed = [r for r in changed if r["box"][1] < safe_y - 20]
                if changed:
                    metrics["changed_regions"] = changed
                    for reg in changed[:3]:
                        x1, y1, x2, y2 = reg["box"]
                        pct = float(reg["area_pct"])
                        sev = FAIL if pct >= 2.0 else WARN
                        if reg["flat_after"]:
                            cat, desc = CAT_MISSING, f"Erased/blanked region at ({x1},{y1})-({x2},{y2}) ({pct:.1f}% of screen)"
                        else:
                            cat, desc = CAT_LAYOUT, f"Changed contiguous region at ({x1},{y1})-({x2},{y2}) ({pct:.1f}% of screen)"
                        findings.append(Finding(sev, cat, desc, reg))
            already_struct = any(f.category in (CAT_SCALING, CAT_MISSING, CAT_LAYOUT, CAT_KEYBOARD) for f in findings)
            if ssim_val < 0.78 and not already_struct:
                findings.append(Finding(FAIL, CAT_LAYOUT, f"Significant structural visual change (SSIM {ssim_val:.2f}, edge grid cosine {grid_cos:.2f})",
                                        {"ssim": round(ssim_val, 3), "edge_grid_cos": round(grid_cos, 3)}))
            elif 0.78 <= ssim_val < 0.90 and grid_cos < 0.88 and not already_struct:
                findings.append(Finding(WARN, CAT_LAYOUT, f"Moderate visual drift (SSIM {ssim_val:.2f}, edge grid cosine {grid_cos:.2f})"))

            right_x = int(bw * 0.82)
            b_re, a_re = float((b_edges[:, right_x:] > 12.0).mean()), float((a_edges[:, right_x:] > 12.0).mean())
            bg_col = np.median(b_rgb.reshape(-1, 3), axis=0)
            b_rf = float((np.abs(b_rgb[:, right_x:].astype(np.int16) - bg_col).max(axis=2) > 25).mean())
            a_rf = float((np.abs(a_cmp_rgb[:, right_x:].astype(np.int16) - bg_col).max(axis=2) > 25).mean())
            if (b_re >= 0.04 and a_re < b_re * 0.25) or (b_rf >= 0.12 and a_rf < b_rf * 0.45):
                findings.append(Finding(FAIL, CAT_CLIPPING, f"Right-edge UI content disappeared (edge {a_re:.3f}/{b_re:.3f}, fg {a_rf:.2f}/{b_rf:.2f}): possible horizontal clipping"))

            b_be, a_be = float((b_edges[bot_start:] > 12.0).mean()), float((a_edges[bot_start:] > 12.0).mean())
            if b_be >= 0.04 and a_be < b_be * 0.25 and not any(f.category == CAT_KEYBOARD for f in findings):
                findings.append(Finding(FAIL, CAT_CLIPPING, f"Bottom-edge content disappeared ({a_be:.3f} vs {b_be:.3f} edge density)"))
        elif mode == "dynamic":
            b_te, a_te = float((b_edges[:top_end] > 12.0).mean()), float((a_edges[:top_end] > 12.0).mean())
            b_be, a_be = float((b_edges[bot_start:] > 12.0).mean()), float((a_edges[bot_start:] > 12.0).mean())
            b_ae, a_ae = float((b_edges > 12.0).mean()), float((a_edges > 12.0).mean())
            if b_te >= 0.03 and a_te < b_te * 0.25:
                findings.append(Finding(FAIL, CAT_MISSING, f"Top chrome bar missing or blank (edge density {a_te:.3f} vs {b_te:.3f})"))
            if b_be >= 0.03 and a_be < b_be * 0.25:
                findings.append(Finding(FAIL, CAT_MISSING, f"Bottom chrome bar missing or blank (edge density {a_be:.3f} vs {b_be:.3f})"))
            if b_ae >= 0.03 and a_ae < b_ae * 0.30:
                findings.append(Finding(FAIL, CAT_MISSING, f"Dynamic screen lost most visual content (edge density {a_ae:.3f} vs {b_ae:.3f})"))
            if not any(f.severity == FAIL for f in findings) and px_diff >= 3.0:
                findings.append(Finding("INFO", CAT_DYNAMIC, f"Dynamic content changed ({px_diff:.1f}% px) while chrome & layout stayed intact"))
        elif mode == "video":
            b_ae, a_ae = float((b_edges > 12.0).mean()), float((a_edges > 12.0).mean())
            if b_ae >= 0.02 and a_ae < b_ae * 0.20:
                findings.append(Finding(FAIL, CAT_MISSING, f"Animated/video screen lost visual content (edge density {a_ae:.3f} vs {b_ae:.3f})"))
            if regions and bh - regions[0][3] >= 48:
                ry2 = regions[0][3]
                b_sub, a_sub = float((b_edges[ry2:, int(bw * 0.80):] > 12.0).mean()), float((a_edges[ry2:, int(bw * 0.80):] > 12.0).mean())
                if b_sub >= 0.04 and a_sub < b_sub * 0.25:
                    findings.append(Finding(FAIL, CAT_CLIPPING, "Right-edge control below video disappeared (possible page-too-wide clipping)"))
            if not any(f.severity == FAIL for f in findings) and px_diff >= 3.0:
                findings.append(Finding("INFO", CAT_DYNAMIC, f"Video/animation frame changed ({px_diff:.1f}% px) as expected"))

    if before.shot_path and after.shot_path and before.shot_path != b_shot and after.shot_path != a_shot:
        b0, a0 = load_rgb(before.shot_path), load_rgb(after.shot_path)
        if b0.shape == a0.shape and exact_color_count(b0) > 8 and exact_color_count(a0) <= 2:
            if mode not in ("dynamic", "video"):
                findings.append(Finding(FAIL, CAT_MISSING, f"Initial shot.png blank ({exact_color_count(a0)} colors vs {exact_color_count(b0)} before)"))
            elif not any(f.category == CAT_DYNAMIC and "Warmup shot.png" in f.message for f in findings):
                findings.append(Finding(WARN, CAT_DYNAMIC, f"Warmup shot.png still blank ({exact_color_count(a0)} colors vs {exact_color_count(b0)} before)"))

    return CaseComparison(name, mode, _status(findings), findings, metrics, b_shot, a_shot, before.state, after.state,
                          apk_changed, new_fills, (bw, bh), (aw, ah))
