import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

spec = importlib.util.spec_from_file_location(
    "compare", Path(__file__).resolve().parents[1] / "atl/compare.py")
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


class Validation(unittest.TestCase):
    def test_repeated_scenarios_do_not_inflate_app_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = ["youtube-home", "youtube-search", "newpipe"]
            for name in names:
                folder = root / name / "app"
                folder.mkdir(parents=True)
                (folder / "log").write_bytes(
                    b"ATL-FILL android.widget.EditText.<init>(I)V\n" * 2
                    + b"ATL-FILL android.widget.EditText.<init>(II)V\n")
            baseline = root / "baseline.txt"
            baseline.write_text("".join(f"PASS  {name}\n" for name in names))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                compare.report([root, root])
            self.assertEqual(output.getvalue().count("2 (newpipe, youtube)"), 2)
            (folder / "log").unlink()
            with contextlib.redirect_stdout(output), self.assertRaises(SystemExit):
                compare.report([root])

    def test_incomplete_matrix_cannot_publish_a_summary(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "manifest.json").write_text(json.dumps({"apps": {"hash": "app.apk"}}))
            (root / "cases.jsonl").write_text("")
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                compare.summarize(root)
            self.assertFalse((root / "summary.md").exists())
