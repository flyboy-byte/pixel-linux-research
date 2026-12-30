"""Render single-file HTML, text, and JSON reports for visual comparison results."""
from __future__ import annotations

import base64
from datetime import datetime, timezone
import html
import io
import json
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image

from metrics import CaseComparison, FAIL, PASS, WARN


def _png_thumb_data_uri(path: Optional[Path], max_w: int = 240) -> Optional[str]:
    if path is None or not path.is_file():
        return None
    try:
        with Image.open(path) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            if w > max_w:
                nh = max(1, int(round(h * (max_w / w))))
                rgb = rgb.resize((max_w, nh), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            rgb.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except OSError:
        return None


def _diff_overlay_data_uri(before_path: Optional[Path], after_path: Optional[Path], max_w: int = 240) -> Optional[str]:
    if before_path is None or after_path is None or not before_path.is_file() or not after_path.is_file():
        return None
    try:
        with Image.open(before_path) as im_b, Image.open(after_path) as im_a:
            rb = im_b.convert("RGB")
            ra = im_a.convert("RGB")
            tw = min(max_w, rb.size[0], ra.size[0])
            th = max(1, int(round(rb.size[1] * (tw / rb.size[0]))))
            rb = rb.resize((tw, th), Image.Resampling.BILINEAR)
            ra = ra.resize((tw, th), Image.Resampling.BILINEAR)
            a = np.asarray(rb, dtype=np.int16)
            b = np.asarray(ra, dtype=np.int16)
            diff = np.abs(a - b).max(axis=2)
            # Dim background in grayscale, tint changed pixels magenta/amber by magnitude.
            gray = (0.299 * b[..., 0] + 0.587 * b[..., 1] + 0.114 * b[..., 2]) * 0.35
            out = np.stack([gray, gray, gray], axis=2)
            strong = diff > 20
            mild = (diff > 6) & ~strong
            out[mild, 0] = np.clip(out[mild, 0] + 150, 0, 255)
            out[mild, 1] = np.clip(out[mild, 1] + 110, 0, 255)
            out[strong, 0] = 255
            out[strong, 1] = 60
            out[strong, 2] = 90
            img = Image.fromarray(out.astype(np.uint8), mode="RGB")
            buf = io.BytesIO()
            img.save(buf, format="PNG", optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except OSError:
        return None


def _counts(results: list[CaseComparison]) -> tuple[int, int, int]:
    fails = sum(1 for r in results if r.status == FAIL)
    warns = sum(1 for r in results if r.status == WARN)
    passes = sum(1 for r in results if r.status == PASS)
    return passes, warns, fails


def render_text(
    results: list[CaseComparison],
    before_label: str,
    after_label: str,
) -> str:
    passes, warns, fails = _counts(results)
    lines = [
        f"ATL Visual Regression Report: {before_label} -> {after_label}",
        f"Summary: {passes} PASS, {warns} WARN, {fails} FAIL ({len(results)} cases)",
        "",
    ]
    order = {FAIL: 0, WARN: 1, PASS: 2}
    for r in sorted(results, key=lambda c: (order.get(c.status, 3), c.name)):
        ssim = r.metrics.get("ssim", "-")
        px = r.metrics.get("px_diff_pct", "-")
        tag = f"[{r.status:<4}]"
        lines.append(f"{tag} {r.name:<18} mode={r.mode:<7} ssim={ssim} px_diff={px}%")
        for f in r.findings:
            if f.severity == "INFO":
                lines.append(f"       info  [{f.category}] {f.message}")
            elif f.severity == WARN:
                lines.append(f"       warn  [{f.category}] {f.message}")
            else:
                lines.append(f"       FAIL  [{f.category}] {f.message}")
    return "\n".join(lines) + "\n"


def to_json_dict(
    results: list[CaseComparison],
    before_label: str,
    after_label: str,
) -> dict[str, object]:
    passes, warns, fails = _counts(results)
    return {
        "before": before_label,
        "after": after_label,
        "generated_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": {"pass": passes, "warn": warns, "fail": fails, "total": len(results)},
        "cases": [
            {
                "name": r.name,
                "mode": r.mode,
                "status": r.status,
                "before_state": r.before_state,
                "after_state": r.after_state,
                "apk_changed": r.apk_changed,
                "new_fill_calls": r.new_fill_calls,
                "metrics": r.metrics,
                "findings": [
                    {
                        "severity": f.severity,
                        "category": f.category,
                        "message": f.message,
                        "evidence": f.evidence,
                    }
                    for f in r.findings
                ],
            }
            for r in results
        ],
    }


def render_json(
    results: list[CaseComparison],
    before_label: str,
    after_label: str,
) -> str:
    return json.dumps(to_json_dict(results, before_label, after_label), indent=2) + "\n"


def render_html(
    results: list[CaseComparison],
    before_label: str,
    after_label: str,
    include_images: bool = True,
) -> str:
    passes, warns, fails = _counts(results)
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    order = {FAIL: 0, WARN: 1, PASS: 2}
    ordered = sorted(results, key=lambda c: (order.get(c.status, 3), c.name))

    cards: list[str] = []
    for r in ordered:
        status_cls = r.status.lower()
        meta_bits = [
            f"mode: <b>{html.escape(r.mode)}</b>",
            f"state: <code>{html.escape(r.before_state)}</code> &rarr; <code>{html.escape(r.after_state)}</code>",
        ]
        if "resolution" in r.metrics:
            meta_bits.append(f"res: <code>{html.escape(str(r.metrics['resolution']))}</code>")
        if "ssim" in r.metrics:
            meta_bits.append(f"SSIM: <code>{r.metrics['ssim']}</code>")
        if "px_diff_pct" in r.metrics:
            meta_bits.append(f"px diff: <code>{r.metrics['px_diff_pct']}%</code>")
        if "anchor_scale" in r.metrics:
            meta_bits.append(f"scale: <code>{r.metrics['anchor_scale']}x</code>")
        if "audio_peak_db" in r.metrics:
            meta_bits.append(f"audio: <code>{html.escape(str(r.metrics['audio_peak_db']))} dB</code>")
        if r.new_fill_calls:
            meta_bits.append(f"new ATL-FILL: <code>+{r.new_fill_calls}</code>")

        findings_html = ""
        if r.findings:
            items = []
            for f in r.findings:
                fcls = f.severity.lower()
                items.append(
                    f'<li class="finding {fcls}">'
                    f'<span class="f-sev">{html.escape(f.severity)}</span>'
                    f'<span class="f-cat">{html.escape(f.category)}</span>'
                    f'<span class="f-msg">{html.escape(f.message)}</span>'
                    f'</li>'
                )
            findings_html = '<ul class="findings">' + "".join(items) + "</ul>"
        else:
            findings_html = '<p class="clean">No regressions detected.</p>'

        imgs_html = ""
        if include_images:
            b_uri = _png_thumb_data_uri(r.before_shot)
            a_uri = _png_thumb_data_uri(r.after_shot)
            d_uri = _diff_overlay_data_uri(r.before_shot, r.after_shot)
            panels = []
            for label, uri in (("Before", b_uri), ("After", a_uri), ("Diff", d_uri)):
                if uri:
                    panels.append(
                        f'<figure><figcaption>{label}</figcaption>'
                        f'<img alt="{html.escape(r.name)} {label}" src="{uri}" loading="lazy"></figure>'
                    )
                else:
                    panels.append(
                        f'<figure><figcaption>{label}</figcaption>'
                        f'<div class="no-img">no image</div></figure>'
                    )
            imgs_html = '<div class="imgs">' + "".join(panels) + "</div>"

        cards.append(
            f'<section class="card {status_cls}" data-status="{status_cls}">'
            f'<header class="card-head">'
            f'<span class="badge {status_cls}">{html.escape(r.status)}</span>'
            f'<h2>{html.escape(r.name)}</h2>'
            f'<div class="meta">{" &middot; ".join(meta_bits)}</div>'
            f'</header>'
            f'{findings_html}'
            f'{imgs_html}'
            f'</section>'
        )

    b_esc = html.escape(before_label)
    a_esc = html.escape(after_label)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ATL Visual Regression: {b_esc} &rarr; {a_esc}</title>
<style>
  :root {{
    --bg: #0f1115; --panel: #171a21; --line: #272c38;
    --text: #e6e9ef; --muted: #9aa3b2;
    --pass: #2ea043; --warn: #d29922; --fail: #f85149; --info: #58a6ff;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font: 14px/1.45 system-ui, sans-serif; background: var(--bg); color: var(--text); }}
  main {{ max-width: 1120px; margin: 0 auto; padding: 20px; }}
  h1 {{ margin: 0 0 6px; font-size: 20px; }}
  .sub {{ color: var(--muted); font-size: 13px; margin-bottom: 16px; }}
  .summary {{ display: flex; flex-wrap: wrap; gap: 10px; margin-bottom: 18px; align-items: center; }}
  .pill {{ padding: 5px 12px; border-radius: 999px; font-weight: 600; font-size: 13px; background: var(--panel); border: 1px solid var(--line); }}
  .pill.pass {{ color: #7ee787; border-color: #238636; }}
  .pill.warn {{ color: #e3b341; border-color: #9e6a03; }}
  .pill.fail {{ color: #ffa198; border-color: #da3633; }}
  .filters button {{ background: var(--panel); color: var(--text); border: 1px solid var(--line); border-radius: 6px; padding: 5px 10px; cursor: pointer; font-size: 12px; }}
  .filters button.active {{ border-color: var(--info); color: var(--info); }}
  .card {{ background: var(--panel); border: 1px solid var(--line); border-left: 4px solid var(--line); border-radius: 8px; padding: 14px 16px; margin-bottom: 14px; }}
  .card.fail {{ border-left-color: var(--fail); }}
  .card.warn {{ border-left-color: var(--warn); }}
  .card.pass {{ border-left-color: var(--pass); }}
  .card-head {{ display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin-bottom: 8px; }}
  .card-head h2 {{ margin: 0; font-size: 16px; }}
  .meta {{ color: var(--muted); font-size: 12px; margin-left: auto; }}
  .badge {{ font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; letter-spacing: .04em; }}
  .badge.pass {{ background: #193b22; color: #7ee787; }}
  .badge.warn {{ background: #3b2d12; color: #e3b341; }}
  .badge.fail {{ background: #44181a; color: #ffa198; }}
  .findings {{ list-style: none; padding: 0; margin: 6px 0 12px; display: grid; gap: 5px; }}
  .finding {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: baseline; font-size: 13px; padding: 4px 8px; border-radius: 4px; background: #12151b; }}
  .f-sev {{ font-weight: 700; font-size: 11px; width: 38px; }}
  .finding.fail .f-sev {{ color: #ffa198; }}
  .finding.warn .f-sev {{ color: #e3b341; }}
  .finding.info .f-sev {{ color: #79c0ff; }}
  .f-cat {{ font-family: ui-monospace, monospace; font-size: 11px; color: var(--muted); background: #1e232d; padding: 1px 6px; border-radius: 4px; }}
  .clean {{ color: #7ee787; margin: 4px 0 10px; font-size: 13px; }}
  .imgs {{ display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }}
  figure {{ margin: 0; background: #0b0d10; border: 1px solid var(--line); border-radius: 6px; padding: 6px; text-align: center; }}
  figcaption {{ font-size: 11px; color: var(--muted); margin-bottom: 4px; }}
  figure img {{ max-width: 100%; height: auto; border-radius: 3px; display: block; margin: 0 auto; }}
  .no-img {{ color: var(--muted); padding: 40px 8px; font-size: 12px; }}
  @media (max-width: 680px) {{ .imgs {{ grid-template-columns: 1fr; }} .meta {{ margin-left: 0; width: 100%; }} }}
</style>
</head>
<body>
<main>
  <h1>ATL Visual &amp; Interaction Regression Report</h1>
  <div class="sub"><code>{b_esc}</code> &rarr; <code>{a_esc}</code> &middot; {ts}</div>
  <div class="summary">
    <span class="pill fail">{fails} FAIL</span>
    <span class="pill warn">{warns} WARN</span>
    <span class="pill pass">{passes} PASS</span>
    <span class="pill">{len(results)} total</span>
    <div class="filters" style="margin-left:auto">
      <button class="active" onclick="filt('all',this)">All</button>
      <button onclick="filt('fail',this)">Fail</button>
      <button onclick="filt('warn',this)">Warn</button>
      <button onclick="filt('pass',this)">Pass</button>
    </div>
  </div>
  {"".join(cards)}
</main>
<script>
function filt(kind, btn) {{
  document.querySelectorAll('.filters button').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.querySelectorAll('.card').forEach(c => {{
    c.style.display = (kind === 'all' || c.dataset.status === kind) ? '' : 'none';
  }});
}}
</script>
</body>
</html>
"""
