#!/usr/bin/env python3
"""Extract and diff normalized REFPROBE event streams from Android logcat and ATL logs."""

import argparse
import difflib
import re
import sys

# Matches logcat (-v brief / -v threadtime / -v tag) and ATL log lines carrying REFPROBE.
ANDROID_RE = re.compile(r"(?:REFPROBE\s*(?:\(\s*\d+\))?\s*:\s*|REFPROBE:\s*)([^\r\n]+)")
ATL_RE = re.compile(r"(?:REFPROBE\s*(?:\(\s*\d+\))?\s*:\s*|REFPROBE\s+)([^\r\n]+)")


def extract_android(path: str, scenario: str | None) -> list[str]:
    out = []
    with open(path, "rb") as f:
        text = f.read().replace(b"\x00", b"").decode("utf-8", errors="replace")
    for line in text.splitlines():
        if "REFPROBE" not in line:
            continue
        m = ANDROID_RE.search(line)
        if not m:
            continue
        msg = m.group(1).strip()
        if scenario and not msg.startswith(scenario + " "):
            continue
        out.append(msg)
    return out


def extract_atl(path: str, scenario: str | None) -> list[str]:
    out = []
    with open(path, "rb") as f:
        text = f.read().replace(b"\x00", b"").decode("utf-8", errors="replace")
    for line in text.splitlines():
        if "REFPROBE" not in line:
            continue
        m = ATL_RE.search(line)
        if not m:
            continue
        msg = m.group(1).strip()
        # Avoid accidentally matching stray prefixes like "I/REFPROBE:" or "REFPROBE/"
        if msg.startswith(":"):
            msg = msg[1:].strip()
        if scenario and not msg.startswith(scenario + " "):
            continue
        out.append(msg)
    return out


def read_lines(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8") as f:
        return [line.rstrip("\n") for line in f if line.strip()]


def cmd_diff(a_path: str, b_path: str, label_a: str, label_b: str, title: str) -> int:
    a = read_lines(a_path)
    b = read_lines(b_path)
    if a == b:
        print(f"MATCH  {title} ({len(a)} events)")
        return 0
    print(f"DIFF   {title} ({label_a}={len(a)} events, {label_b}={len(b)} events)")
    for line in difflib.unified_diff(
        [x + "\n" for x in a],
        [x + "\n" for x in b],
        fromfile=f"{label_a}:{title}",
        tofile=f"{label_b}:{title}",
    ):
        sys.stdout.write(line)
    return 1


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    ea = sub.add_parser("extract-android")
    ea.add_argument("log")
    ea.add_argument("--scenario")

    et = sub.add_parser("extract-atl")
    et.add_argument("log")
    et.add_argument("--scenario")

    df = sub.add_parser("diff")
    df.add_argument("file_a")
    df.add_argument("file_b")
    df.add_argument("--label-a", default="android")
    df.add_argument("--label-b", default="atl")
    df.add_argument("--title", default="probe")

    args = p.parse_args()
    if args.cmd == "extract-android":
        for line in extract_android(args.log, args.scenario):
            print(line)
        return 0
    if args.cmd == "extract-atl":
        for line in extract_atl(args.log, args.scenario):
            print(line)
        return 0
    if args.cmd == "diff":
        return cmd_diff(args.file_a, args.file_b, args.label_a, args.label_b, args.title)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
