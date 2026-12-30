#!/usr/bin/env python3
"""Tests for scripts/on-phone/android-app using fake AHL and ATL runtimes."""

from __future__ import annotations

import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

TOOL = Path(__file__).resolve().parent / "android-app"
_PANEL_APKS = Path(__file__).resolve().parents[3] / "wt-atl" / "atl" / "results" / "panel-apks"
SAMPLE_APK = Path(os.environ.get("ANDROID_APP_TEST_APK", str(_PANEL_APKS / "org.fossify.clock.apk")))
SAMPLE_APK_2 = Path(os.environ.get("ANDROID_APP_TEST_APK_2", str(_PANEL_APKS / "org.fossify.notes.apk")))


def write_exec(path: Path, body: str) -> Path:
    path.write_text("#!/usr/bin/env python3\n" + body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def make_fake_ahl(bin_dir: Path, data_dir: Path, apps_dir: Path, log_file: Path) -> Path:
    db = bin_dir / "ahl-db.json"
    return write_exec(
        bin_dir / "fake-ahl",
        f"""
import json, os, pathlib, sys
DB = pathlib.Path({str(db)!r})
DATA = pathlib.Path({str(data_dir)!r})
APPS = pathlib.Path({str(apps_dir)!r})
LOG = pathlib.Path({str(log_file)!r})
def load():
    return json.loads(DB.read_text()) if DB.exists() else {{}}
def save(d):
    DB.write_text(json.dumps(d))
def rec(args):
    with LOG.open("a") as f:
        f.write(json.dumps(["ahl", *args]) + "\\n")
args = sys.argv[1:]
rec(args)
if os.environ.get("FAKE_AHL_FAIL"):
    rc = int(os.environ["FAKE_AHL_FAIL"])
    sys.stderr.write(os.environ.get("FAKE_AHL_ERR", "Failure [INSTALL_FAILED_TEST]\\n"))
    sys.exit(rc)
if args == ["--list"]:
    for pkg, info in sorted(load().items()):
        print(f"{{pkg}}\\t{{info['label']}}\\t{{info['version']}}")
    sys.exit(0)
if "--install" in args:
    apk = pathlib.Path(args[-1])
    pkg = os.environ.get("FAKE_AHL_PKG", apk.stem)
    ver = os.environ.get("FAKE_AHL_VER", "1.0")
    lbl = os.environ.get("FAKE_AHL_LBL", pkg)
    d = load()
    d[pkg] = {{"label": lbl, "version": ver}}
    save(d)
    app_data = DATA / "apps" / pkg
    app_data.mkdir(parents=True, exist_ok=True)
    (app_data / "prefs.xml").write_text("x" * 1234)
    APPS.mkdir(parents=True, exist_ok=True)
    (APPS / f"io.github.Jimbambuli.AHL.{{pkg}}.desktop").write_text(
        f"[Desktop Entry]\\nType=Application\\nName={{lbl}}\\nExec=fake-ahl start {{pkg}}\\nX-AHL-Package={{pkg}}\\n"
    )
    print("Success")
    sys.exit(0)
if len(args) >= 2 and args[0] == "--remove":
    pkg = args[1]
    purge = "--purge" in args
    d = load()
    d.pop(pkg, None)
    save(d)
    (APPS / f"io.github.Jimbambuli.AHL.{{pkg}}.desktop").unlink(missing_ok=True)
    if purge:
        import shutil
        shutil.rmtree(DATA / "apps" / pkg, ignore_errors=True)
    print("Success")
    sys.exit(0)
if len(args) == 2 and args[0] == "start":
    print(f"Started {{args[1]}}")
    sys.exit(0)
sys.exit(2)
""",
    )


def make_fake_atl(bin_dir: Path, data_dir: Path, apps_dir: Path, log_file: Path) -> tuple[Path, Path]:
    db = bin_dir / "atl-db.json"
    atl_app = write_exec(
        bin_dir / "fake-atl-app",
        f"""
import json, os, pathlib, shutil, sys
DB = pathlib.Path({str(db)!r})
DATA = pathlib.Path({str(data_dir)!r})
APPS = pathlib.Path({str(apps_dir)!r})
LOG = pathlib.Path({str(log_file)!r})
def load():
    return json.loads(DB.read_text()) if DB.exists() else {{}}
def save(d):
    DB.write_text(json.dumps(d))
def rec(args):
    with LOG.open("a") as f:
        f.write(json.dumps(["atl-app", *args]) + "\\n")
args = sys.argv[1:]
rec(args)
if os.environ.get("FAKE_ATL_FAIL"):
    rc = int(os.environ["FAKE_ATL_FAIL"])
    sys.stderr.write(os.environ.get("FAKE_ATL_ERR", "atl-app: failed\\n"))
    sys.exit(rc)
if args == ["list"]:
    for pkg, info in sorted(load().items()):
        print(f"{{pkg}}\\t{{info['version']}}\\t{{info['label']}}")
    sys.exit(0)
if args and args[0] == "install":
    apk = pathlib.Path(args[1])
    pkg = os.environ.get("FAKE_ATL_PKG", apk.stem)
    ver = os.environ.get("FAKE_ATL_VER", "1.0")
    lbl = os.environ.get("FAKE_ATL_LBL", pkg)
    d = load()
    d[pkg] = {{"label": lbl, "version": ver}}
    save(d)
    home = DATA / pkg
    (home / "data").mkdir(parents=True, exist_ok=True)
    (home / "cache").mkdir(parents=True, exist_ok=True)
    (home / "data" / "state.db").write_bytes(b"z" * 2048)
    shutil.copyfile(apk, home / f"{{pkg}}.apk")
    if "--no-net" in args:
        (home / "no-net").touch()
    elif "--net" in args:
        (home / "no-net").unlink(missing_ok=True)
    APPS.mkdir(parents=True, exist_ok=True)
    (APPS / f"{{pkg}}.desktop").write_text(
        f"[Desktop Entry]\\nType=Application\\nName={{lbl}}\\nExec=fake-atl-open {{pkg}}\\nX-ATL-Package={{pkg}}\\nX-ATL-Version={{ver}}\\n"
    )
    print(f"Installed {{lbl}} {{ver}}")
    sys.exit(0)
if len(args) >= 2 and args[0] == "remove":
    pkg = args[1]
    keep = "--keep-data" in args
    d = load()
    d.pop(pkg, None)
    save(d)
    (APPS / f"{{pkg}}.desktop").unlink(missing_ok=True)
    if keep:
        (DATA / pkg / f"{{pkg}}.apk").unlink(missing_ok=True)
    else:
        shutil.rmtree(DATA / pkg, ignore_errors=True)
    print(f"Removed {{pkg}}")
    sys.exit(0)
sys.exit(2)
""",
    )
    atl_open = write_exec(
        bin_dir / "fake-atl-open",
        f"""
import json, os, pathlib, sys
LOG = pathlib.Path({str(log_file)!r})
with LOG.open("a") as f:
    f.write(json.dumps(["atl-open", *sys.argv[1:]]) + "\\n")
if os.environ.get("FAKE_ATL_OPEN_FAIL"):
    sys.stderr.write("FATAL EXCEPTION: main\\njava.lang.RuntimeException: boom\\n")
    sys.exit(1)
print(f"Opened {{sys.argv[1]}}")
""",
    )
    return atl_app, atl_open


def make_bundle(dest: Path, base_apk: Path) -> Path:
    with zipfile.ZipFile(dest, "w") as zf:
        zf.write(base_apk, arcname="base.apk")
    return dest


@unittest.skipUnless(SAMPLE_APK.is_file() and SAMPLE_APK_2.is_file(), "sample panel APKs not present")
class AndroidAppTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="android-app-test-")
        root = Path(self.tmp.name)
        self.bin_dir = root / "bin"
        self.bin_dir.mkdir()
        self.data_home = root / "share"
        self.ahl_data = self.data_home / "ahl"
        self.atl_data = self.data_home / "atl-apps"
        self.apps_dir = self.data_home / "applications"
        self.state_file = self.data_home / "android-app" / "apps.json"
        self.log_file = root / "calls.jsonl"
        self.fake_ahl = make_fake_ahl(self.bin_dir, self.ahl_data, self.apps_dir, self.log_file)
        self.fake_atl_app, self.fake_atl_open = make_fake_atl(self.bin_dir, self.atl_data, self.apps_dir, self.log_file)
        self.env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(root / "home"),
            "XDG_DATA_HOME": str(self.data_home),
            "ANDROID_APP_STATE": str(self.state_file),
            "ANDROID_APP_APPLICATIONS_DIR": str(self.apps_dir),
            "ANDROID_APP_AHL_DATA": str(self.ahl_data),
            "ANDROID_APP_ATL_DATA": str(self.atl_data),
            "AHL_CMD": str(self.fake_ahl),
            "ATL_APP_CMD": str(self.fake_atl_app),
            "ATL_OPEN_CMD": str(self.fake_atl_open),
        }

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_cli(self, *args: str, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
        env = dict(self.env)
        if extra_env:
            env.update(extra_env)
        return subprocess.run([str(TOOL), *args], capture_output=True, text=True, env=env, timeout=20)

    def calls(self) -> list[list[str]]:
        if not self.log_file.exists():
            return []
        return [json.loads(line) for line in self.log_file.read_text().splitlines() if line.strip()]

    def test_default_selects_ahl_and_records_json(self) -> None:
        r = self.run_cli("install", str(SAMPLE_APK))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("on ahl", r.stdout)
        state = json.loads(self.state_file.read_text())
        self.assertIn("org.fossify.clock", state["apps"])
        self.assertEqual(state["apps"]["org.fossify.clock"]["runtime"], "ahl")
        # Only one desktop file created (AHL's)
        entries = list(self.apps_dir.glob("*.desktop"))
        self.assertEqual(len(entries), 1)
        self.assertTrue(entries[0].name.startswith("io.github.Jimbambuli.AHL."))

    def test_fallback_to_atl_when_only_atl_available(self) -> None:
        r = self.run_cli("install", str(SAMPLE_APK), extra_env={"AHL_CMD": ""})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("on atl", r.stdout)
        state = json.loads(self.state_file.read_text())
        self.assertEqual(state["apps"]["org.fossify.clock"]["runtime"], "atl")

    def test_explicit_atl_install_info_launch_remove(self) -> None:
        r = self.run_cli("install", str(SAMPLE_APK), "--runtime", "atl", "--no-net")
        self.assertEqual(r.returncode, 0, r.stderr)
        info = self.run_cli("info", "org.fossify.clock", "--json")
        self.assertEqual(info.returncode, 0, info.stderr)
        data = json.loads(info.stdout)
        self.assertEqual(data["runtime"], "atl")
        self.assertTrue(data["managed"])
        self.assertTrue(data["net_blocked"])
        self.assertEqual(data["data_bytes"], 2048)
        self.assertEqual(data["launcher_entries"], ["atl"])
        self.assertGreater(len(data["permissions"]), 0)

        launch = self.run_cli("launch", "org.fossify.clock")
        self.assertEqual(launch.returncode, 0, launch.stderr)
        self.assertTrue(any(c[0] == "atl-open" and "net" not in c for c in self.calls()))

        rem = self.run_cli("remove", "org.fossify.clock")
        self.assertEqual(rem.returncode, 0, rem.stderr)
        self.assertFalse((self.atl_data / "org.fossify.clock").exists())
        state = json.loads(self.state_file.read_text())
        self.assertNotIn("org.fossify.clock", state["apps"])

    def test_refuses_runtime_switch_and_preserves_data(self) -> None:
        r1 = self.run_cli("install", str(SAMPLE_APK), "--runtime", "ahl")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        r2 = self.run_cli("install", str(SAMPLE_APK), "--runtime", "atl")
        self.assertNotEqual(r2.returncode, 0)
        self.assertIn("will not switch or move data", r2.stderr)
        # Re-install without --runtime stays on ahl
        r3 = self.run_cli("install", str(SAMPLE_APK))
        self.assertEqual(r3.returncode, 0, r3.stderr)
        self.assertIn("Updated", r3.stdout)
        self.assertIn("on ahl", r3.stdout)
        self.assertTrue((self.ahl_data / "apps" / "org.fossify.clock" / "prefs.xml").exists())

    def test_unmanaged_install_can_be_listed_but_not_touched(self) -> None:
        # Simulate pre-existing unmanaged app in AHL
        self.apps_dir.mkdir(parents=True, exist_ok=True)
        dt_file = self.apps_dir / "io.github.Jimbambuli.AHL.org.fossify.notes.desktop"
        dt_file.write_text(
            "[Desktop Entry]\nType=Application\nName=Notes\nExec=fake-ahl start org.fossify.notes\nX-AHL-Package=org.fossify.notes\n"
        )
        lst = self.run_cli("list")
        self.assertEqual(lst.returncode, 0, lst.stderr)
        self.assertIn("org.fossify.notes", lst.stdout)
        self.assertIn("unmanaged", lst.stdout)

        # Refuse to remove
        rem = self.run_cli("remove", "org.fossify.notes")
        self.assertNotEqual(rem.returncode, 0)
        self.assertIn("refusing to remove", rem.stderr)
        self.assertTrue(dt_file.exists())

        # Refuse to install over it on same or other runtime
        ins1 = self.run_cli("install", str(SAMPLE_APK_2), "--runtime", "ahl")
        self.assertNotEqual(ins1.returncode, 0)
        self.assertIn("outside android-app", ins1.stderr)
        ins2 = self.run_cli("install", str(SAMPLE_APK_2), "--runtime", "atl")
        self.assertNotEqual(ins2.returncode, 0)
        self.assertIn("duplicate", ins2.stderr)

    def test_doctor_reports_install_and_launch_failures_and_ahl_log(self) -> None:
        # Install failure recorded even though app is not in apps{}
        r = self.run_cli(
            "install",
            str(SAMPLE_APK),
            "--runtime",
            "ahl",
            extra_env={"FAKE_AHL_FAIL": "8", "FAKE_AHL_ERR": "Failure [INSTALL_FAILED_DEPRECATED_SDK_VERSION]\n"},
        )
        self.assertEqual(r.returncode, 8)
        self.assertIn("--allow-old-target", r.stderr)
        doc = self.run_cli("doctor", "org.fossify.clock")
        self.assertEqual(doc.returncode, 0, doc.stderr)
        self.assertIn("install failed (exit 8)", doc.stdout)

        # Now install cleanly on ATL, fail launch, verify doctor shows it
        r2 = self.run_cli("install", str(SAMPLE_APK), "--runtime", "atl")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        l = self.run_cli("launch", "org.fossify.clock", extra_env={"FAKE_ATL_OPEN_FAIL": "1"})
        self.assertNotEqual(l.returncode, 0)
        doc2 = self.run_cli("doctor", "org.fossify.clock")
        self.assertIn("launch failed (exit 1)", doc2.stdout)
        self.assertIn("FATAL EXCEPTION", doc2.stdout)

        # Also verify AHL runtime log parsing
        log_dir = self.ahl_data / "log"
        log_dir.mkdir(parents=True, exist_ok=True)
        (log_dir / "org.fossify.notes.log").write_text(
            "12-30 10:00:00.000 1 1 I Init: ok\n"
            "12-30 10:00:01.000 1 1 E AndroidRuntime: FATAL EXCEPTION: main\n"
            "12-30 10:00:01.001 1 1 E AndroidRuntime: java.lang.UnsatisfiedLinkError: dlopen failed\n"
        )
        self.apps_dir.mkdir(parents=True, exist_ok=True)
        (self.apps_dir / "io.github.Jimbambuli.AHL.org.fossify.notes.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Notes\nX-AHL-Package=org.fossify.notes\n"
        )
        doc3 = self.run_cli("doctor", "org.fossify.notes")
        self.assertIn("UnsatisfiedLinkError", doc3.stdout)

        # Benign W-level caught exceptions and android.xr flag noise should not trigger doctor
        (log_dir / "org.fossify.notes.log").write_text(
            "12-30 15:27:03.928 3143 34 E FeatureFlagsImplExport: android.os.flagging.AconfigStorageReadException: ERROR_PACKAGE_NOT_FOUND: package android.xr cannot be found\n"
            "12-30 15:27:03.928 3143 34 W MediaPlayer: java.lang.NullPointerException: uri\n"
            "12-30 15:27:04.002 3143 51 W MediaPlayer: java.io.FileNotFoundException: open failed: ENOENT\n"
        )
        doc4 = self.run_cli("doctor", "org.fossify.notes")
        self.assertIn("No failures recorded.", doc4.stdout)

    def test_duplicate_icon_detection(self) -> None:
        self.apps_dir.mkdir(parents=True, exist_ok=True)
        (self.apps_dir / "io.github.Jimbambuli.AHL.org.fossify.clock.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Clock\nX-AHL-Package=org.fossify.clock\n"
        )
        (self.apps_dir / "org.fossify.clock.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=Clock\nX-ATL-Package=org.fossify.clock\n"
        )
        lst = self.run_cli("list")
        self.assertEqual(lst.returncode, 0, lst.stderr)
        self.assertIn("duplicate icon", lst.stdout)

    def test_bundle_refused_on_atl_and_allowed_on_ahl(self) -> None:
        bundle = make_bundle(Path(self.tmp.name) / "clock.apks", SAMPLE_APK)
        r_atl = self.run_cli("install", str(bundle), "--runtime", "atl")
        self.assertNotEqual(r_atl.returncode, 0)
        self.assertIn("split bundles", r_atl.stderr)
        r_ahl = self.run_cli("install", str(bundle))
        self.assertEqual(r_ahl.returncode, 0, r_ahl.stderr)
        self.assertIn("split bundle requires ahl", r_ahl.stdout)

    def test_keep_data_on_remove(self) -> None:
        self.run_cli("install", str(SAMPLE_APK), "--runtime", "ahl")
        r = self.run_cli("remove", "org.fossify.clock", "--keep-data")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.ahl_data / "apps" / "org.fossify.clock" / "prefs.xml").exists())
        self.assertIn(["ahl", "--remove", "org.fossify.clock"], self.calls())


if __name__ == "__main__":
    unittest.main()
