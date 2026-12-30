#!/usr/bin/env python3
"""Durability tests for AHL (runs durability.atl v1/v2 APKs on an isolated AHL broker).

Usage:
  AHL_BIN=/path/to/AppRun python3 atl/durability/test_ahl.py

Env:
  AHL_BIN     Path to AHL AppRun / binary (or `ahl` on PATH)
  AHL_WORK    Optional work root (must keep $AHL_WORK/home/.local/share/ahl <= 78 bytes)
  REF_TMP     Parent dir for temporary AHL_WORK (default: $HOME/.cache/ahl-conf)
"""
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
V1 = OUT / 'v1.apk'
V2 = OUT / 'v2.apk'
V2_OTHER = OUT / 'v2-otherkey.apk'
PKG = 'durability.atl'
ACT = f'{PKG}/.MainActivity'

results = []


def record(name, ok, detail=''):
    results.append((name, ok, detail))
    status = 'PASS' if ok else 'FAIL'
    suffix = f'  ({detail})' if detail else ''
    print(f'{status:4s}  ahl:{name}{suffix}', flush=True)


def parse_kv(log_text, prefix):
    found = None
    marker = f'ATLDUR {prefix} '
    for line in log_text.splitlines():
        idx = line.find(marker)
        if idx >= 0:
            found = line[idx + len(marker):].strip()
    if found is None:
        return None
    out = {}
    for tok in found.split():
        if '=' in tok:
            k, v = tok.split('=', 1)
            out[k] = v
    return out


def find_my_app_pids(pkg, ahl_home):
    """Restrict PID lookup to processes belonging to our isolated AHL_HOME."""
    marker = str(ahl_home).encode('utf-8')
    marker_s = str(ahl_home)
    pids = []
    for p in Path('/proc').iterdir():
        if not p.name.isdigit():
            continue
        try:
            raw = (p / 'cmdline').read_bytes()
            name = raw.split(b'\x00', 1)[0].decode('utf-8', errors='replace')
            if name != pkg and not name.startswith(pkg + ':'):
                continue
            owned = False
            try:
                if marker in (p / 'environ').read_bytes():
                    owned = True
            except OSError:
                pass
            if not owned:
                try:
                    if marker_s in (p / 'mountinfo').read_text(errors='replace'):
                        owned = True
                except OSError:
                    pass
            if owned:
                pids.append(int(p.name))
        except OSError:
            continue
    return pids


class AhlEnv:
    def __init__(self, ahl_bin: Path, work: Path):
        self.ahl_bin = str(ahl_bin)
        self.work = work
        self.home = work / 'home'
        self.run = work / 'run'
        self.ahl_data = self.home / '.local' / 'share' / 'ahl'
        self.log_dir = self.ahl_data / 'log'
        self.apps_dir = self.ahl_data / 'apps'
        self.sway_proc = None
        self.dbus_proc = None
        self.env = None
        self.wd = None
        self.ss = None

    def start(self):
        self.home.mkdir(parents=True, exist_ok=True)
        self.run.mkdir(parents=True, exist_ok=True)
        os.chmod(self.run, 0o700)
        if len(str(self.ahl_data).encode('utf-8')) > 78:
            raise RuntimeError(f'AHL data path too long (>78 bytes): {self.ahl_data}')

        conf = self.work / 'sway.conf'
        conf.write_text(
            'output HEADLESS-1 resolution 1080x2400 scale 2.5\n'
            'default_border none\n'
            'xwayland disable\n'
            'workspace_layout tabbed\n'
        )
        sway_env = {
            'PATH': '/usr/bin',
            'HOME': str(self.home),
            'XDG_RUNTIME_DIR': str(self.run),
            'WLR_BACKENDS': 'headless',
            'WLR_LIBINPUT_NO_DEVICES': '1',
        }
        sway_log = open(self.work / 'sway.log', 'w')
        self.sway_proc = subprocess.Popen(
            ['sway', '-c', str(conf)],
            env=sway_env, stdout=sway_log, stderr=subprocess.STDOUT,
            start_new_session=True,
        )
        for _ in range(50):
            wds = sorted(p.name for p in self.run.glob('wayland-*') if p.is_socket())
            sss = sorted(str(p) for p in self.run.glob('sway-ipc.*') if p.is_socket())
            if wds and sss:
                self.wd, self.ss = wds[0], sss[0]
                break
            time.sleep(0.2)
        if not self.wd or not self.ss:
            raise RuntimeError(f'sway failed to start; see {self.work / "sway.log"}')

        # Start a private dbus-daemon for this AHL instance
        dbus_out = subprocess.check_output(
            ['dbus-daemon', '--session', '--fork', '--print-address=1', '--print-pid=1'],
            env={'PATH': '/usr/bin', 'HOME': str(self.home), 'XDG_RUNTIME_DIR': str(self.run)},
            text=True,
        ).splitlines()
        self.dbus_addr = dbus_out[0].strip()
        self.dbus_pid = int(dbus_out[1].strip())

        self.env = {
            'PATH': '/usr/bin',
            'HOME': str(self.home),
            'XDG_RUNTIME_DIR': str(self.run),
            'WAYLAND_DISPLAY': self.wd,
            'SWAYSOCK': self.ss,
            'DBUS_SESSION_BUS_ADDRESS': self.dbus_addr,
            'XDG_CURRENT_DESKTOP': 'sway',
            'AHL_SPLASH': '0',
        }
        self.ahl('boot', check=True, timeout=180)
        self.ahl('config', 'logs', 'verbose', check=True, timeout=30)

    def stop(self):
        if self.env:
            try:
                self.ahl('stop', check=False, timeout=45)
            except Exception:
                pass
        if getattr(self, 'dbus_pid', None):
            try:
                os.kill(self.dbus_pid, signal.SIGTERM)
            except OSError:
                pass
        if self.sway_proc:
            try:
                self.sway_proc.terminate()
                self.sway_proc.wait(timeout=10)
            except Exception:
                try:
                    self.sway_proc.kill()
                except Exception:
                    pass

    def ahl(self, *args, check=False, timeout=60):
        return subprocess.run(
            [self.ahl_bin, *args],
            env=self.env, capture_output=True, text=True, timeout=timeout, check=check,
        )

    def log_file(self, pkg=PKG):
        return self.log_dir / f'{pkg}.log'

    def log_offset(self, pkg=PKG):
        lf = self.log_file(pkg)
        return lf.stat().st_size if lf.exists() else 0

    def read_log_since(self, off, pkg=PKG):
        lf = self.log_file(pkg)
        if not lf.exists():
            return ''
        with open(lf, 'rb') as f:
            f.seek(off)
            return f.read().replace(b'\x00', b'').decode('utf-8', errors='replace')

    def force_stop(self, pkg=PKG):
        self.ahl('shell', 'cmd', 'activity', 'force-stop', pkg, timeout=20)

    def run_app(self, extras, kill_on=None, kill_delay=0.0, wait_for='ATLDUR ',
                wait_end=True, timeout_s=30):
        """Launch durability.atl with string extras dict; optionally SIGKILL on marker."""
        self.force_stop(PKG)
        time.sleep(0.3)
        off = self.log_offset(PKG)
        cmd = ['--size', '1080x2333', PKG, '--', '-n', ACT]
        for k, v in extras.items():
            cmd += ['--es', k, str(v)]
        self.ahl(*cmd, timeout=30)

        killed = False
        kill_detail = ''
        deadline = time.monotonic() + timeout_s
        if kill_on:
            hit = False
            while time.monotonic() < deadline:
                txt = self.read_log_since(off)
                if kill_on in txt:
                    hit = True
                    break
                time.sleep(0.02)
            if hit:
                if kill_delay > 0:
                    time.sleep(kill_delay)
                pids = find_my_app_pids(PKG, self.ahl_data)
                if pids:
                    for pid in pids:
                        try:
                            os.kill(pid, signal.SIGKILL)
                        except OSError:
                            pass
                    killed = True
                    kill_detail = f'killed={pids}'
                    time.sleep(0.3)
                    self.force_stop(PKG)
                else:
                    kill_detail = 'no_pid_found'
            else:
                kill_detail = 'marker_not_hit'
        elif wait_end:
            # Wait until app has logged expected output and process finishes (or timeout)
            end_markers = {
                'paths': 'ATLDUR PATHS_WROTE',
                'write_all': 'ATLDUR WROTE',
                'read_all': 'ATLDUR READ_DB',
                'upgrade_db': 'ATLDUR UPGRADED',
                'apply_test': 'ATLDUR APPLY_CALLED',
            }
            want = end_markers.get(extras.get('mode', 'read_all'), wait_for)
            while time.monotonic() < deadline:
                txt = self.read_log_since(off)
                if want in txt:
                    break
                time.sleep(0.1)
            time.sleep(0.5)
        return self.read_log_since(off), killed, kill_detail

    def run_read_all(self):
        log, _, _ = self.run_app({'mode': 'read_all'})
        return (
            parse_kv(log, 'READ_FILES') or {},
            parse_kv(log, 'READ_PREFS') or {},
            parse_kv(log, 'READ_DB') or {},
            log,
        )


def make_corrupt_apk(src: Path, dst: Path):
    """Copy APK and corrupt classes.dex inside the zip (simulates broken download)."""
    with zipfile.ZipFile(src, 'r') as zin, zipfile.ZipFile(dst, 'w') as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == 'classes.dex':
                b = bytearray(data)
                b[len(b) // 2] ^= 0xFF
                data = bytes(b)
            zout.writestr(item, data)


def main():
    ahl_bin_s = os.environ.get('AHL_BIN') or shutil.which('ahl')
    if not ahl_bin_s:
        sys.exit('AHL_BIN not set and `ahl` not on PATH')
    ahl_bin = Path(ahl_bin_s)
    if not ahl_bin.is_file():
        sys.exit(f'AHL_BIN not found: {ahl_bin}')
    for p in (V1, V2, V2_OTHER):
        if not p.is_file():
            sys.exit(f'missing {p}; run atl/durability/build.sh first')

    work_env = os.environ.get('AHL_WORK')
    cleanup_work = False
    if work_env:
        work = Path(work_env).resolve()
        work.mkdir(parents=True, exist_ok=True)
    else:
        base = Path(os.environ.get('REF_TMP') or (Path.home() / '.cache' / 'ahl-conf'))
        base.mkdir(parents=True, exist_ok=True)
        work = Path(tempfile.mkdtemp(prefix='ahldur-', dir=base))
        cleanup_work = True

    env = AhlEnv(ahl_bin, work)
    try:
        print(f'==> Starting AHL in {work}', flush=True)
        env.start()
        print(f'==> AHL version: {env.ahl("--version").stdout.strip()}', flush=True)

        # Install v1
        inst = env.ahl('install', str(V1), timeout=60)
        if inst.returncode != 0 or 'Success' not in inst.stdout:
            raise RuntimeError(f'install v1 failed: rc={inst.returncode} out={inst.stdout} err={inst.stderr}')

        # 1. Paths & cache separation on disk
        log, _, _ = env.run_app({'mode': 'paths', 'token': 'sep1'})
        paths = parse_kv(log, 'PATHS') or {}
        wrote = parse_kv(log, 'PATHS_WROTE') or {}
        pkg_dir = env.apps_dir / PKG
        f_host = list(pkg_dir.rglob('f_sentinel')) if pkg_dir.exists() else []
        c_host = list(pkg_dir.rglob('c_sentinel')) if pkg_dir.exists() else []
        cc_host = list(pkg_dir.rglob('cc_sentinel')) if pkg_dir.exists() else []
        nb_host = list(pkg_dir.rglob('nb_sentinel')) if pkg_dir.exists() else []
        ok_paths = bool(paths and wrote.get('f') == 'true' and f_host and c_host and cc_host and nb_host)
        record(
            'paths_and_cache_separation',
            ok_paths,
            f'filesDir={paths.get("filesDir")} cacheDir={paths.get("cacheDir")} '
            f'codeCacheDir={paths.get("codeCacheDir")} noBackupDir={paths.get("noBackupDir")} '
            f'dbPath={paths.get("dbPath")} on_host(f={len(f_host)},c={len(c_host)},cc={len(cc_host)},nb={len(nb_host)})',
        )

        # 2. Normal write -> clean finish -> restart read + cache persistence
        log1, _, _ = env.run_app({'mode': 'write_all', 'token': 'norm1', 'journal': 'delete'})
        w1 = parse_kv(log1, 'WROTE') or {}
        rf, rp, rd, _ = env.run_read_all()
        ok = (
            w1.get('db') == 'true' and w1.get('pref_commit') == 'true'
            and rf.get('plain') == 'norm1-plain-v1'
            and rf.get('synced') == 'norm1-synced-v1'
            and rf.get('atomic') == 'norm1-atomic-v1'
            and rp.get('commit_tok') == 'norm1' and rp.get('apply_tok') == 'norm1'
            and rd.get('integ') == 'ok' and rd.get('tok') == 'norm1' and rd.get('schema_ver') == '1'
        )
        record(
            'normal_write_restart_read',
            ok,
            f'journal={rd.get("journal")} db_state={rd.get("state")} cache={rf.get("cache")}'
            if ok else f'w={w1} rf={rf} rp={rp} rd={rd}',
        )
        record(
            'cache_persists_across_restart',
            rf.get('cache') == 'norm1-cache-v1',
            f'cache={rf.get("cache")}',
        )

        # 3. SharedPreferences apply() vs commit() with immediate finish()
        env.run_app({'mode': 'apply_test', 'token': 'af1'})
        _, rp, _, _ = env.run_read_all()
        record(
            'sharedprefs_apply_immediate_finish',
            rp.get('mixed_commit') == 'af1-c' and rp.get('mixed_apply') == 'af1-a',
            f'commit={rp.get("mixed_commit")} apply={rp.get("mixed_apply")}',
        )

        # 4. SharedPreferences apply() vs commit() with immediate SIGKILL
        _, killed, kd = env.run_app(
            {'mode': 'apply_test', 'token': 'ak0', 'stay': '60000'},
            kill_on='ATLDUR APPLY_CALLED', kill_delay=0.0,
        )
        _, rp, _, _ = env.run_read_all()
        record(
            'sharedprefs_apply_immediate_sigkill',
            killed and rp.get('mixed_commit') == 'ak0-c' and rp.get('mixed_apply') == 'ak0-a',
            f'killed={killed} {kd} commit={rp.get("mixed_commit")} apply={rp.get("mixed_apply")}',
        )

        # 5. SharedPreferences apply() vs commit() with SIGKILL after 3s
        _, killed, kd = env.run_app(
            {'mode': 'apply_test', 'token': 'ak3', 'stay': '60000'},
            kill_on='ATLDUR APPLY_CALLED', kill_delay=3.0,
        )
        _, rp, _, _ = env.run_read_all()
        record(
            'sharedprefs_apply_after_3s_sigkill',
            killed and rp.get('mixed_commit') == 'ak3-c' and rp.get('mixed_apply') == 'ak3-a',
            f'killed={killed} {kd} commit={rp.get("mixed_commit")} apply={rp.get("mixed_apply")}',
        )

        # 6 & 7. Full write_all followed by immediate SIGKILL (DELETE and WAL)
        for jmode in ('delete', 'wal'):
            tok = f'kd_{jmode}'
            env.ahl('clear', PKG, timeout=20)
            lk, killed, kd = env.run_app(
                {'mode': 'write_all', 'token': tok, 'journal': jmode, 'stay': '60000'},
                kill_on='ATLDUR READY_FOR_KILL', kill_delay=0.0,
            )
            w = parse_kv(lk, 'WROTE') or {}
            rf, rp, rd, _ = env.run_read_all()
            ok = (
                killed
                and rf.get('plain') == f'{tok}-plain-v1'
                and rf.get('synced') == f'{tok}-synced-v1'
                and rf.get('atomic') == f'{tok}-atomic-v1'
                and rp.get('commit_tok') == tok
                and rd.get('integ') == 'ok'
                and rd.get('tok') == tok
            )
            record(
                f'write_all_sigkill_{jmode}',
                ok,
                f'killed={killed} {kd} actual_jmode={w.get("journal_mode")} ro_err={rd.get("ro_err")} '
                f'integ={rd.get("integ")} tok={rd.get("tok")} apply_tok={rp.get("apply_tok")} plain={rf.get("plain")}',
            )

        # 8 & 9. SQLite uncommitted transaction + SIGKILL (DELETE and WAL)
        for jmode in ('delete', 'wal'):
            tok = f'uc_{jmode}'
            env.ahl('clear', PKG, timeout=20)
            _, killed, kd = env.run_app(
                {'mode': 'tx_uncommitted', 'token': tok, 'journal': jmode},
                kill_on='ATLDUR READY_FOR_KILL', kill_delay=0.0,
            )
            _, _, rd, _ = env.run_read_all()
            ok = (
                killed
                and rd.get('integ') == 'ok'
                and rd.get('base') == f'{tok}-base'
                and rd.get('uncomm') == 'MISSING'
            )
            record(
                f'sqlite_uncommitted_rollback_{jmode}',
                ok,
                f'killed={killed} {kd} integ={rd.get("integ")} base={rd.get("base")} '
                f'uncomm={rd.get("uncomm")} journal={rd.get("journal")}',
            )

        # 10 & 11. SQLite stress loop + mid-flight SIGKILL (DELETE and WAL)
        for jmode in ('delete', 'wal'):
            tok = f'st_{jmode}'
            env.ahl('clear', PKG, timeout=20)
            _, killed, kd = env.run_app(
                {'mode': 'tx_stress', 'token': tok, 'journal': jmode},
                kill_on='ATLDUR READY_FOR_KILL', kill_delay=0.15,
            )
            rf, _, rd, _ = env.run_read_all()
            cnt_s, ev_s = rd.get('counter', '-1'), rd.get('events', '-2')
            cnt_ok = cnt_s.isdigit() and int(cnt_s) >= 20 and cnt_s == ev_s
            atom_ok = (rf.get('atomic') or '').startswith('step=')
            ok = killed and rd.get('integ') == 'ok' and cnt_ok and atom_ok
            record(
                f'sqlite_stress_sigkill_{jmode}',
                ok,
                f'killed={killed} {kd} state={rd.get("state")} ro_err={rd.get("ro_err")} '
                f'integ={rd.get("integ")} counter={cnt_s} events={ev_s} atomic={rf.get("atomic")} journal={rd.get("journal")}',
            )

        # 12. Unclosed buffered file & naive truncating overwrite window under SIGKILL
        env.ahl('clear', PKG, timeout=20)
        _, k1, kd1 = env.run_app({'mode': 'file_unclosed', 'token': 'uf1'}, kill_on='ATLDUR READY_FOR_KILL')
        _, k2, kd2 = env.run_app({'mode': 'file_trunc_window', 'token': 'tf1'}, kill_on='ATLDUR READY_FOR_KILL')
        rf, _, _, _ = env.run_read_all()
        record(
            'file_synced_survives_unclosed_and_trunc_sigkill',
            k1 and k2 and rf.get('synced') == 'uf1-base-synced',
            f'k1={k1}({kd1}) k2={k2}({kd2}) synced={rf.get("synced")} unclosed={rf.get("unclosed")} trunc_window={rf.get("trunc")}',
        )

        # 13. v1 -> v2 upgrade (same key) preserves data and runs SQLite onUpgrade(1->2)
        env.ahl('clear', PKG, timeout=20)
        env.run_app({'mode': 'write_all', 'token': 'upd1', 'journal': 'delete'})
        upd = env.ahl('install', str(V2), timeout=60)
        upd_ok = upd.returncode == 0 and 'Success' in upd.stdout
        rf_pre, rp_pre, rd_pre, _ = env.run_read_all()
        log_upg, _, _ = env.run_app({'mode': 'upgrade_db', 'journal': 'delete'})
        upg = parse_kv(log_upg, 'UPGRADED') or {}
        env.run_app({'mode': 'write_all', 'token': 'upd2', 'journal': 'delete'})
        rf_post, rp_post, rd_post, _ = env.run_read_all()
        ok = (
            upd_ok
            and rf_pre.get('plain') == 'upd1-plain-v1'
            and rp_pre.get('commit_tok') == 'upd1'
            and rd_pre.get('tok') == 'upd1'
            and upg.get('db_ver') == '2'
            and upg.get('integ') == 'ok'
            and upg.get('token') == 'upd1'
            and upg.get('mig') == '1->2:2'
            and rf_post.get('plain') == 'upd2-plain-v2'
            and rp_post.get('commit_tok') == 'upd2'
            and rd_post.get('tok') == 'upd2'
            and rd_post.get('schema_ver') == '2'
        )
        record(
            'update_v1_to_v2_data_and_sqlite_upgrade',
            ok,
            f'upd_ok={upd_ok} pre_tok={rd_pre.get("tok")} upg={upg.get("mig")} '
            f'post_ver={rd_post.get("schema_ver")} post_tok={rd_post.get("tok")}',
        )

        # 14. Different-key APK refused without disturbing installed v2 or data
        bad_key = env.ahl('install', str(V2_OTHER), timeout=60)
        rf_bk, rp_bk, rd_bk, _ = env.run_read_all()
        bk_msg = (bad_key.stdout + ' ' + bad_key.stderr).strip().replace('\n', ' | ')
        ok_bk = (
            bad_key.returncode != 0
            and 'UPDATE_INCOMPATIBLE' in bk_msg
            and rf_bk.get('plain') == 'upd2-plain-v2'
            and rd_bk.get('tok') == 'upd2'
        )
        record('update_otherkey_refused_keeps_data', ok_bk, f'rc={bad_key.returncode} msg={bk_msg[:120]}')

        # 15. Downgrade v2 -> v1 refused without losing data
        down = env.ahl('install', str(V1), timeout=60)
        rf_dn, _, rd_dn, _ = env.run_read_all()
        dn_msg = (down.stdout + ' ' + down.stderr).strip().replace('\n', ' | ')
        ok_dn = (
            down.returncode != 0
            and 'VERSION_DOWNGRADE' in dn_msg
            and rf_dn.get('plain') == 'upd2-plain-v2'
            and rd_dn.get('tok') == 'upd2'
        )
        record('downgrade_v2_to_v1_refused_keeps_data', ok_dn, f'rc={down.returncode} msg={dn_msg[:120]}')

        # 16. Corrupt APK (flipped byte in classes.dex) refused cleanly, keeps v2 and data
        corrupt_apk = work / 'v2-corrupt.apk'
        make_corrupt_apk(V2, corrupt_apk)
        cor = env.ahl('install', str(corrupt_apk), timeout=60)
        rf_co, _, rd_co, _ = env.run_read_all()
        co_msg = (cor.stdout + ' ' + cor.stderr).strip().replace('\n', ' | ')
        ok_co = (
            cor.returncode != 0
            and rf_co.get('plain') == 'upd2-plain-v2'
            and rd_co.get('tok') == 'upd2'
        )
        record('corrupt_apk_refused_keeps_data', ok_co, f'rc={cor.returncode} msg={co_msg[:120]}')

        # 17. Broker stop/restart preserves all data
        env.ahl('stop', check=True, timeout=45)
        env.ahl('boot', check=True, timeout=180)
        env.ahl('config', 'logs', 'verbose', check=True, timeout=30)
        rf_br, rp_br, rd_br, _ = env.run_read_all()
        ok_br = (
            rf_br.get('plain') == 'upd2-plain-v2'
            and rp_br.get('commit_tok') == 'upd2'
            and rd_br.get('tok') == 'upd2'
            and rd_br.get('integ') == 'ok'
        )
        record('broker_restart_keeps_data', ok_br, f'plain={rf_br.get("plain")} tok={rd_br.get("tok")} integ={rd_br.get("integ")}')

        # 18. --remove (keep data by default) vs --remove --purge (full remove)
        rem_keep = env.ahl('--remove', PKG, timeout=60)
        inst2 = env.ahl('install', str(V2), timeout=60)
        rf_kd, _, rd_kd, _ = env.run_read_all()
        kept_ok = (
            rem_keep.returncode == 0
            and inst2.returncode == 0
            and rd_kd.get('tok') == 'upd2'
            and rf_kd.get('plain') == 'upd2-plain-v2'
        )
        rem_purge = env.ahl('--remove', PKG, '--purge', timeout=60)
        inst3 = env.ahl('install', str(V1), timeout=60)
        rf_fr, rp_fr, rd_fr, _ = env.run_read_all()
        clean_ok = (
            rem_purge.returncode == 0
            and inst3.returncode == 0
            and rd_fr.get('state') == 'MISSING'
            and rf_fr.get('plain') == 'MISSING'
            and rp_fr.get('commit_tok') == 'MISSING'
        )
        record(
            'remove_keep_data_vs_purge',
            kept_ok and clean_ok,
            f'kept_ok={kept_ok}(rc={rem_keep.returncode},tok={rd_kd.get("tok")}) '
            f'clean_ok={clean_ok}(rc={rem_purge.returncode},state={rd_fr.get("state")})',
        )

        # 19. clear command wipes app data
        env.run_app({'mode': 'write_all', 'token': 'clr1', 'journal': 'delete'})
        clr = env.ahl('clear', PKG, timeout=30)
        rf_cl, rp_cl, rd_cl, _ = env.run_read_all()
        ok_cl = (
            clr.returncode == 0
            and rf_cl.get('plain') == 'MISSING'
            and rp_cl.get('commit_tok') == 'MISSING'
            and rd_cl.get('state') == 'MISSING'
        )
        record('clear_wipes_data', ok_cl, f'rc={clr.returncode} plain={rf_cl.get("plain")} db={rd_cl.get("state")}')

    finally:
        env.stop()
        if cleanup_work and work.exists():
            shutil.rmtree(work, ignore_errors=True)

    passed = sum(1 for _, ok, _ in results if ok)
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f'\nSUMMARY ahl-durability: {passed} passed, {failed} failed ({len(results)} total)')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
