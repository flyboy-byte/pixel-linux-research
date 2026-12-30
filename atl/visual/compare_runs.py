#!/usr/bin/env python3
"""Compare two ATL test-apks.sh, baseline.sh, or single-run artifact folders.

Usage:
  compare_runs.py BEFORE AFTER [--html report.html] [--text report.txt] [--json report.json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Optional

# Ensure sibling modules import cleanly when run as a script.
_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from artifacts import CaseArtifacts, load_suite  # noqa: E402
from metrics import (  # noqa: E402
    CAT_MISSING,
    CaseComparison,
    CaseConfig,
    FAIL,
    Finding,
    compare_cases,
)
from report import render_html, render_json, render_text  # noqa: E402


def _load_config(path: Optional[Path]) -> tuple[CaseConfig, dict[str, CaseConfig]]:
    defaults = CaseConfig()
    per_case: dict[str, CaseConfig] = {}
    if path is None:
        return defaults, per_case
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Config file must be a JSON object")

    def build_cfg(base: CaseConfig, overrides: dict) -> CaseConfig:
        vals = {
            "mode": overrides.get("mode", base.mode),
            "shadow_offset": int(overrides.get("shadow_offset", base.shadow_offset)),
            "dynamic_regions": [
                tuple(int(v) for v in r) for r in overrides.get("dynamic_regions", base.dynamic_regions)
            ],
            "ignore_labels": list(overrides.get("ignore_labels", base.ignore_labels)),
            "expected_labels": list(overrides.get("expected_labels", base.expected_labels)),
            "keyboard_height": int(overrides.get("keyboard_height", base.keyboard_height)),
            "scale_tolerance": float(overrides.get("scale_tolerance", base.scale_tolerance)),
            "motion_min_pct": float(overrides.get("motion_min_pct", base.motion_min_pct)),
            "audio_min_db": float(overrides.get("audio_min_db", base.audio_min_db)),
            "max_shift_px": float(overrides.get("max_shift_px", base.max_shift_px)),
            "check_initial_redraw": bool(overrides.get("check_initial_redraw", base.check_initial_redraw)),
        }
        if vals["mode"] not in ("auto", "static", "dynamic", "video"):
            raise ValueError(f"Invalid mode: {vals['mode']}")
        for reg in vals["dynamic_regions"]:
            if len(reg) != 4:
                raise ValueError(f"dynamic_regions entry must have 4 ints [x1,y1,x2,y2]: {reg}")
        return CaseConfig(**vals)

    if isinstance(data.get("defaults"), dict):
        defaults = build_cfg(defaults, data["defaults"])
    cases_sec = data.get("cases", {})
    if isinstance(cases_sec, dict):
        for name, overrides in cases_sec.items():
            if isinstance(overrides, dict):
                per_case[name] = build_cfg(defaults, overrides)
    return defaults, per_case


def compare_directories(
    before_dir: Path,
    after_dir: Path,
    defaults: Optional[CaseConfig] = None,
    per_case: Optional[dict[str, CaseConfig]] = None,
    only: Optional[list[str]] = None,
) -> list[CaseComparison]:
    defaults = defaults or CaseConfig()
    per_case = per_case or {}
    b_kind, b_cases = load_suite(before_dir)
    a_kind, a_cases = load_suite(after_dir)

    # Comparing two single run directories compares them directly regardless of folder name.
    if b_kind == "single" and a_kind == "single":
        b_item = next(iter(b_cases.values()))
        a_item = next(iter(a_cases.values()))
        case_name = a_item.name if a_item.name != b_item.name else b_item.name
        cfg = per_case.get(case_name, defaults)
        return [compare_cases(case_name, b_item, a_item, cfg)]

    names = sorted(set(b_cases) | set(a_cases))
    if only:
        want = set(only)
        names = [n for n in names if n in want]

    results: list[CaseComparison] = []
    for name in names:
        cfg = per_case.get(name, defaults)
        b = b_cases.get(name)
        a = a_cases.get(name)
        if b is None and a is not None:
            results.append(
                CaseComparison(
                    name=name,
                    mode="auto",
                    status=FAIL,
                    findings=[Finding(FAIL, CAT_MISSING, "Case missing from before run")],
                    after_shot=a.final_shot_path,
                    after_state=a.state,
                )
            )
        elif a is None and b is not None:
            results.append(
                CaseComparison(
                    name=name,
                    mode="auto",
                    status=FAIL,
                    findings=[Finding(FAIL, CAT_MISSING, "Case missing from after run")],
                    before_shot=b.final_shot_path,
                    before_state=b.state,
                )
            )
        elif b is not None and a is not None:
            results.append(compare_cases(name, b, a, cfg))
    return results


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path, help="Reference baseline/test-apks/run directory")
    parser.add_argument("after", type=Path, help="Candidate baseline/test-apks/run directory")
    parser.add_argument("--html", type=Path, help="Write self-contained HTML report to this path")
    parser.add_argument("--text", type=Path, help="Write plain-text report to this path")
    parser.add_argument("--json", type=Path, help="Write JSON report to this path")
    parser.add_argument("--config", type=Path, help="Optional JSON config for dynamic regions/modes")
    parser.add_argument("--mode", choices=("auto", "static", "dynamic", "video"), default="auto")
    parser.add_argument("--shadow-offset", type=int, default=20, help="ATL window shadow px offset in labels (default: 20)")
    parser.add_argument("--keyboard-height", type=int, default=0, help="Override keyboard height in px from bottom")
    parser.add_argument("--only", action="append", help="Compare only named case(s); repeatable")
    parser.add_argument("--no-images", action="store_true", help="Omit embedded screenshots from HTML report")
    parser.add_argument("--quiet", action="store_true", help="Do not print text summary to stdout")
    args = parser.parse_args(argv)

    try:
        defaults, per_case = _load_config(args.config)
        if args.mode != "auto":
            defaults.mode = args.mode
        if args.shadow_offset != 20:
            defaults.shadow_offset = args.shadow_offset
        if args.keyboard_height > 0:
            defaults.keyboard_height = args.keyboard_height
        results = compare_directories(
            args.before,
            args.after,
            defaults=defaults,
            per_case=per_case,
            only=args.only,
        )
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if not results:
        print("error: no matching cases to compare", file=sys.stderr)
        return 2

    before_label = args.before.name
    after_label = args.after.name
    text = render_text(results, before_label, after_label)
    if not args.quiet:
        sys.stdout.write(text)
    if args.text:
        args.text.parent.mkdir(parents=True, exist_ok=True)
        args.text.write_text(text, encoding="utf-8")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(render_json(results, before_label, after_label), encoding="utf-8")
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(
            render_html(results, before_label, after_label, include_images=not args.no_images),
            encoding="utf-8",
        )

    return 1 if any(r.status == FAIL for r in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
