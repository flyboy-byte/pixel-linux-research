#!/usr/bin/env python3
"""Evaluate atl/visual against a labelled manifest of historical before/after pairs.

Usage:
  python3 atl/visual/evaluate.py [--manifest atl/visual/eval_manifest.json]
                                 [--results-root PATH]
                                 [--split all|dev|holdout]
                                 [--json OUT.json]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from artifacts import load_run_dir  # noqa: E402
from metrics import CaseConfig, FAIL, compare_cases  # noqa: E402


def _stamp_line(image: str = "atl-test-lc") -> str:
    stamp_sh = _HERE.parent / "stamp.sh"
    if not stamp_sh.is_file():
        return "atl=unknown"
    try:
        res = subprocess.run([str(stamp_sh), image], capture_output=True, text=True, timeout=10, check=False)
        line = res.stdout.strip().splitlines()
        return line[0] if line else "atl=unknown"
    except (OSError, subprocess.SubprocessError):
        return "atl=unknown"


def _bucket_stats(rows: list[dict[str, object]]) -> dict[str, int]:
    tp = sum(1 for r in rows if r["expected"] == "FAIL" and r["predicted"] == "FAIL")
    fn = sum(1 for r in rows if r["expected"] == "FAIL" and r["predicted"] != "FAIL")
    tn = sum(1 for r in rows if r["expected"] == "PASS" and r["predicted"] != "FAIL")
    fp = sum(1 for r in rows if r["expected"] == "PASS" and r["predicted"] == "FAIL")
    return {"total": len(rows), "tp": tp, "fn": fn, "tn": tn, "fp": fp}


def _fmt_stats(label: str, st: dict[str, int]) -> str:
    fail_n = st["tp"] + st["fn"]
    pass_n = st["tn"] + st["fp"]
    return (
        f"{label:<8} total={st['total']:2d} | "
        f"FAIL: caught {st['tp']:2d}/{fail_n:2d}, missed {st['fn']:2d} | "
        f"PASS: ok {st['tn']:2d}/{pass_n:2d}, false-alarm {st['fp']:2d}"
    )


def run_evaluation(manifest_path: Path, results_root: Path | None, split: str) -> tuple[list[dict[str, object]], int]:
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    root = results_root or Path(data.get("default_results_root", ""))
    if not root.is_dir():
        raise FileNotFoundError(f"Results root not found: {root}")

    rows: list[dict[str, object]] = []
    missing = 0
    for entry in data["pairs"]:
        if split != "all" and entry["split"] != split:
            continue
        b_dir = root / entry["before"]
        a_dir = root / entry["after"]
        if not b_dir.is_dir() or not a_dir.is_dir():
            missing += 1
            rows.append(
                {
                    "id": entry["id"],
                    "split": entry["split"],
                    "expected": entry["expected"],
                    "predicted": "MISSING",
                    "case": entry["case"],
                    "mode": "?",
                    "reason": entry.get("reason", ""),
                    "findings": ["missing directory"],
                }
            )
            continue
        b_art = load_run_dir(entry["case"], b_dir)
        a_art = load_run_dir(entry["case"], a_dir)
        cmp = compare_cases(entry["case"], b_art, a_art, CaseConfig())
        fail_msgs = [f"[{f.category}] {f.message}" for f in cmp.findings if f.severity == FAIL]
        rows.append(
            {
                "id": entry["id"],
                "split": entry["split"],
                "expected": entry["expected"],
                "predicted": "FAIL" if cmp.status == FAIL else "PASS",
                "status": cmp.status,
                "case": entry["case"],
                "mode": cmp.mode,
                "reason": entry.get("reason", ""),
                "findings": fail_msgs,
            }
        )
    return rows, missing


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=_HERE / "eval_manifest.json")
    parser.add_argument("--results-root", type=Path, default=None)
    parser.add_argument("--split", choices=("all", "dev", "holdout"), default="all")
    parser.add_argument("--json", type=Path, default=None)
    parser.add_argument("--show-holdout-errors", action="store_true", help="Print individual holdout error details")
    args = parser.parse_args(argv)

    rows, missing = run_evaluation(args.manifest, args.results_root, args.split)
    stamp = _stamp_line()
    print(stamp)
    print(f"Manifest: {args.manifest.name} ({len(rows)} pairs, {missing} missing paths)")
    for sp in (("dev", "holdout", "all") if args.split == "all" else (args.split,)):
        subset = rows if sp == "all" else [r for r in rows if r["split"] == sp]
        if subset:
            print(_fmt_stats(sp, _bucket_stats([r for r in subset if r["predicted"] != "MISSING"])))

    errors = [r for r in rows if r["predicted"] != r["expected"]]
    dev_errs = [r for r in errors if r["split"] == "dev"]
    hold_errs = [r for r in errors if r["split"] == "holdout"]
    if dev_errs:
        print("\nDev errors:")
        for r in dev_errs:
            kind = "MISS" if r["expected"] == "FAIL" else "FALSE_ALARM"
            print(f"  {kind:<11} {r['id']} ({r['case']}, {r['mode']})")
            if r["findings"]:
                for msg in r["findings"][:3]:
                    print(f"              - {msg}")
            else:
                print(f"              - (predicted {r.get('status', r['predicted'])}) expected FAIL: {r['reason']}")
    if hold_errs and args.show_holdout_errors:
        print("\nHoldout errors:")
        for r in hold_errs:
            kind = "MISS" if r["expected"] == "FAIL" else "FALSE_ALARM"
            print(f"  {kind:<11} {r['id']} ({r['case']}, {r['mode']})")
            if r["findings"]:
                for msg in r["findings"][:3]:
                    print(f"              - {msg}")
            else:
                print(f"              - (predicted {r.get('status', r['predicted'])}) expected FAIL: {r['reason']}")
    elif hold_errs:
        print(f"\n({len(hold_errs)} holdout error(s) hidden; pass --show-holdout-errors to inspect)")

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        out = {
            "stamp": stamp,
            "missing": missing,
            "summary": {
                sp: _bucket_stats([r for r in (rows if sp == "all" else [x for x in rows if x["split"] == sp]) if r["predicted"] != "MISSING"])
                for sp in (("dev", "holdout", "all") if args.split == "all" else (args.split,))
            },
            "pairs": rows,
        }
        args.json.write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")

    return 1 if errors or missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
