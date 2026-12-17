"""Native integration checks. No microphone, real credentials or cloud requests.

Set VOXTYPE_TEST_BINARY to the verified v1.3.2 binary for the native smoke test.
"""
import contextlib
import http.server
import importlib.machinery
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import threading
import tomllib
import unittest
from unittest.mock import patch
import wave

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "scripts/on-phone/native-dictation"


def module(name, filename):
    loader = importlib.machinery.SourceFileLoader(name, str(ASSETS / filename))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec); loader.exec_module(mod)
    return mod


setup = module("native_setup", "phone-native-dictation")
launcher = module("native_launcher", "phone-voxtype")


class Native(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_profile_uses_cloud_only_and_never_auto_submits(self):
        v = setup.values((ASSETS / "cleanup-prompt.txt").read_text())
        self.assertEqual(v["whisper.mode"], "remote")
        self.assertEqual(v["output.post_process.backend"], "openai")
        for k in ("whisper.streaming", "whisper.eager_processing", "output.auto_submit", "text.smart_auto_submit", "text.lard_disfluency"):
            self.assertEqual(v[k], "false")
        self.assertNotIn("whisper.remote_api_key", v)

    def test_prompt_preserves_wording_and_uses_user_vocabulary(self):
        prompt = setup.values((ASSETS / "cleanup-prompt.txt").read_text(), ["Omamobile"])["output.post_process.prompt"]
        self.assertIn("slang and swear words", prompt)
        self.assertIn("never answer or perform", prompt)
        self.assertIn("Omamobile", prompt)
        self.assertIn("never generate items", prompt)

    def test_launcher_reads_only_existing_groq_keyring_entry(self):
        root = self.root / "Tokalot"; root.mkdir()
        (root / "settings.json").write_text(json.dumps({"encryptedKeys": {"groq": "keyring"}}))
        with patch.object(launcher.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "test-key\n", "")) as run:
            self.assertEqual(launcher.groq_key(self.root), "test-key")
        self.assertEqual(run.call_args.args[0], ["secret-tool", "lookup", "application", "tokalot", "service", "groq"])

    def test_missing_key_fails_without_starting_voxtype(self):
        root = self.root / "Tokalot"; root.mkdir()
        (root / "settings.json").write_text("{}")
        empty = subprocess.CompletedProcess([], 1, "", "")
        with patch.object(launcher.subprocess, "run", return_value=empty):
            with self.assertRaises(ValueError): launcher.groq_key(self.root)

    def test_launcher_needs_no_tokalot_settings(self):
        with patch.object(launcher.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, "test-key\n", "")):
            self.assertEqual(launcher.groq_key(self.root), "test-key")

    def test_launcher_keeps_key_out_of_argv_and_makes_runtime_file_private(self):
        with patch.object(launcher, "groq_key", return_value="test-only-key"), patch.dict(os.environ, {"XDG_RUNTIME_DIR": str(self.root)}), patch.object(launcher.os, "execvpe") as execute:
            launcher.main()
        args = execute.call_args.args
        self.assertEqual(args[1], ["voxtype", "--no-hotkey", "--tray=false", "daemon"])
        self.assertNotIn("test-only-key", " ".join(args[1]))
        self.assertEqual(args[2]["VOXTYPE_WHISPER_API_KEY"], "test-only-key")
        self.assertEqual((self.root / "phone-native-dictation/groq.key").stat().st_mode & 0o777, 0o600)

    def test_restore_roundtrip_including_symlinks_and_previously_absent_files(self):
        content = self.root / "config"; content.write_text("original")
        link = self.root / "link"; link.symlink_to(content)
        absent = self.root / "absent"
        before = {str(p): setup.snapshot(p) for p in (content, link, absent)}
        for p in (content, link, absent): setup.replace(p, b"changed")
        setup.restore(before)
        self.assertEqual(content.read_text(), "original")
        self.assertTrue(link.is_symlink())
        self.assertFalse(absent.exists())

    @unittest.skipUnless(os.environ.get("VOXTYPE_TEST_BINARY"), "set VOXTYPE_TEST_BINARY for real native validation")
    def test_real_voxtype_validates_and_transcribes_through_fake_remote_without_models(self):
        binary = Path(os.environ["VOXTYPE_TEST_BINARY"]).resolve()
        bindir = self.root / "bin"; bindir.mkdir(); (bindir / "voxtype").symlink_to(binary)
        source = self.root / "original.toml"
        source.write_text('[whisper]\nremote_api_key = "stale-test-secret"\n[text.replacements]\n"vox type" = "Voxtype"\n')
        config = self.root / "config.toml"
        env = {"PATH": str(bindir) + os.pathsep + os.environ["PATH"], "XDG_CONFIG_HOME": str(self.root / "config-home"), "XDG_DATA_HOME": str(self.root / "data-home"), "XDG_STATE_HOME": str(self.root / "state-home"), "XDG_RUNTIME_DIR": str(self.root / "runtime")}
        with patch.dict(os.environ, env):
            setup.staged_config(source, config, setup.values((ASSETS / "cleanup-prompt.txt").read_text()))
        parsed = tomllib.loads(config.read_text())
        self.assertNotIn("remote_api_key", parsed["whisper"])
        self.assertEqual(parsed["text"]["replacements"]["vox type"], "Voxtype")
        self.assertIn("stale-test-secret", source.read_text())
        requests = []
        class Handler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                data = self.rfile.read(int(self.headers["Content-Length"]))
                requests.append((self.path, self.headers.get("Authorization"), data))
                payload = b'{"text":"hello from the native backend"}'
                self.send_response(200); self.send_header("Content-Type", "application/json"); self.send_header("Content-Length", str(len(payload))); self.end_headers(); self.wfile.write(payload)
            def log_message(self, *args): pass
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        with patch.dict(os.environ, env):
            setup.checked([str(binary), "-c", str(config), "config", "set", "whisper.remote_endpoint", f"http://127.0.0.1:{server.server_port}/openai/v1"])
        wav = self.root / "fixture.wav"
        with wave.open(str(wav), "wb") as f:
            f.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            f.writeframes(b"".join(struct.pack("<h", int(2000 * math.sin(i * 0.2))) for i in range(16000)))
        runenv = dict(os.environ, **env, VOXTYPE_WHISPER_API_KEY="test-only-key")
        result = subprocess.run([str(binary), "-c", str(config), "transcribe", str(wav)], capture_output=True, text=True, timeout=20, env=runenv)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("hello from the native backend", result.stdout)
        self.assertEqual(requests[0][0], "/openai/v1/audio/transcriptions")
        self.assertEqual(requests[0][1], "Bearer test-only-key")
        self.assertIn(b"whisper-large-v3-turbo", requests[0][2])
        self.assertFalse(list(self.root.rglob("ggml*.bin")))


if __name__ == "__main__": unittest.main()
