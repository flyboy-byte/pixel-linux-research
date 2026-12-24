import contextlib
import io
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "atl"))
import baseline_diff as audit
sys.path.pop(0)


class BaselineDiff(unittest.TestCase):
    def setUp(self):
        self.before = {name: ("PASS", "12345678", set()) for name in audit.EXPECTED}
        self.output = io.StringIO()

    def compare(self, after):
        with contextlib.redirect_stdout(self.output):
            return audit.diff(self.before, after)

    def test_missing_case_blocks_success(self):
        self.assertFalse(self.compare(self.before))
        del self.before["dragtree"]
        self.assertTrue(self.compare(self.before))
        self.assertIn("MISSING", self.output.getvalue())

    def test_changed_api_even_when_count_is_constant(self):
        self.before["probe"] = ("PASS", "12345678", {"demo.call()V"})
        after = dict(self.before)
        after["probe"] = ("PASS", "12345678", {"android.app.AppOpsManager.checkOpNoThrow()I"})
        self.assertTrue(self.compare(after))
        self.assertIn("+1 / -1", self.output.getvalue())
        self.assertIn("AppOpsManager", self.output.getvalue())

    def test_pass_requires_matching_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            listing = folder / "baseline.txt"
            listing.write_text("PASS probe\n")
            self.assertEqual(audit.load(folder)["probe"][0], "INCOMPLETE")
            listing.write_text("PASS probe\nPASS probe\n")
            with self.assertRaises(ValueError):
                audit.load(folder)
