#!/usr/bin/env python3
"""Host-side durability and interruption tests for atl/phone/atl-app and atl/phone/atl-open.

Complements atl/phone/test/app.sh by covering cases app.sh does not:
- real v1 -> v2 upgrade and v2 -> v1 downgrade with full data/cache/keyring markers
- real wrong-key APK refusal and compressed AndroidManifest.xml zlib.error handling
- pre-existing half-written new.part recovery and flock recovery after SIGKILL
- remove --keep-data with failed/wrong-key reinstalls and full remove + clean reinstall
- atomic replace() verification on interrupted write for signer and .desktop
- damaged/partial/empty signer and truncated .desktop fail-closed behavior
- failed os.replace() leaving no-net, signer, .desktop, data, and checking new.part cleanup
- missing signer with corrupt target APK (and recovery via remove --keep-data)
- atl-open XDG_DATA_HOME vs HOME data location

Runs entirely against disposable temporary XDG_DATA_HOME and HOME directories.
Never edits atl/phone/atl-app or atl/phone/atl-open.
"""
import hashlib
import importlib.machinery
import importlib.util
import io
import os
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ATL_APP = REPO / 'atl/phone/atl-app'
ATL_OPEN = REPO / 'atl/phone/atl-open'
OUT = HERE / 'out'
V1 = OUT / 'v1.apk'
V2 = OUT / 'v2.apk'
V2_OTHER = OUT / 'v2-otherkey.apk'
PKG = 'durability.atl'

results = []


def record(name, ok, detail=''):
    results.append((name, ok, detail))
    status = 'PASS' if ok else 'FAIL'
    suffix = f'  ({detail})' if detail else ''
    print(f'{status:4s}  app:{name}{suffix}', flush=True)


def run_app(env, *args):
    return subprocess.run([str(ATL_APP), *args], env=env, capture_output=True, text=True)


def make_env(xdg):
    env = os.environ.copy()
    env['XDG_DATA_HOME'] = str(xdg)
    # Prevent systemctl --user calls from touching real user units
    env['PATH'] = f'/nonexistent:{env.get("PATH", "")}'
    return env


def seed_data(home, marker):
    d = home / 'data'
    c = home / 'cache'
    (d / f'{PKG}.apk_/files').mkdir(parents=True, exist_ok=True)
    (d / f'{PKG}.apk_/shared_prefs').mkdir(parents=True, exist_ok=True)
    (d / f'{PKG}.apk_/databases').mkdir(parents=True, exist_ok=True)
    c.mkdir(parents=True, exist_ok=True)
    (d / f'{PKG}.apk_/files/keep.txt').write_text(marker)
    (d / f'{PKG}.apk_/shared_prefs/p.xml').write_text(f'<map><string name="m">{marker}</string></map>')
    (d / f'{PKG}.apk_/databases/dur.db').write_text(marker)
    (c / 'cache.txt').write_text(f'{marker}-cache')
    (d / 'keyring.word').write_text('dummy-word\n')


def data_intact(home, marker):
    d = home / 'data'
    c = home / 'cache'
    return (
        (d / f'{PKG}.apk_/files/keep.txt').is_file()
        and (d / f'{PKG}.apk_/files/keep.txt').read_text() == marker
        and (d / f'{PKG}.apk_/shared_prefs/p.xml').is_file()
        and marker in (d / f'{PKG}.apk_/shared_prefs/p.xml').read_text()
        and (d / f'{PKG}.apk_/databases/dur.db').read_text() == marker
        and (c / 'cache.txt').read_text() == f'{marker}-cache'
        and (d / 'keyring.word').read_text() == 'dummy-word\n'
    )


def has_net(desktop):
    txt = desktop.read_text()
    return any(line.startswith('Exec=') and line.endswith(' net') for line in txt.splitlines())


def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load_atl_app_module():
    loader = importlib.machinery.SourceFileLoader('atl_app_mod', str(ATL_APP))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def make_corrupt_manifest_apk(src, dst):
    raw = bytearray(src.read_bytes())
    with zipfile.ZipFile(src) as z:
        info = z.getinfo('AndroidManifest.xml')
        assert info.compress_type == zipfile.ZIP_DEFLATED, f'expected deflated manifest, got {info.compress_type}'
        fn_len, ex_len = struct.unpack_from('<HH', raw, info.header_offset + 26)
        data_off = info.header_offset + 30 + fn_len + ex_len
    flip_at = data_off + min(10, info.compress_size - 1)
    raw[flip_at] ^= 0x01
    # Confirm this actually triggers zlib.error when reading AndroidManifest.xml
    hit_zlib = False
    try:
        zipfile.ZipFile(io.BytesIO(raw)).read('AndroidManifest.xml')
    except zlib.error:
        hit_zlib = True
    assert hit_zlib, f'flip at offset {flip_at} did not trigger zlib.error'
    dst.write_bytes(raw)
    return flip_at


def main():
    for p in (V1, V2, V2_OTHER):
        if not p.is_file():
            sys.exit(f'missing {p}; run atl/durability/build.sh first')

    tmp_base = Path(os.environ.get('TMPDIR') or (Path.home() / '.cache/atl-gem-durability'))
    tmp_base.mkdir(parents=True, exist_ok=True)
    os.environ['TMPDIR'] = str(tmp_base)

    with tempfile.TemporaryDirectory(prefix='atl-dur-app-', dir=tmp_base) as tmp:
        tmp = Path(tmp)
        xdg = tmp / 'xdg'
        xdg.mkdir()
        env = make_env(xdg)
        home = xdg / 'atl-apps' / PKG
        apk_dst = home / f'{PKG}.apk'
        desktop = xdg / 'applications' / f'{PKG}.desktop'
        icon = xdg / 'icons/hicolor/scalable/apps' / f'{PKG}.svg'
        signer = home / 'signer'
        no_net = home / 'no-net'
        part = home / 'new.part'
        lock = home / 'lock'

        # Setup initial install + full data markers
        r0 = run_app(env, 'install', str(V1), '--no-net')
        if r0.returncode != 0:
            sys.exit(f'setup install failed: {r0.stdout}{r0.stderr}')
        seed_data(home, 'v1-marker')

        # 1. Real v1 -> v2 upgrade preserves full data, cache, keyring, and --no-net
        r2 = run_app(env, 'install', str(V2))
        ok = (
            r2.returncode == 0
            and sha256(apk_dst) == sha256(V2)
            and 'X-ATL-Version=2.0' in desktop.read_text()
            and not has_net(desktop)
            and no_net.exists()
            and data_intact(home, 'v1-marker')
        )
        record('update_v1_to_v2_keeps_data_and_nonet', ok, r2.stderr.strip())

        # 2. Real differently-signed APK (v2-otherkey.apk) is refused and keeps v2 + signer + data
        signer_before = signer.read_text()
        r = run_app(env, 'install', str(V2_OTHER))
        ok = (
            r.returncode != 0
            and 'another key' in (r.stdout + r.stderr)
            and sha256(apk_dst) == sha256(V2)
            and signer.read_text() == signer_before
            and not part.exists()
            and data_intact(home, 'v1-marker')
        )
        record('update_wrong_signer_refused', ok, (r.stdout + r.stderr).strip())

        # 3. Corrupt (1-bit flip inside classes.dex) APK update refused cleanly
        bad_apk = tmp / 'corrupt-dex.apk'
        b = bytearray(V2.read_bytes())
        dex_pos = bytes(b).find(b'classes.dex')
        b[dex_pos + 120 if dex_pos >= 0 else len(b) // 2] ^= 0x01
        bad_apk.write_bytes(b)
        r = run_app(env, 'install', str(bad_apk))
        msg = (r.stdout + r.stderr).strip()
        ok = (
            r.returncode != 0
            and 'Traceback' not in msg
            and 'signature' in msg
            and sha256(apk_dst) == sha256(V2)
            and not has_net(desktop)
            and not part.exists()
            and data_intact(home, 'v1-marker')
        )
        record('corrupt_dex_update_refused_cleanly', ok, msg.splitlines()[0] if msg else '')

        # 4. Corrupt compressed AndroidManifest.xml (verified zlib.error) gives clean error, no traceback
        bad_manifest = tmp / 'corrupt-manifest.apk'
        flip_at = make_corrupt_manifest_apk(V2, bad_manifest)
        r = run_app(env, 'install', str(bad_manifest))
        msg = (r.stdout + r.stderr).strip()
        no_tb = 'Traceback' not in msg
        clean_msg = msg.startswith('atl-app: ')
        data_safe = sha256(apk_dst) == sha256(V2) and not part.exists() and data_intact(home, 'v1-marker')
        record(
            'corrupt_manifest_clean_error',
            r.returncode != 0 and no_tb and clean_msg and data_safe,
            f'offset={flip_at} rc={r.returncode} msg={msg.splitlines()[0] if msg else ""}',
        )

        # 5. Pre-existing half-written new.part does not hurt old APK; next update recovers
        part.write_bytes(V2.read_bytes()[:2048])
        pre_ok = sha256(apk_dst) == sha256(V2) and data_intact(home, 'v1-marker')
        r = run_app(env, 'install', str(V2), '--net')
        ok = (
            pre_ok
            and r.returncode == 0
            and not part.exists()
            and sha256(apk_dst) == sha256(V2)
            and has_net(desktop)
            and data_intact(home, 'v1-marker')
        )
        record('half_written_new_part_recovery', ok, r.stderr.strip())

        # 6. Downgrade v2 -> v1 (same key) preserves data and cache
        r = run_app(env, 'install', str(V1))
        ok = (
            r.returncode == 0
            and sha256(apk_dst) == sha256(V1)
            and 'X-ATL-Version=1.0' in desktop.read_text()
            and data_intact(home, 'v1-marker')
        )
        record('downgrade_v2_to_v1_same_key', ok, f'rc={r.returncode}')
        run_app(env, 'install', str(V2))

        # 7. Lock held blocks install & remove keeping data; SIGKILL releases lock and update succeeds
        holder = subprocess.Popen(
            ['bash', '-c', f'exec 9>>"{lock}"; flock 9; echo LOCKED; sleep 60'],
            stdout=subprocess.PIPE,
            text=True,
        )
        line = holder.stdout.readline().strip()
        assert line == 'LOCKED', line
        r_inst = run_app(env, 'install', str(V2), '--no-net')
        r_rem = run_app(env, 'remove', PKG)
        blocked_ok = (
            r_inst.returncode != 0
            and r_rem.returncode != 0
            and has_net(desktop)
            and data_intact(home, 'v1-marker')
        )
        os.kill(holder.pid, signal.SIGKILL)
        holder.wait(timeout=5)
        r_after = run_app(env, 'install', str(V2), '--no-net')
        ok = blocked_ok and r_after.returncode == 0 and not has_net(desktop) and data_intact(home, 'v1-marker')
        record('lock_recovers_after_sigkill', ok, f'blocked={blocked_ok} after_rc={r_after.returncode}')

        # 8. remove --keep-data preserves data, cache, signer, no-net; failed/wrong-key reinstalls keep data
        r_rm = run_app(env, 'remove', PKG, '--keep-data')
        kept_after_rm = (
            r_rm.returncode == 0
            and not apk_dst.exists()
            and not desktop.exists()
            and not icon.exists()
            and signer.is_file()
            and no_net.is_file()
            and data_intact(home, 'v1-marker')
        )
        r_bad = run_app(env, 'install', str(bad_apk))
        bad_kept = r_bad.returncode != 0 and home.is_dir() and data_intact(home, 'v1-marker')
        r_other = run_app(env, 'install', str(V2_OTHER))
        other_refused = (
            r_other.returncode != 0
            and 'another key' in (r_other.stdout + r_other.stderr)
            and data_intact(home, 'v1-marker')
        )
        r_re = run_app(env, 'install', str(V2))
        re_ok = (
            r_re.returncode == 0
            and desktop.is_file()
            and not has_net(desktop)
            and data_intact(home, 'v1-marker')
        )
        record(
            'remove_keep_data_and_reinstall',
            kept_after_rm and bad_kept and other_refused and re_ok,
            f'kept={kept_after_rm} bad_kept={bad_kept} other_refused={other_refused} re_ok={re_ok}',
        )

        # 9. Full remove wipes home, .desktop, icon; reinstall starts clean with net on
        r_full = run_app(env, 'remove', PKG)
        gone = (
            r_full.returncode == 0
            and not home.exists()
            and not desktop.exists()
            and not icon.exists()
        )
        r_fresh = run_app(env, 'install', str(V1))
        clean = (
            r_fresh.returncode == 0
            and not (home / 'data').exists()
            and not (home / 'cache').exists()
            and not no_net.exists()
            and has_net(desktop)
        )
        record('remove_full_and_reinstall_clean', gone and clean, f'gone={gone} clean={clean}')

        # Restore state with data for record/launcher/replace damage tests
        seed_data(home, 'v1-marker')
        orig_signer = signer.read_text()

        # 10. 0-byte signer refuses real differently-signed APK (fail closed, data & old APK kept)
        signer.write_text('')
        r_empty_other = run_app(env, 'install', str(V2_OTHER))
        r_empty_same = run_app(env, 'install', str(V2))
        ok = (
            r_empty_other.returncode != 0
            and 'another key' in (r_empty_other.stdout + r_empty_other.stderr)
            and r_empty_same.returncode != 0
            and sha256(apk_dst) == sha256(V1)
            and data_intact(home, 'v1-marker')
        )
        record(
            'empty_signer_blocks_other_key',
            ok,
            f'other_rc={r_empty_other.returncode} same_rc={r_empty_same.returncode}',
        )

        # 11. Truncated (16-byte) signer fails closed (refuses even same-key update, protects data)
        signer.write_text(orig_signer[:16])
        r_stuck = run_app(env, 'install', str(V2))
        ok = (
            r_stuck.returncode != 0
            and 'another key' in (r_stuck.stdout + r_stuck.stderr)
            and sha256(apk_dst) == sha256(V1)
            and data_intact(home, 'v1-marker')
        )
        record('partial_signer_fails_closed', ok, f'rc={r_stuck.returncode}')
        signer.write_text(orig_signer)

        # 12. replace() writes atomically (temp + fsync + os.replace); interrupted write leaves target intact
        mod = load_atl_app_module()
        src_text = ATL_APP.read_text()
        target_rec = tmp / 'atomic-test.txt'
        target_rec.write_text('ORIGINAL\n')
        fsync_called = False
        orig_fsync = os.fsync

        def spy_fsync(fd):
            nonlocal fsync_called
            fsync_called = True
            return orig_fsync(fd)

        def boom_open(path, mode='r', *a, **kw):
            class FailingWriter:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    return False

                def write(self, s):
                    raise OSError('simulated crash mid-write')

                def flush(self):
                    pass

                def fileno(self):
                    return 0

            return FailingWriter()

        with mock.patch.object(mod.os, 'fsync', spy_fsync):
            mod.replace(target_rec, 'UPDATED\n')
        ok_good = fsync_called and target_rec.read_text() == 'UPDATED\n' and not target_rec.with_name(target_rec.name + '.new').exists()

        target_rec.write_text('ORIGINAL\n')
        crashed = False
        with mock.patch('builtins.open', boom_open):
            try:
                mod.replace(target_rec, 'PARTIAL')
            except OSError:
                crashed = True
        ok_crash = crashed and target_rec.read_text() == 'ORIGINAL\n'
        uses_replace = 'replace(record, who' in src_text and 'replace(entry(apk.package),' in src_text
        record(
            'replace_atomicity_on_interrupted_write',
            ok_good and ok_crash and uses_replace,
            f'fsync={fsync_called} crash_kept={ok_crash} uses_replace={uses_replace}',
        )

        # 13. Missing signer + corrupt target APK fails closed; remove --keep-data + install recovers
        signer.unlink(missing_ok=True)
        apk_dst.write_bytes(V1.read_bytes()[:2048])
        r_corrupt_target = run_app(env, 'install', str(V2))
        fails_closed = (
            r_corrupt_target.returncode != 0
            and 'signature does not hold' in (r_corrupt_target.stdout + r_corrupt_target.stderr)
            and data_intact(home, 'v1-marker')
        )
        r_kd = run_app(env, 'remove', PKG, '--keep-data')
        r_rec = run_app(env, 'install', str(V2))
        recovered = r_kd.returncode == 0 and r_rec.returncode == 0 and data_intact(home, 'v1-marker')
        record(
            'missing_signer_corrupt_target_fails_closed_and_recovers',
            fails_closed and recovered,
            f'fails_closed={fails_closed} recovered={recovered}',
        )

        # 14. Missing signer + valid target APK + no-net omitted in desktop Exec -> keeps no-net
        run_app(env, 'install', str(V1), '--no-net')
        signer.unlink(missing_ok=True)
        no_net.unlink(missing_ok=True)
        r_keep_nonet = run_app(env, 'install', str(V2))
        record(
            'missing_signer_keeps_nonet_from_desktop',
            r_keep_nonet.returncode == 0 and not has_net(desktop) and no_net.exists() and signer.is_file(),
            f'has_net={has_net(desktop)} no_net_exists={no_net.exists()}',
        )

        # 15 & 16. Failed os.replace(part, target): neither preference nor records change; check new.part cleanup
        # Test both directions: --net -> --no-net and --no-net -> --net
        backup_apk = tmp / 'backup.apk'
        part_left_any = False
        state_kept_all = True
        details = []
        for start_flag, try_flag in (('--net', '--no-net'), ('--no-net', '--net')):
            run_app(env, 'install', str(V2), start_flag)
            shutil.copyfile(apk_dst, backup_apk)
            nonet_before = no_net.exists()
            signer_before = signer.read_text()
            desk_before = desktop.read_text()
            apk_dst.unlink()
            apk_dst.mkdir()  # forces os.replace(file, dir) -> IsADirectoryError (OSError)
            r_fail = run_app(env, 'install', str(V2), try_flag)
            nonet_after = no_net.exists()
            signer_after = signer.read_text()
            desk_after = desktop.read_text()
            part_left = part.exists()
            part_left_any = part_left_any or part_left
            kept = (
                r_fail.returncode != 0
                and nonet_after == nonet_before
                and signer_after == signer_before
                and desk_after == desk_before
                and data_intact(home, 'v1-marker')
            )
            state_kept_all = state_kept_all and kept
            details.append(f'{start_flag}->{try_flag}:rc={r_fail.returncode},kept={kept},part_left={part_left}')
            apk_dst.rmdir()
            shutil.copyfile(backup_apk, apk_dst)
            part.unlink(missing_ok=True)
        record('failed_replace_keeps_state', state_kept_all, '; '.join(details))
        record(
            'failed_replace_cleans_part',
            not part_left_any,
            'new.part left behind after OSError in os.replace' if part_left_any else 'cleaned',
        )

        # 17. Externally truncated .desktop fails closed (protects foreign launcher entries) and keeps data
        run_app(env, 'install', str(V2), '--net')
        desktop.write_text('[Desktop En')
        r_desk_i = run_app(env, 'install', str(V2))
        r_desk_r = run_app(env, 'remove', PKG)
        ok = (
            r_desk_i.returncode != 0
            and 'something else is in the launcher' in (r_desk_i.stdout + r_desk_i.stderr)
            and r_desk_r.returncode != 0
            and desktop.read_text() == '[Desktop En'
            and data_intact(home, 'v1-marker')
        )
        record(
            'truncated_desktop_fails_closed',
            ok,
            f'inst_rc={r_desk_i.returncode} rem_rc={r_desk_r.returncode}',
        )

        # 18. atl-open respects XDG_DATA_HOME?
        fake_home = tmp / 'fake-home'
        fake_xdg = tmp / 'fake-xdg'
        fake_bin = tmp / 'fake-bin'
        fake_run = tmp / 'fake-run'
        fake_home.mkdir()
        fake_xdg.mkdir()
        fake_bin.mkdir()
        fake_run.mkdir(mode=0o700)
        stub = fake_bin / 'atl-wayland-box'
        stub.write_text('#!/bin/sh\nexit 0\n')
        stub.chmod(0o755)
        oenv = os.environ.copy()
        oenv['HOME'] = str(fake_home)
        oenv['XDG_DATA_HOME'] = str(fake_xdg)
        oenv['XDG_RUNTIME_DIR'] = str(fake_run)
        oenv['PATH'] = f'{fake_bin}:{oenv.get("PATH", "")}'
        oenv['ATL_PORTAL'] = '0'
        oenv['ATL_SENSORS'] = '0'
        subprocess.run([str(ATL_OPEN), PKG, str(V1)], env=oenv, capture_output=True, text=True, timeout=15)
        used_xdg = (fake_xdg / 'atl-apps' / PKG).exists()
        used_home = (fake_home / '.local/share/atl-apps' / PKG).exists()
        record(
            'atl_open_respects_xdg_data_home',
            used_xdg and not used_home,
            f'used_xdg={used_xdg} used_home_default={used_home}',
        )

    if not results:
        print('SUMMARY atl-app/atl-open: 0 passed, 0 failed (0 total)')
        return 1
    passed = sum(1 for _, ok, _ in results if ok)
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f'\nSUMMARY atl-app/atl-open: {passed} passed, {failed} failed ({len(results)} total)')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
