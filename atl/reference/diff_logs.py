#!/usr/bin/env python3
"""Extract and diff normalized REFPROBE event streams from Android logcat and ATL logs.

Exit codes for `diff`:
  0  MATCH (both sides valid, non-empty, complete, crash-free, and identical)
  1  DIFF  (both sides valid, non-empty, complete, crash-free, and different)
  2  FAIL  (empty, too few events, truncated/missing end marker, or crashed)
"""

import argparse
import difflib
import os
import re
import sys

# Matches logcat (-v brief / -v threadtime / -v tag) and ATL log lines carrying REFPROBE.
ANDROID_RE = re.compile(r"(?:REFPROBE\s*(?:\(\s*\d+\))?\s*:\s*|REFPROBE:\s*)([^\r\n]+)")
ATL_RE = re.compile(r"(?:REFPROBE\s*(?:\(\s*\d+\))?\s*:\s*|REFPROBE\s+)([^\r\n]+)")

CRASH_RE = re.compile(
    r"(?:FATAL EXCEPTION|JNI DETECTED ERROR|Runtime aborting|\bABORTING\b|"
    r"Fatal signal \d+|Segmentation fault|Process \S+ has died|\bCRASH(?:ED)?\b)"
)

STREAM_CRASH_RE = re.compile(
    r"(?:FATAL EXCEPTION|JNI DETECTED ERROR|Runtime aborting|Fatal signal|"
    r"Segmentation fault|\bCRASH(?:ED)?\b)"
)


def read_text_lossy(path: str) -> str:
    with open(path, "rb") as f:
        return f.read().replace(b"\x00", b"").decode("utf-8", errors="replace")


def extract_android(path: str, scenario: str | None) -> list[str]:
    out = []
    for line in read_text_lossy(path).splitlines():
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
    for line in read_text_lossy(path).splitlines():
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


def find_crash_in_raw(raw_path: str | None) -> str | None:
    if not raw_path or not os.path.exists(raw_path):
        return None
    for line in read_text_lossy(raw_path).splitlines():
        m = CRASH_RE.search(line)
        if m:
            return m.group(0)
    return None


def find_crash_in_stream(events: list[str]) -> str | None:
    for ev in events:
        m = STREAM_CRASH_RE.search(ev)
        if m:
            return m.group(0)
    return None


def validate_side(
    events: list[str],
    label: str,
    min_events: int,
    end_marker: str | None,
    raw_path: str | None,
) -> list[str]:
    problems: list[str] = []
    raw_crash = find_crash_in_raw(raw_path)
    if raw_crash:
        problems.append(f"{label}: CRASHED ({raw_crash})")
    stream_crash = find_crash_in_stream(events)
    if stream_crash and stream_crash != raw_crash:
        problems.append(f"{label}: CRASHED ({stream_crash})")
    if len(events) == 0:
        problems.append(f"{label}: EMPTY (0 events)")
    elif len(events) < min_events:
        problems.append(f"{label}: TOO_FEW ({len(events)} < {min_events} events)")
    if end_marker and not any(end_marker in ev for ev in events):
        problems.append(f"{label}: TRUNCATED (missing end marker {end_marker!r})")
    return problems


def cmd_diff(
    a_path: str,
    b_path: str,
    label_a: str,
    label_b: str,
    title: str,
    min_events: int,
    end_marker: str | None,
    raw_a: str | None,
    raw_b: str | None,
) -> int:
    if min_events < 1:
        print(f"FAIL   {title} (invalid --min-events={min_events}; must be >= 1)")
        return 2
    a = read_lines(a_path)
    b = read_lines(b_path)

    problems = validate_side(a, label_a, min_events, end_marker, raw_a)
    problems.extend(validate_side(b, label_b, min_events, end_marker, raw_b))

    if problems:
        print(f"FAIL   {title} ({label_a}={len(a)} events, {label_b}={len(b)} events) [{'; '.join(problems)}]")
        if a != b and (a or b):
            for line in difflib.unified_diff(
                [x + "\n" for x in a],
                [x + "\n" for x in b],
                fromfile=f"{label_a}:{title}",
                tofile=f"{label_b}:{title}",
            ):
                sys.stdout.write(line)
        return 2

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
    df.add_argument("--min-events", type=int, default=1)
    df.add_argument("--end-marker", default=None)
    df.add_argument("--raw-a", default=None)
    df.add_argument("--raw-b", default=None)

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
        return cmd_diff(
            args.file_a,
            args.file_b,
            args.label_a,
            args.label_b,
            args.title,
            args.min_events,
            args.end_marker,
            args.raw_a,
            args.raw_b,
        )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
