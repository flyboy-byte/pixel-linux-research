#!/usr/bin/env python3
"""In-container durability tests for ATL (default image: atl-test-lc).

Runs one container at a time (--memory 2g, --network none) with disposable data/cache dirs
mounted to /mnt and /home/b/.cache, matching atl/phone/atl-open.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
ATL_APP = REPO / 'atl/phone/atl-app'
OUT = HERE / 'out'
V1 = OUT / 'v1.apk'
V2 = OUT / 'v2.apk'
PKG = 'durability.atl'
IMAGE = os.environ.get('IMAGE', 'atl-test-lc')

results = []


def record(name, ok, detail=''):
    results.append((name, ok, detail))
    status = 'PASS' if ok else 'FAIL'
    suffix = f'  ({detail})' if detail else ''
    print(f'{status:4s}  atl:{name}{suffix}', flush=True)


def parse_kv(log_text, prefix):
    """Return dict of key=val from the last line containing 'ATLDUR <prefix> '."""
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


def has_cpu_quota():
    try:
        for p in Path('/sys/fs/cgroup').glob('*.slice/cpu.max'):
            return True
    except OSError:
        pass
    return False


def render_gid():
    return str(os.stat('/dev/dri/renderD128').st_gid)


def run_atl(apk, data_dir, cache_dir, extras, apk_mount_name=None,
            kill_on=None, kill_delay=0.0, timeout_s=60):
    """Launch apk inside IMAGE with disposable data & cache dirs.

    If kill_on is given, polls the log for that substring inside the container,
    waits kill_delay seconds, then sends SIGKILL directly to android-translation-layer.
    Returns (rc, log_text, killed_bool).
    """
    data_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    mount_name = apk_mount_name or f'{PKG}.apk'
    tmp_base = Path(os.environ.get('TMPDIR') or (Path.home() / '.cache/atl-gem-durability'))
    tmp_base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atl-dur-run-', dir=tmp_base) as rtmp:
        log_path = Path(rtmp) / 'log'
        kill_path = Path(rtmp) / 'kill'
        log_path.touch()
        kill_path.touch()
        cmd = [
            'docker', 'run', '--rm', '--init', '--network', 'none',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
            '--pids-limit', '512', '--memory', '2g',
        ]
        if has_cpu_quota():
            cmd += ['--cpus', '2']
        cmd += [
            '--device', '/dev/dri/renderD128',
            '--group-add', render_gid(),
            '-v', f'{data_dir}:/mnt',
            '-v', f'{cache_dir}:/home/b/.cache',
            '-v', f'{apk}:/opt/atl/apks/{mount_name}:ro',
            '-v', f'{log_path}:/tmp/atl.log',
            '-v', f'{kill_path}:/tmp/atl.kill',
            '-e', 'ANDROID_APP_DATA_DIR=/mnt',
            '-e', 'XDG_RUNTIME_DIR=/home/b/run',
            '-e', 'WLR_BACKENDS=headless',
            '-e', 'WLR_LIBINPUT_NO_DEVICES=1',
            '-e', 'GDK_BACKEND=wayland',
            '-e', 'SECRET_BACKEND=file',
            '-e', 'SECRET_FILE_TEST_PATH=/mnt/app.keyring',
            '-e', 'SECRET_FILE_TEST_PASSWORD=test',
            '-e', 'LINKER_DIE_AT_RUNTIME=1',
            '-e', f'ATL_KILL_ON={kill_on or ""}',
            '-e', f'ATL_KILL_DELAY={kill_delay}',
            '-e', f'ATL_APK_PATH=/opt/atl/apks/{mount_name}',
            IMAGE,
            'bash', '-c', r'''
mkdir -p -m 700 "$XDG_RUNTIME_DIR"
sway -c /dev/null >/tmp/sway.log 2>&1 &
way=
for i in $(seq 1 100); do
  for s in "$XDG_RUNTIME_DIR"/wayland-*; do
    if [ -S "$s" ]; then way=${s##*/}; break 2; fi
  done
  sleep 0.1
done
[ -n "$way" ] || { cat /tmp/sway.log >/tmp/atl.log; exit 1; }
export WAYLAND_DISPLAY="$way"
dbus-run-session -- android-translation-layer --sdk-int=29 "$@" "$ATL_APK_PATH" >/tmp/atl.log 2>&1 &
wrap=$!
if [ -n "$ATL_KILL_ON" ]; then
  hit=0
  for i in $(seq 1 4500); do
    if grep -aqF "$ATL_KILL_ON" /tmp/atl.log 2>/dev/null; then
      hit=1
      break
    fi
    if ! kill -0 "$wrap" 2>/dev/null; then
      break
    fi
    sleep 0.01
  done
  if [ "$hit" = 1 ]; then
    if [ "$ATL_KILL_DELAY" != "0" ] && [ "$ATL_KILL_DELAY" != "0.0" ]; then
      sleep "$ATL_KILL_DELAY"
    fi
    pids=$(python3 -c '
import glob, os
me = os.getpid()
out = []
for p in glob.glob("/proc/[0-9]*/cmdline"):
    try:
        pid = int(p.split("/")[2])
        if pid == me: continue
        raw = open(p, "rb").read()
        parts = raw.split(b"\x00")
        if parts and parts[0].endswith(b"android-translation-layer"):
            out.append(str(pid))
    except Exception:
        pass
print(" ".join(out))
' 2>/dev/null || true)
    if [ -n "$pids" ]; then
      kill -9 $pids 2>/dev/null || true
      echo "KILLED=$pids" > /tmp/atl.kill
    else
      kill -9 "$wrap" 2>/dev/null || true
      echo "KILLED_WRAP=$wrap" > /tmp/atl.kill
    fi
    wait "$wrap" 2>/dev/null || true
    exit 137
  fi
  echo "NOT_HIT" > /tmp/atl.kill
fi
wait "$wrap"
rc_w=$?
[ -s /tmp/atl.kill ] || echo "EXITED=$rc_w" > /tmp/atl.kill
exit $rc_w
''',
            '_',
            *extras,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            rc = 124
        log_text = log_path.read_text(errors='replace') if log_path.exists() else ''
        kill_text = kill_path.read_text(errors='replace') if kill_path.exists() else ''
        killed = 'KILLED' in kill_text
        return rc, log_text, killed


def extras_for(**kv):
    out = []
    for k, v in kv.items():
        out += ['-e', f'{k}={v}']
    return out


def main():
    for p in (V1, V2):
        if not p.is_file():
            sys.exit(f'missing {p}; run atl/durability/build.sh first')

    # Verify image exists without pulling
    chk = subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Id}}', IMAGE], capture_output=True, text=True)
    if chk.returncode != 0:
        sys.exit(f'docker image {IMAGE} not found')

    tmp_base = Path(os.environ.get('TMPDIR') or (Path.home() / '.cache/atl-gem-durability'))
    tmp_base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atl-dur-ct-', dir=tmp_base) as root_str:
        root = Path(root_str)

        # 1. Paths & cache separation
        cdir = root / 'cache_sep'
        d, c = cdir / 'data', cdir / 'cache'
        rc, log, _ = run_atl(V1, d, c, extras_for(mode='paths', token='sep1'))
        paths = parse_kv(log, 'PATHS')
        wrote = parse_kv(log, 'PATHS_WROTE')
        cache_in_host_cache = (c / 'c_sentinel').exists() or any(c.rglob('c_sentinel'))
        cache_in_host_data = any(d.rglob('c_sentinel'))
        cc_in_host_cache = any(c.rglob('cc_sentinel'))
        cc_in_host_data = any(d.rglob('cc_sentinel'))
        files_in_data = any(d.rglob('f_sentinel'))
        # Also test write_all then wipe host $cache/ to see whether app cache is actually separated
        run_atl(V1, d, c, extras_for(mode='write_all', token='sep2'))
        shutil.rmtree(c)
        c.mkdir()
        rc2, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
        rf = parse_kv(log2, 'READ_FILES')
        rp = parse_kv(log2, 'READ_PREFS')
        rd = parse_kv(log2, 'READ_DB')
        data_survived_cache_wipe = (
            rf is not None and rf.get('plain') == 'sep2-plain-v1'
            and rp is not None and rp.get('commit_tok') == 'sep2'
            and rd is not None and rd.get('tok') == 'sep2'
        )
        cache_cleared_by_host_cache_wipe = rf is not None and rf.get('cache') == 'MISSING'
        record(
            'paths_and_cache_separation',
            bool(paths and wrote and files_in_data and data_survived_cache_wipe and cache_in_host_data),
            (
                f'filesDir={paths.get("filesDir") if paths else "?"} '
                f'cacheDir={paths.get("cacheDir") if paths else "?"} '
                f'codeCacheDir={paths.get("codeCacheDir") if paths else "?"} '
                f'noBackupDir={paths.get("noBackupDir") if paths else "?"} '
                f'dbPath={paths.get("dbPath") if paths else "?"} '
                f'cache_in_host_cache={cache_in_host_cache} cache_in_host_data={cache_in_host_data} '
                f'codecache_in_host_cache={cc_in_host_cache} codecache_in_host_data={cc_in_host_data} '
                f'data_survived_cache_wipe={data_survived_cache_wipe} '
                f'cache_cleared_by_wipe={cache_cleared_by_host_cache_wipe}'
            ),
        )

        # 2. Normal write -> clean exit -> restart read
        cdir = root / 'normal'
        d, c = cdir / 'data', cdir / 'cache'
        rc1, log1, _ = run_atl(V1, d, c, extras_for(mode='write_all', token='norm1', journal='delete'))
        w1 = parse_kv(log1, 'WROTE')
        rc2, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
        rf, rp, rd = parse_kv(log2, 'READ_FILES'), parse_kv(log2, 'READ_PREFS'), parse_kv(log2, 'READ_DB')
        ok = (
            w1 is not None and w1.get('db') == 'true' and w1.get('pref_commit') == 'true'
            and rf is not None and rf.get('plain') == 'norm1-plain-v1'
            and rf.get('synced') == 'norm1-synced-v1'
            and rf.get('atomic') == 'norm1-atomic-v1'
            and rp is not None and rp.get('commit_tok') == 'norm1' and rp.get('apply_tok') == 'norm1'
            and rd is not None and rd.get('integ') == 'ok' and rd.get('tok') == 'norm1' and rd.get('schema_ver') == '1'
        )
        record(
            'normal_write_restart_read',
            ok,
            f'files={rf} prefs={rp} db={rd}' if not ok else f'journal={rd.get("journal")} db_state={rd.get("state")} cache={rf.get("cache")}',
        )
        record(
            'cache_persists_across_restart',
            rf is not None and rf.get('cache') == 'norm1-cache-v1',
            f'cache={rf.get("cache") if rf else "NONE"}',
        )

        # 3. SharedPreferences apply() vs commit() with immediate finish() (normal close)
        cdir = root / 'apply_finish'
        d, c = cdir / 'data', cdir / 'cache'
        run_atl(V1, d, c, extras_for(mode='apply_test', token='af1'))
        _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
        rp = parse_kv(log2, 'READ_PREFS') or {}
        ok = rp.get('mixed_commit') == 'af1-c' and rp.get('mixed_apply') == 'af1-a'
        record(
            'sharedprefs_apply_immediate_finish',
            ok,
            f'commit={rp.get("mixed_commit")} apply={rp.get("mixed_apply")}',
        )

        # 4. SharedPreferences apply() vs commit() with immediate SIGKILL
        cdir = root / 'apply_kill0'
        d, c = cdir / 'data', cdir / 'cache'
        _, lk, killed = run_atl(
            V1, d, c, extras_for(mode='apply_test', token='ak0', stay='60000'),
            kill_on='ATLDUR APPLY_CALLED', kill_delay=0.0,
        )
        _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
        rp = parse_kv(log2, 'READ_PREFS') or {}
        ok = killed and rp.get('mixed_commit') == 'ak0-c' and rp.get('mixed_apply') == 'ak0-a'
        record(
            'sharedprefs_apply_immediate_sigkill',
            ok,
            f'killed={killed} commit={rp.get("mixed_commit")} apply={rp.get("mixed_apply")}',
        )

        # 5. SharedPreferences apply() vs commit() with SIGKILL after 3s
        cdir = root / 'apply_kill3s'
        d, c = cdir / 'data', cdir / 'cache'
        _, lk, killed = run_atl(
            V1, d, c, extras_for(mode='apply_test', token='ak3', stay='60000'),
            kill_on='ATLDUR APPLY_CALLED', kill_delay=3.0,
        )
        _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
        rp = parse_kv(log2, 'READ_PREFS') or {}
        ok = killed and rp.get('mixed_commit') == 'ak3-c' and rp.get('mixed_apply') == 'ak3-a'
        # If container killed unexpectedly or log empty, surface tail
        if not killed:
            tail = ' | '.join(l.strip() for l in lk.splitlines()[-4:])
        else:
            tail = ''
        record(
            'sharedprefs_apply_after_3s_sigkill',
            ok,
            f'killed={killed} commit={rp.get("mixed_commit")} apply={rp.get("mixed_apply")}' + (f' tail={tail}' if tail else ''),
        )

        # 6 & 7. Full write_all followed by immediate SIGKILL (DELETE and WAL journal modes)
        for jmode in ('delete', 'wal'):
            cdir = root / f'kill_{jmode}'
            d, c = cdir / 'data', cdir / 'cache'
            tok = f'kd_{jmode}'
            rc_k, lk, killed = run_atl(
                V1, d, c, extras_for(mode='write_all', token=tok, journal=jmode, stay='60000'),
                kill_on='ATLDUR READY_FOR_KILL', kill_delay=0.0,
            )
            w = parse_kv(lk, 'WROTE') or {}
            _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
            rf = parse_kv(log2, 'READ_FILES') or {}
            rp = parse_kv(log2, 'READ_PREFS') or {}
            rd = parse_kv(log2, 'READ_DB') or {}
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
                f'killed={killed} rc={rc_k} actual_jmode={w.get("journal_mode")} db_state={rd.get("state")} ro_err={rd.get("ro_err")} db_integ={rd.get("integ")} db_tok={rd.get("tok")} apply_tok={rp.get("apply_tok")} plain={rf.get("plain")}',
            )

        # 8 & 9. SQLite uncommitted transaction + SIGKILL (DELETE and WAL)
        for jmode in ('delete', 'wal'):
            cdir = root / f'uncomm_{jmode}'
            d, c = cdir / 'data', cdir / 'cache'
            tok = f'uc_{jmode}'
            _, lk, killed = run_atl(
                V1, d, c, extras_for(mode='tx_uncommitted', token=tok, journal=jmode),
                kill_on='ATLDUR READY_FOR_KILL', kill_delay=0.0,
            )
            _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
            rd = parse_kv(log2, 'READ_DB') or {}
            ok = (
                killed
                and rd.get('integ') == 'ok'
                and rd.get('base') == f'{tok}-base'
                and rd.get('uncomm') == 'MISSING'
            )
            record(
                f'sqlite_uncommitted_rollback_{jmode}',
                ok,
                f'killed={killed} integ={rd.get("integ")} base={rd.get("base")} uncomm={rd.get("uncomm")} journal={rd.get("journal")}',
            )

        # 10 & 11. SQLite stress loop + mid-flight SIGKILL (DELETE and WAL)
        for jmode in ('delete', 'wal'):
            cdir = root / f'stress_{jmode}'
            d, c = cdir / 'data', cdir / 'cache'
            tok = f'st_{jmode}'
            _, lk, killed = run_atl(
                V1, d, c, extras_for(mode='tx_stress', token=tok, journal=jmode),
                kill_on='ATLDUR READY_FOR_KILL', kill_delay=0.15,
            )
            _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
            rf = parse_kv(log2, 'READ_FILES') or {}
            rd = parse_kv(log2, 'READ_DB') or {}
            cnt_s, ev_s = rd.get('counter', '-1'), rd.get('events', '-2')
            cnt_ok = cnt_s.isdigit() and int(cnt_s) >= 20 and cnt_s == ev_s
            atom_ok = (rf.get('atomic') or '').startswith('step=')
            ok = killed and rd.get('integ') == 'ok' and cnt_ok and atom_ok
            record(
                f'sqlite_stress_sigkill_{jmode}',
                ok,
                f'killed={killed} state={rd.get("state")} ro_err={rd.get("ro_err")} integ={rd.get("integ")} counter={cnt_s} events={ev_s} atomic={rf.get("atomic")} journal={rd.get("journal")}',
            )

        # 12. Unclosed buffered file & naive truncating overwrite window under SIGKILL (informational)
        cdir = root / 'file_unclosed'
        d, c = cdir / 'data', cdir / 'cache'
        _, _, k1 = run_atl(V1, d, c, extras_for(mode='file_unclosed', token='uf1'), kill_on='ATLDUR READY_FOR_KILL')
        _, _, k2 = run_atl(V1, d, c, extras_for(mode='file_trunc_window', token='tf1'), kill_on='ATLDUR READY_FOR_KILL')
        _, log2, _ = run_atl(V1, d, c, extras_for(mode='read_all'))
        rf = parse_kv(log2, 'READ_FILES') or {}
        record(
            'file_synced_survives_unclosed_and_trunc_sigkill',
            k1 and k2 and rf.get('synced') == 'uf1-base-synced',
            f'k1={k1} k2={k2} synced={rf.get("synced")} unclosed={rf.get("unclosed")} trunc_window={rf.get("trunc")}',
        )

        # 13. Real atl-app v1 -> v2 update with data preservation and SQLite schema upgrade
        cdir = root / 'update_v1_v2'
        xdg = cdir / 'xdg'
        xdg.mkdir(parents=True)
        aenv = os.environ.copy()
        aenv['XDG_DATA_HOME'] = str(xdg)
        aenv['PATH'] = f'/nonexistent:{aenv.get("PATH", "")}'
        home = xdg / 'atl-apps' / PKG
        d, c = home / 'data', home / 'cache'
        subprocess.run([str(ATL_APP), 'install', str(V1)], env=aenv, check=True, capture_output=True)
        apk_inst = home / f'{PKG}.apk'
        run_atl(apk_inst, d, c, extras_for(mode='write_all', token='upd1', journal='delete'))
        # Update APK to v2 via atl-app
        subprocess.run([str(ATL_APP), 'install', str(V2)], env=aenv, check=True, capture_output=True)
        # First read v1 data with v2 binary (before upgrade_db)
        _, log_pre, _ = run_atl(apk_inst, d, c, extras_for(mode='read_all'))
        rf_pre = parse_kv(log_pre, 'READ_FILES') or {}
        rp_pre = parse_kv(log_pre, 'READ_PREFS') or {}
        rd_pre = parse_kv(log_pre, 'READ_DB') or {}
        # Trigger SQLite onUpgrade(1 -> 2)
        _, log_upg, _ = run_atl(apk_inst, d, c, extras_for(mode='upgrade_db', journal='delete'))
        upg = parse_kv(log_upg, 'UPGRADED') or {}
        # Write new v2 data and read back in fresh process
        run_atl(apk_inst, d, c, extras_for(mode='write_all', token='upd2', journal='delete'))
        _, log_post, _ = run_atl(apk_inst, d, c, extras_for(mode='read_all'))
        rf_post = parse_kv(log_post, 'READ_FILES') or {}
        rp_post = parse_kv(log_post, 'READ_PREFS') or {}
        rd_post = parse_kv(log_post, 'READ_DB') or {}
        ok = (
            rf_pre.get('plain') == 'upd1-plain-v1'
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
            f'pre_tok={rd_pre.get("tok")} upg={upg.get("mig")} post_ver={rd_post.get("schema_ver")} post_tok={rd_post.get("tok")}',
        )

        # 14. Remove --keep-data preserves runtime data in container; full remove clears it
        subprocess.run([str(ATL_APP), 'remove', PKG, '--keep-data'], env=aenv, check=True, capture_output=True)
        subprocess.run([str(ATL_APP), 'install', str(V2)], env=aenv, check=True, capture_output=True)
        _, log_kd, _ = run_atl(apk_inst, d, c, extras_for(mode='read_all'))
        rd_kd = parse_kv(log_kd, 'READ_DB') or {}
        rf_kd = parse_kv(log_kd, 'READ_FILES') or {}
        kept_ok = rd_kd.get('tok') == 'upd2' and rf_kd.get('plain') == 'upd2-plain-v2'
        subprocess.run([str(ATL_APP), 'remove', PKG], env=aenv, check=True, capture_output=True)
        subprocess.run([str(ATL_APP), 'install', str(V1)], env=aenv, check=True, capture_output=True)
        _, log_fr, _ = run_atl(apk_inst, d, c, extras_for(mode='read_all'))
        rd_fr = parse_kv(log_fr, 'READ_DB') or {}
        rf_fr = parse_kv(log_fr, 'READ_FILES') or {}
        rp_fr = parse_kv(log_fr, 'READ_PREFS') or {}
        clean_ok = (
            rd_fr.get('state') == 'MISSING'
            and rf_fr.get('plain') == 'MISSING'
            and rp_fr.get('commit_tok') == 'MISSING'
        )
        record(
            'remove_keep_data_vs_full_remove_in_container',
            kept_ok and clean_ok,
            f'kept_ok={kept_ok} clean_ok={clean_ok}',
        )

    if not results:
        print('\nSUMMARY container: 0 passed, 0 failed (0 total)')
        return 1
    passed = sum(1 for _, ok, _ in results if ok)
    failed = sum(1 for _, ok, _ in results if not ok)
    print(f'\nSUMMARY container: {passed} passed, {failed} failed ({len(results)} total)')
    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
