"""Load ATL test-apks.sh, baseline.sh, and single-run artifact directories."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
import wave
from typing import Optional

import numpy as np

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
HIT_RE = re.compile(rb"ATL-FILL ([\w.$/<>]+\([^)]*\)\[*([VZBCSIJFD]|L[\w/$]+;))")
CHECK_RE = re.compile(r"(?:^|\s)CHECK\s+(ok|WRONG|FAIL)\b\s*(.*)$")
EXC_RE = re.compile(
    rb"(?:Caused by:\s*)?((?:[\w$]+\.)+[\w$]+(?:Exception|Error)):"
)
FATAL_RE = re.compile(
    rb"JNI DETECTED ERROR|Runtime aborting|Fatal signal|ABORTING|SIGSEGV|SIGABRT"
)
GAP_RE = re.compile(r"swaymsg\s+gaps\s+bottom\s+all\s+set\s+(\d+)")
CLICK_RE = re.compile(r"^(\d+)\s+(.*):\s+(-?\d+)\s+(-?\d+)$")


@dataclass
class Label:
    x: int
    y: int
    text: str

    def adjusted(self, shadow_offset: int) -> tuple[int, int]:
        return self.x - shadow_offset, self.y - shadow_offset


@dataclass
class ClickRecord:
    step: int
    text: str
    x: int
    y: int


@dataclass
class CheckResult:
    status: str  # "ok", "WRONG", "FAIL"
    detail: str


@dataclass
class CaseArtifacts:
    name: str
    run_dir: Optional[Path]
    baseline_status: Optional[str] = None
    state: str = "missing"
    apk_prefix: str = "?"
    summary_colors: Optional[int] = None
    shot_path: Optional[Path] = None
    tap_paths: list[Path] = field(default_factory=list)
    final_shot_path: Optional[Path] = None
    labels: list[Label] = field(default_factory=list)
    clicks: list[ClickRecord] = field(default_factory=list)
    checks: list[CheckResult] = field(default_factory=list)
    fatal_signatures: list[str] = field(default_factory=list)
    exception_classes: list[str] = field(default_factory=list)
    fill_calls: set[str] = field(default_factory=set)
    keyboard_gap_px: int = 0
    audio_peak_db: Optional[float] = None
    log_present: bool = False
    log_size: int = 0


def is_valid_png(path: Optional[Path]) -> bool:
    if path is None or not path.is_file():
        return False
    try:
        with path.open("rb") as f:
            return f.read(8) == PNG_MAGIC
    except OSError:
        return False


def parse_labels(path: Path) -> list[Label]:
    if not path.is_file():
        return []
    out: list[Label] = []
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = raw.split(" ", 2)
        if len(parts) < 3:
            continue
        try:
            x, y = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        text = parts[2].strip()
        if text:
            out.append(Label(x=x, y=y, text=text))
    return out


def parse_clicks(path: Path) -> list[ClickRecord]:
    if not path.is_file():
        return []
    out: list[ClickRecord] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = CLICK_RE.match(line.strip())
        if m:
            out.append(
                ClickRecord(
                    step=int(m.group(1)),
                    text=m.group(2),
                    x=int(m.group(3)),
                    y=int(m.group(4)),
                )
            )
    return out


def parse_resize_log(path: Path) -> int:
    if not path.is_file():
        return 0
    gap = 0
    text = path.read_text(encoding="utf-8", errors="replace")
    for m in GAP_RE.finditer(text):
        gap = max(gap, int(m.group(1)))
    return gap


def _tap_sort_key(path: Path) -> tuple[int, str]:
    m = re.search(r"(\d+)$", path.stem)
    return (int(m.group(1)) if m else 0, path.name)


def parse_log(path: Path) -> tuple[list[CheckResult], list[str], list[str], set[str], int]:
    checks: list[CheckResult] = []
    fatals: set[str] = set()
    exceptions: set[str] = set()
    fills: set[str] = set()
    if not path.is_file():
        return checks, [], [], fills, 0
    data = path.read_bytes()
    for m in HIT_RE.finditer(data):
        fills.add(m.group(1).decode("ascii", errors="replace"))
    for m in FATAL_RE.finditer(data):
        fatals.add(m.group(0).decode("ascii", errors="replace"))
    for raw in data.splitlines():
        cleaned = raw.replace(b"\x00", b"").strip()
        if not cleaned:
            continue
        em = EXC_RE.search(cleaned)
        if em:
            exceptions.add(em.group(1).decode("ascii", errors="replace"))
        if b"CHECK " in cleaned:
            line = cleaned.decode("utf-8", errors="replace")
            cm = CHECK_RE.search(line)
            if cm:
                checks.append(CheckResult(status=cm.group(1), detail=cm.group(2).strip()))
    return checks, sorted(fatals), sorted(exceptions), fills, len(data)


def measure_audio_peak_db(path: Path) -> Optional[float]:
    if not path.is_file() or path.stat().st_size < 64:
        return None
    try:
        with wave.open(str(path), "rb") as wf:
            sampwidth = wf.getsampwidth()
            nframes = wf.getnframes()
            if nframes == 0:
                return -96.0
            # Cap read to avoid blowing RAM on huge wavs (~20 MB max).
            max_frames = min(nframes, 48000 * 60)
            raw = wf.readframes(max_frames)
        if sampwidth == 2:
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        elif sampwidth == 1:
            samples = (np.frombuffer(raw, dtype=np.uint8).astype(np.float32) - 128.0) / 128.0
        elif sampwidth == 4:
            samples = np.frombuffer(raw, dtype=np.int32).astype(np.float32) / 2147483648.0
        else:
            return None
        if samples.size == 0:
            return -96.0
        peak = float(np.max(np.abs(samples)))
        if peak <= 1e-6:
            return -96.0
        return round(20.0 * float(np.log10(peak)), 1)
    except (OSError, wave.Error, ValueError):
        return None


def parse_summary_tsv(path: Path) -> dict[str, tuple[str, Optional[int], str]]:
    """Returns mapping run_name -> (state, colors, apk_prefix)."""
    out: dict[str, tuple[str, Optional[int], str]] = {}
    if not path.is_file():
        return out
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        name = parts[0].strip()
        state = parts[1].strip()
        colors: Optional[int] = None
        if len(parts) >= 3:
            cm = re.search(r"(\d+)", parts[2])
            if cm:
                colors = int(cm.group(1))
        apk = parts[3].strip() if len(parts) >= 4 else "?"
        out[name] = (state, colors, apk)
    return out


def load_run_dir(
    name: str,
    run_dir: Path,
    baseline_status: Optional[str] = None,
    fallback_png: Optional[Path] = None,
    summary_entry: Optional[tuple[str, Optional[int], str]] = None,
) -> CaseArtifacts:
    state_file = run_dir / "state"
    state = (
        state_file.read_text(encoding="utf-8", errors="replace").strip()
        if state_file.is_file()
        else (summary_entry[0] if summary_entry else "missing")
    )
    shot = run_dir / "shot.png"
    shot_path = shot if is_valid_png(shot) else None
    taps = sorted(
        (p for p in run_dir.glob("tap*.png") if is_valid_png(p)),
        key=_tap_sort_key,
    )
    final_shot = taps[-1] if taps else shot_path
    if final_shot is None and is_valid_png(fallback_png):
        final_shot = fallback_png

    labels = parse_labels(run_dir / "labels")
    clicks = parse_clicks(run_dir / "clicks")
    checks, fatals, exceptions, fills, log_size = parse_log(run_dir / "log")
    gap_px = parse_resize_log(run_dir / "resize.log")
    audio_db = measure_audio_peak_db(run_dir / "sound.wav")

    return CaseArtifacts(
        name=name,
        run_dir=run_dir,
        baseline_status=baseline_status,
        state=state,
        apk_prefix=summary_entry[2] if summary_entry else "?",
        summary_colors=summary_entry[1] if summary_entry else None,
        shot_path=shot_path,
        tap_paths=taps,
        final_shot_path=final_shot,
        labels=labels,
        clicks=clicks,
        checks=checks,
        fatal_signatures=fatals,
        exception_classes=exceptions,
        fill_calls=fills,
        keyboard_gap_px=gap_px,
        audio_peak_db=audio_db,
        log_present=(run_dir / "log").is_file(),
        log_size=log_size,
    )


def _is_single_run_dir(folder: Path) -> bool:
    return any(
        (folder / marker).is_file()
        for marker in ("state", "shot.png", "labels", "log", "tap1.png")
    )


def load_suite(folder: Path) -> tuple[str, dict[str, CaseArtifacts]]:
    """Auto-detect baseline.sh dir, test-apks.sh dir, or single run dir."""
    folder = folder.resolve()
    if not folder.is_dir():
        raise FileNotFoundError(f"Not a directory: {folder}")

    # 1) baseline.sh output directory
    baseline_txt = folder / "baseline.txt"
    if baseline_txt.is_file():
        cases: dict[str, CaseArtifacts] = {}
        for line in baseline_txt.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            if len(parts) < 2 or parts[0] not in ("PASS", "FAIL", "SKIP"):
                continue
            status, name = parts[0], parts[1]
            case_dir = folder / name
            summary = parse_summary_tsv(case_dir / "summary.tsv")
            fallback = folder / f"{name}.png"
            run_dirs = sorted(
                p for p in case_dir.iterdir() if p.is_dir()
            ) if case_dir.is_dir() else []
            if run_dirs:
                rd = run_dirs[0]
                cases[name] = load_run_dir(
                    name=name,
                    run_dir=rd,
                    baseline_status=status,
                    fallback_png=fallback,
                    summary_entry=summary.get(rd.name),
                )
            else:
                cases[name] = CaseArtifacts(
                    name=name,
                    run_dir=None,
                    baseline_status=status,
                    state="missing",
                    final_shot_path=fallback if is_valid_png(fallback) else None,
                )
        return "baseline", cases

    # 2) test-apks.sh output directory
    summary_tsv = folder / "summary.tsv"
    if summary_tsv.is_file():
        summary = parse_summary_tsv(summary_tsv)
        cases = {}
        for p in sorted(folder.iterdir()):
            if p.is_dir() and _is_single_run_dir(p):
                cases[p.name] = load_run_dir(
                    name=p.name,
                    run_dir=p,
                    summary_entry=summary.get(p.name),
                )
        if cases:
            return "test-apks", cases

    # 3) Single run directory (e.g. an individual app/probe run)
    if _is_single_run_dir(folder):
        return "single", {folder.name: load_run_dir(name=folder.name, run_dir=folder)}

    # 4) Fallback: directory of named run subdirectories
    cases = {}
    for p in sorted(folder.iterdir()):
        if p.is_dir() and _is_single_run_dir(p):
            cases[p.name] = load_run_dir(name=p.name, run_dir=p)
    if cases:
        return "group", cases

    raise ValueError(f"Unrecognized ATL artifact layout in: {folder}")
