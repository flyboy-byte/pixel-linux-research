#!/usr/bin/env python3
"""Unit tests for diff_logs.py empty, too-few, truncated, and crashed stream checks."""

import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "diff_logs.py")


def run_diff(a_text: str, b_text: str, extra: list[str] | None = None, raw_a: str | None = None, raw_b: str | None = None):
    with tempfile.TemporaryDirectory() as td:
        pa = os.path.join(td, "a.txt")
        pb = os.path.join(td, "b.txt")
        with open(pa, "w", encoding="utf-8") as f:
            f.write(a_text)
        with open(pb, "w", encoding="utf-8") as f:
            f.write(b_text)
        cmd = [sys.executable, SCRIPT, "diff", pa, pb, "--title", "probe"]
        if raw_a is not None:
            ra = os.path.join(td, "raw_a.log")
            with open(ra, "w", encoding="utf-8") as f:
                f.write(raw_a)
            cmd += ["--raw-a", ra]
        if raw_b is not None:
            rb = os.path.join(td, "raw_b.log")
            with open(rb, "w", encoding="utf-8") as f:
                f.write(raw_b)
            cmd += ["--raw-b", rb]
        if extra:
            cmd += extra
        return subprocess.run(cmd, text=True, capture_output=True)


class DiffLogsValidationTest(unittest.TestCase):
    def test_both_empty_fails(self):
        r = run_diff("", "")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("FAIL", r.stdout)
        self.assertIn("EMPTY", r.stdout)
        self.assertNotIn("MATCH", r.stdout)

    def test_whitespace_only_fails(self):
        r = run_diff("\n  \n", "\t\n")
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("EMPTY", r.stdout)

    def test_one_empty_fails(self):
        r = run_diff("p A:onCreate\np END\n", "", ["--min-events", "2", "--end-marker", "END"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("atl: EMPTY", r.stdout)

    def test_min_events_zero_rejected(self):
        r = run_diff("p A:onCreate\n", "p A:onCreate\n", ["--min-events", "0"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("invalid --min-events=0", r.stdout)

    def test_too_few_events_fails(self):
        text = "p A:onCreate\np END\n"
        r = run_diff(text, text, ["--min-events", "5", "--end-marker", "END"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("TOO_FEW", r.stdout)

    def test_both_truncated_identical_fails(self):
        text = "p A:onCreate\np A:onStart\n"
        r = run_diff(text, text, ["--min-events", "2", "--end-marker", "A:onDestroy"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("android: TRUNCATED", r.stdout)
        self.assertIn("atl: TRUNCATED", r.stdout)
        self.assertNotIn("MATCH", r.stdout)

    def test_one_truncated_fails_with_diff(self):
        a = "p A:onCreate\np A:onStart\np A:onDestroy\n"
        b = "p A:onCreate\np A:onStart\n"
        r = run_diff(a, b, ["--min-events", "2", "--end-marker", "A:onDestroy"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("atl: TRUNCATED", r.stdout)
        self.assertIn("-p A:onDestroy", r.stdout)

    def test_crashed_raw_log_android_fails(self):
        text = "p A:onCreate\np A:onDestroy\n"
        r = run_diff(
            text,
            text,
            ["--min-events", "2", "--end-marker", "A:onDestroy"],
            raw_a="E AndroidRuntime: FATAL EXCEPTION: main\n",
        )
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("android: CRASHED", r.stdout)

    def test_crashed_raw_log_atl_fails(self):
        text = "p A:onCreate\np A:onDestroy\n"
        r = run_diff(
            text,
            text,
            ["--min-events", "2", "--end-marker", "A:onDestroy"],
            raw_b="Runtime aborting...\nJNI DETECTED ERROR IN APPLICATION\n",
        )
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("atl: CRASHED", r.stdout)

    def test_crashed_stream_marker_fails(self):
        a = "p A:onCreate\np A:onDestroy\n"
        b = "p A:onCreate\np CRASHED boom\np A:onDestroy\n"
        r = run_diff(a, b, ["--min-events", "2", "--end-marker", "A:onDestroy"])
        self.assertEqual(r.returncode, 2, r.stdout)
        self.assertIn("atl: CRASHED", r.stdout)

    def test_valid_match_passes(self):
        text = "p A:onCreate\np A:onStart\np A:onDestroy\n"
        r = run_diff(text, text, ["--min-events", "3", "--end-marker", "A:onDestroy"])
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("MATCH  probe (3 events)", r.stdout)

    def test_valid_diff_returns_1(self):
        a = "p A:onCreate\np A:onStart\np A:onDestroy\n"
        b = "p A:onCreate\np A:onResume\np A:onDestroy\n"
        r = run_diff(a, b, ["--min-events", "3", "--end-marker", "A:onDestroy"])
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("DIFF   probe", r.stdout)
        self.assertIn("-p A:onStart", r.stdout)
        self.assertIn("+p A:onResume", r.stdout)


if __name__ == "__main__":
    unittest.main()
