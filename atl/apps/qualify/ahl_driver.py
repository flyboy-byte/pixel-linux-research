#!/usr/bin/env python3
"""AHL backend for atl/apps/qualify/qualify.py.

Runs AHL inside an isolated dbus-run-session and headless sway desktop
(1080x2400 scale 2.5, tabbed layout, no borders), matching the contract in
BRIEF.md. Keeps all state under AHL_SANDBOX (default:
/home/logan/projects/phone/private/tmp/gem-flows).
"""
import json, os, re, shlex, shutil, signal, subprocess, time, zipfile
from pathlib import Path

KEY_MAP = {
    'return': 'KEYCODE_ENTER',
    'enter': 'KEYCODE_ENTER',
    'escape': 'KEYCODE_BACK',
    'back': 'KEYCODE_BACK',
    'tab': 'KEYCODE_TAB',
    'backspace': 'KEYCODE_DEL',
    'delete': 'KEYCODE_FORWARD_DEL',
    'home': 'KEYCODE_HOME',
    'up': 'KEYCODE_DPAD_UP',
    'down': 'KEYCODE_DPAD_DOWN',
    'left': 'KEYCODE_DPAD_LEFT',
    'right': 'KEYCODE_DPAD_RIGHT',
    'space': 'KEYCODE_SPACE',
}

DEFAULT_SANDBOX = Path('/home/logan/projects/phone/private/tmp/gem-flows')


class AhlSession:
    """One isolated headless sway + dbus-run-session + AHL broker lifetime."""

    def __init__(self, sandbox=None, apprun=None, grim=None, resolution='1080x2400 scale 2.5'):
        self.sandbox = Path(sandbox or os.environ.get('AHL_SANDBOX', str(DEFAULT_SANDBOX)))
        self.apprun = Path(apprun or os.environ.get('AHL_APPRUN', str(self.sandbox / 'ahl/squashfs-root/AppRun')))
        self.grim = Path(grim or os.environ.get('AHL_GRIM', str(self.sandbox / 'tools/grim')))
        self.home = self.sandbox / 'home'
        self.xdg = self.sandbox / 'xdg'
        self.ahl_home = Path(os.environ.get('AHL_HOME', str(self.sandbox / 'ahl-home')))
        self.resolution = resolution
        self.sway_conf = self.sandbox / 'qualify-sway.conf'
        self.sway_log = self.sandbox / 'qualify-sway.log'
        self._dbus = None
        self._sway_pid = None
        self._env = None
        self._started = False

    def _base_env(self):
        return {
            'PATH': '/usr/bin',
            'HOME': str(self.home),
            'XDG_RUNTIME_DIR': str(self.xdg),
            'AHL_HOME': str(self.ahl_home),
            'XDG_CURRENT_DESKTOP': 'sway',
        }

    def start(self):
        if self._started:
            return
        for d in (self.sandbox, self.home, self.xdg, self.ahl_home):
            d.mkdir(parents=True, exist_ok=True)
        os.chmod(self.xdg, 0o700)
        for stale in list(self.xdg.glob('sway-ipc*')) + list(self.xdg.glob('wayland-*')):
            with __import__('contextlib').suppress(OSError):
                stale.unlink()
        self.sway_conf.write_text(
            f'output HEADLESS-1 resolution {self.resolution}\n'
            'default_border none\n'
            'xwayland disable\n'
            'workspace_layout tabbed\n'
        )
        # Start a persistent dbus-run-session hosting sway; capture DBUS addr, WAYLAND_DISPLAY, SWAYSOCK.
        boot = (
            f'set -e\n'
            f'WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 sway -c {shlex.quote(str(self.sway_conf))} '
            f'>{shlex.quote(str(self.sway_log))} 2>&1 &\n'
            f'SP=$!\n'
            f'trap "kill $SP 2>/dev/null || true" EXIT\n'
            f'for i in $(seq 60); do [ -S "$XDG_RUNTIME_DIR/sway-ipc.$(id -u).$SP.sock" ] && break; sleep 0.1; done\n'
            f'WAY=$(ls "$XDG_RUNTIME_DIR" | grep -m1 "^wayland-[0-9]*$" || true)\n'
            f'SOCK="$XDG_RUNTIME_DIR/sway-ipc.$(id -u).$SP.sock"\n'
            f'echo "READY|$SP|$WAY|$SOCK|$DBUS_SESSION_BUS_ADDRESS"\n'
            f'read _ || true\n'
            f'{shlex.quote(str(self.apprun))} stop >/dev/null 2>&1 || true\n'
            f'kill $SP 2>/dev/null || true\n'
            f'wait $SP 2>/dev/null || true\n'
        )
        self._dbus = subprocess.Popen(
            ['dbus-run-session', '--', 'bash', '-c', boot],
            env=self._base_env(),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        deadline = time.monotonic() + 20
        ready = None
        while time.monotonic() < deadline:
            line = self._dbus.stdout.readline()
            if not line:
                break
            if line.startswith('READY|'):
                ready = line.strip().split('|', 4)
                break
        if not ready or len(ready) != 5 or not ready[2]:
            err = self._dbus.stderr.read() if self._dbus.poll() is not None else ''
            self.stop()
            raise RuntimeError(f'failed to start headless sway/dbus: {ready!r} {err[-400:]}')
        _, sp, way, sock, dbus_addr = ready
        self._sway_pid = int(sp)
        self._env = dict(
            self._base_env(),
            WAYLAND_DISPLAY=way,
            SWAYSOCK=sock,
            DBUS_SESSION_BUS_ADDRESS=dbus_addr,
        )
        # Boot AHL broker once.
        self.ahl('boot', timeout=180, check=True)
        self._started = True

    def stop(self):
        if self._env:
            subprocess.run([str(self.apprun), 'stop'], env=self._env, capture_output=True, timeout=45)
        if self._dbus:
            try:
                if self._dbus.stdin:
                    self._dbus.stdin.write('quit\n')
                    self._dbus.stdin.flush()
                    self._dbus.stdin.close()
                self._dbus.wait(timeout=30)
            except Exception:
                self._dbus.kill()
            self._dbus = None
        self._env = None
        self._started = False

    def ahl(self, *args, timeout=60, check=False):
        return subprocess.run(
            [str(self.apprun), *args],
            env=self._env or self._base_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
            check=check,
        )

    def shell(self, *args, timeout=30, check=False):
        return self.ahl('shell', *args, timeout=timeout, check=check)

    def swaymsg(self, *args, timeout=10):
        return subprocess.run(['swaymsg', *args], env=self._env, capture_output=True, text=True, timeout=timeout)

    def grim_shot(self, out_path):
        subprocess.run([str(self.grim), str(out_path)], env=self._env, check=True, timeout=15)

    def version(self):
        r = subprocess.run([str(self.apprun), '--version'], env=self._base_env(), capture_output=True, text=True, timeout=15)
        return (r.stdout or r.stderr).strip() or 'ahl-unknown'

    def total_pss_kb(self):
        """Sum Pss (KB) across all host processes belonging to this AHL_HOME session."""
        needle = str(self.ahl_home).encode()
        root_str = str(self.apprun.parent).encode()
        my_pid = os.getpid()
        total = 0
        count = 0
        for ent in os.listdir('/proc'):
            if not ent.isdigit():
                continue
            pid = int(ent)
            if pid == my_pid:
                continue
            try:
                cmd = Path(f'/proc/{pid}/cmdline').read_bytes()
                env = Path(f'/proc/{pid}/environ').read_bytes()
            except OSError:
                continue
            if needle in cmd or needle in env or root_str in cmd:
                try:
                    for line in Path(f'/proc/{pid}/smaps_rollup').read_text().splitlines():
                        if line.startswith('Pss:'):
                            total += int(line.split()[1])
                            count += 1
                            break
                except OSError:
                    pass
        return total, count

    def app_pss_kb(self, pkg):
        """Android dumpsys meminfo TOTAL PSS (KB) for pkg (returns None if not running)."""
        r = self.shell('dumpsys', 'meminfo', pkg, timeout=20)
        m = re.search(r'TOTAL PSS:\s+(\d+)', r.stdout)
        return int(m.group(1)) if m else None


class AhlAppDriver:
    """Drives one app lifecycle (run1 or run2) inside a shared AhlSession."""

    name = 'ahl'

    def __init__(self, session, spec, apk, run_dir, data_dir, keep_data=True):
        self.session = session
        self.spec = spec
        self.apk = Path(apk)
        self.pkg = spec['package']
        self.run_dir = Path(run_dir)
        self.data_dir = Path(data_dir)
        self.keep_data = keep_data
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_path = self.run_dir / 'log'
        self._log_offset = 0
        self.total_time_ms = None
        self.first_screen_s = None
        self.launch_wall_s = None
        self._screen_size = (1080, 2400)
        self._titlebar_h = 67
        self._last_state = 'up'
        self._launch_t0 = None

    def _pkg_log_file(self):
        return self.session.ahl_home / 'log' / f'{self.pkg}.log'

    def ensure_installed_and_clean(self):
        listed = {ln.split()[0] for ln in self.session.ahl('list', timeout=30).stdout.splitlines() if ln.strip()}
        if self.pkg not in listed:
            r = self.session.ahl('install', '--allow-old-target', str(self.apk), timeout=240)
            if r.returncode != 0:
                raise RuntimeError(f'ahl install failed ({r.returncode}): {(r.stdout + r.stderr).strip()}')
        if not self.keep_data:
            self.session.ahl('clear', self.pkg, timeout=30)
            # Also clean any synthetic leftover docs matching qualify* if desired
            for sub in ('storage/0/Documents', 'storage/0/Download'):
                docs = self.session.ahl_home / sub
                if docs.is_dir():
                    for f in list(docs.glob('*')):
                        if 'qualify' in f.name.lower() or '.kdbx' in f.name.lower():
                            if f.is_file():
                                f.unlink()
                            elif f.is_dir():
                                shutil.rmtree(f, ignore_errors=True)
        # Ensure app is stopped before cold launch
        self.session.shell('cmd', 'activity', 'force-stop', self.pkg, timeout=20)
        time.sleep(0.5)
        # Reset any sway gaps from previous run
        self.session.swaymsg('gaps', 'right', 'all', 'set', '0')

    def start(self):
        self.ensure_installed_and_clean()
        lf = self._pkg_log_file()
        self._log_offset = lf.stat().st_size if lf.exists() else 0
        self._launch_t0 = time.monotonic()
        r = self.session.ahl('start', self.pkg, timeout=90)
        self.launch_wall_s = round(time.monotonic() - self._launch_t0, 2)
        out = r.stdout + '\n' + r.stderr
        (self.run_dir / 'start.log').write_text(out)
        m = re.search(r'TotalTime:\s*(\d+)', out)
        if m:
            self.total_time_ms = int(m.group(1))
        if r.returncode != 0:
            self._last_state = f'exit {r.returncode}'
        self._focus_app_window()

    def _focus_app_window(self):
        r = self.session.swaymsg('-t', 'get_tree', '-r')
        if r.returncode != 0 or not r.stdout:
            return
        try:
            tree = json.loads(r.stdout)
        except json.JSONDecodeError:
            return
        stack = [tree]
        while stack:
            n = stack.pop()
            app_id = str(n.get('app_id') or '')
            if n.get('pid') and self.pkg in app_id:
                self.session.swaymsg(f'[con_id={n["id"]}]', 'focus')
                rect = n.get('rect') or {}
                wrect = n.get('window_rect') or {}
                if rect.get('width') and rect.get('height'):
                    # Physical screenshot matches output scale (2.5)
                    pass
                if wrect.get('y'):
                    # sway titlebar is in logical px; multiply by scale 2.5 if needed
                    pass
                return
            stack.extend(n.get('nodes', []) + n.get('floating_nodes', []))

    def _detect_titlebar(self):
        """Measure actual Android DecorView height via dump-visible-window-views."""
        try:
            r = subprocess.run(
                [str(self.session.apprun), 'shell', 'cmd', 'window', 'dump-visible-window-views'],
                env=self.session._env,
                capture_output=True,
                timeout=15,
            )
            if r.returncode != 0 or not r.stdout:
                return
            tmp = self.run_dir / '_views.zip'
            tmp.write_bytes(r.stdout)
            vpy = self.session.apprun.parent / 'ahl/broker/viewdump.py'
            vr = subprocess.run(
                ['python3', '-I', str(vpy), str(tmp), re.escape(self.pkg)],
                capture_output=True,
                text=True,
                timeout=10,
            )
            for line in vr.stdout.splitlines():
                parts = line.split()
                if len(parts) == 7 and 'DecorView' in parts[1]:
                    w, h = int(parts[5]), int(parts[6])
                    if w > 0 and h > 0 and h <= self._screen_size[1]:
                        self._titlebar_h = self._screen_size[1] - h
                        return
        except Exception:
            pass

    def wait_first_screen(self, timeout=20, color_threshold=3):
        """Poll grim until the screen shows >2 distinct colors (first drawn frame)."""
        shot = self.run_dir / 'shot.png'
        deadline = self._launch_t0 + timeout
        while time.monotonic() < deadline:
            if not self.alive():
                break
            try:
                self.session.grim_shot(shot)
                r = subprocess.run(['magick', 'identify', '-format', '%k', str(shot)], capture_output=True, text=True, timeout=10)
                if r.returncode == 0 and int(r.stdout.strip() or '0') >= color_threshold:
                    self.first_screen_s = round(time.monotonic() - self._launch_t0, 2)
                    self._detect_screen_size(shot)
                    self._detect_titlebar()
                    return self.first_screen_s
            except Exception:
                pass
            time.sleep(0.3)
        if not shot.exists():
            try:
                self.session.grim_shot(shot)
                self._detect_screen_size(shot)
            except Exception:
                pass
        return self.first_screen_s

    def _detect_screen_size(self, shot):
        r = subprocess.run(['magick', 'identify', '-format', '%w %h', str(shot)], capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            parts = r.stdout.strip().split()
            if len(parts) == 2:
                self._screen_size = (int(parts[0]), int(parts[1]))

    def alive(self):
        r = self.session.shell('dumpsys', 'activity', 'processes', timeout=15)
        if r.returncode != 0:
            return False
        # Look for active ProcessRecord line for this package
        for line in r.stdout.splitlines():
            if f':{self.pkg}/' in line or f' {self.pkg}/' in line:
                return True
        return False

    def crashed(self):
        log = self.read_log()
        return bool(re.search(r'FATAL EXCEPTION|Fatal signal|JNI DETECTED|Runtime aborting|HandleFatalSignal', log))

    def read_log(self):
        lf = self._pkg_log_file()
        if not lf.exists():
            return ''
        data = lf.read_bytes()
        chunk = data[self._log_offset:] if len(data) >= self._log_offset else data
        return chunk.decode('utf-8', errors='replace')

    def save_log(self):
        self.log_path.write_text(self.read_log())

    def screenshot(self, path):
        self._focus_app_window()
        self.session.grim_shot(path)
        self._detect_screen_size(path)

    def labels(self):
        return []

    def size(self):
        return self._screen_size

    def content_box(self):
        w, h = self._screen_size
        return (0, self._titlebar_h, w, max(1, h - self._titlebar_h))

    def _to_android(self, x, y):
        # Convert screenshot pixels to Android display coordinates (subtract sway titlebar)
        ax = max(0, min(self._screen_size[0] - 1, int(round(x))))
        ay = max(0, min(self._screen_size[1] - 1, int(round(y - self._titlebar_h))))
        return ax, ay

    def tap(self, x, y):
        ax, ay = self._to_android(x, y)
        self.session.shell('input', 'tap', str(ax), str(ay), timeout=15)

    def double_tap(self, x, y):
        ax, ay = self._to_android(x, y)
        self.session.shell('input', 'tap', str(ax), str(ay), timeout=15)
        time.sleep(0.1)
        self.session.shell('input', 'tap', str(ax), str(ay), timeout=15)

    def swipe(self, x1, y1, x2, y2, ms=300):
        ax1, ay1 = self._to_android(x1, y1)
        ax2, ay2 = self._to_android(x2, y2)
        self.session.shell('input', 'swipe', str(ax1), str(ay1), str(ax2), str(ay2), str(int(ms)), timeout=20)

    def hold(self, x, y, ms=800):
        ax, ay = self._to_android(x, y)
        self.session.shell('input', 'swipe', str(ax), str(ay), str(ax), str(ay), str(int(ms)), timeout=20)

    def type_text(self, text):
        # AHL's `input` supports tap/swipe/keyevent only; type via Wayland wtype.
        wtype = self.session.sandbox / 'tools/wtype'
        self._focus_app_window()
        subprocess.run([str(wtype), '-s', '150', '-d', '40', '--', text], env=self.session._env, timeout=20, check=False)

    def key(self, name):
        kc = KEY_MAP.get(name.lower(), name)
        self.session.shell('input', 'keyevent', kc, timeout=15)

    def narrow(self, px):
        # Keep tree snapshot and apply sway gap (logical px)
        self.session.swaymsg('gaps', 'right', 'all', 'set', str(int(px)))
        time.sleep(1.0)
        r = self.session.swaymsg('-t', 'get_tree', '-r')
        if r.returncode == 0:
            (self.run_dir / f'tree-{px}.json').write_text(r.stdout)

    def pss(self):
        app_kb = self.session.app_pss_kb(self.pkg)
        tot_kb, nprocs = self.session.total_pss_kb()
        return {
            'app_pss_mb': round(app_kb / 1024, 1) if app_kb is not None else None,
            'runtime_total_pss_mb': round(tot_kb / 1024, 1),
            'runtime_procs': nprocs,
        }

    def close(self):
        """Close the window like a user; then force-stop so run2 truly tests cold reopen."""
        self.save_log()
        self.session.swaymsg('kill')
        closed_by_kill = False
        for _ in range(10):
            time.sleep(0.5)
            if not self.alive():
                closed_by_kill = True
                break
        if not closed_by_kill:
            # Record Android's background caching behavior, then force-stop for true cold reopen
            self.session.shell('cmd', 'activity', 'force-stop', self.pkg, timeout=20)
            time.sleep(1.0)
        self._last_state = 'closed' if (closed_by_kill or not self.alive()) else 'up'
        (self.run_dir / 'close.note').write_text(
            'window kill ended process' if closed_by_kill else 'window kill cached process; force-stopped for cold reopen'
        )
        return self._last_state

    def finalize(self, state=None):
        self.save_log()
        st = state or self._last_state
        if self.crashed():
            st = f'crashed ({st})'
        (self.run_dir / 'state').write_text(st + '\n')
        # Ensure the app window and process never linger into the next app's sway workspace.
        try:
            self._focus_app_window()
            self.session.swaymsg(f'[app_id="{self.pkg}"]', 'kill')
            self.session.shell('cmd', 'activity', 'force-stop', self.pkg, timeout=15)
        except Exception:
            pass
        # Snapshot readable regular files into data_dir (skipping FIFOs/sockets such as Realm *.note).
        import stat as _stat
        def _skip_special(dirpath, names):
            skip = []
            for n in names:
                p = Path(dirpath) / n
                try:
                    m = p.lstat().st_mode
                    if not (_stat.S_ISREG(m) or _stat.S_ISDIR(m)):
                        skip.append(n)
                except OSError:
                    skip.append(n)
            return skip
        shutil.rmtree(self.data_dir, ignore_errors=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        ce = self.session.ahl_home / 'apps' / self.pkg / 'ce'
        if ce.is_dir():
            shutil.copytree(ce, self.data_dir / 'app', symlinks=False, ignore=_skip_special, dirs_exist_ok=True)
        docs = self.session.ahl_home / 'storage/0/Documents'
        if docs.is_dir():
            shutil.copytree(docs, self.data_dir / 'documents', symlinks=False, ignore=_skip_special, dirs_exist_ok=True)
        dl = self.session.ahl_home / 'storage/0/Download'
        if dl.is_dir():
            shutil.copytree(dl, self.data_dir / 'download', symlinks=False, ignore=_skip_special, dirs_exist_ok=True)
