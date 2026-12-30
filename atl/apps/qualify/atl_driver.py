#!/usr/bin/env python3
"""Interactive ATL container backend for atl/apps/qualify/qualify.py.

Starts one docker container (IMAGE=atl-test-phone) running headless sway +
android-translation-layer + a tiny command agent on stdin/stdout so qualify.py
can run the exact same host-side step loop (including OCR clicking, normalized
coords, time-to-first-screen polling, and PSS measurement) on both ATL and AHL.
"""
import json, os, re, shlex, shutil, subprocess, time
from pathlib import Path

AGENT_SH = r'''#!/bin/bash
set -u
mkdir -p -m 700 "$XDG_RUNTIME_DIR"
[ -f /opt/user-dirs.dirs ] && mkdir -p ~/.config && cp /opt/user-dirs.dirs ~/.config/
echo "output HEADLESS-1 resolution ${SCREEN:-540x1100}
default_border none" > /tmp/c
sway -c /tmp/c >/out/sway.log 2>&1 &
SWAY_PID=$!
sleep 2
export WAYLAND_DISPLAY=$(ls "$XDG_RUNTIME_DIR" | grep -m1 "^wayland-[0-9]*$")
export GDK_BACKEND=wayland
export SWAYSOCK=$(ls "$XDG_RUNTIME_DIR"/sway-ipc* | head -1)
mkfifo /tmp/m
S=${SCREEN:-540x1100}
SW=${S%x*}; SH=${S#*x}; SH=${SH%% *}
vmouse "$SW" "$SH" </tmp/m 2>/dev/null &
exec 3>/tmp/m
sleep 0.4
if [ "${SOUND:-no}" != no ]; then
  pulseaudio -n -D --exit-idle-time=-1 -L module-native-protocol-unix -L "module-null-sink sink_name=out" 2>/dev/null || true
  printf "pcm.!default { type pulse }\nctl.!default { type pulse }\n" > ~/.asoundrc
  sleep 0.4
  parecord -d out.monitor --file-format=wav /out/sound.wav 2>/dev/null &
fi
R="dbus-run-session --"
[ -n "${ONEBUS:-}" ] && { R=; export DBUS_SESSION_BUS_ADDRESS=$DBUS_SYSTEM_BUS_ADDRESS; }
$R android-translation-layer ${ATL_ARGS:-} "/opt/atl/apks/$N.apk" >/out/log 2>&1 &
APP_PID=$!
echo "STARTED $APP_PID $SW $SH"
while IFS= read -r line; do
  set -- $line
  cmd=${1:-}
  shift || true
  case "$cmd" in
    alive)
      if kill -0 "$APP_PID" 2>/dev/null; then
        if grep -qaE "JNI DETECTED ERROR|Runtime aborting|Fatal signal|ABORTING" /out/log 2>/dev/null; then
          echo "DEAD"
        else
          echo "ALIVE"
        fi
      else
        echo "EXITED"
      fi
      ;;
    shot)
      dst=${1:-shot.png}
      grim "/out/$dst" >/dev/null 2>&1 && cp /out/labels "/out/${dst%.png}.labels" 2>/dev/null || true
      echo "OK"
      ;;
    labels)
      if [ -f /out/labels ]; then
        cat /out/labels
      fi
      echo "__END__"
      ;;
    tap)
      printf "%s %s\n" "$1" "$2" >&3
      echo "OK"
      ;;
    dtap)
      printf "%s %s\n%s %s\n" "$1" "$2" "$1" "$2" >&3
      echo "OK"
      ;;
    swipe)
      printf "%s %s %s %s\n" "$1" "$2" "$3" "$4" >&3
      echo "OK"
      ;;
    hold)
      printf "%s %s %s\n" "$1" "$2" "$3" >&3
      echo "OK"
      ;;
    type)
      txt="$*"
      wtype -s 200 -d 50 -- "$txt" 2>/dev/null || true
      echo "OK"
      ;;
    key)
      wtype -s 200 -k "$1" 2>/dev/null || true
      echo "OK"
      ;;
    narrow)
      px=$1
      swaymsg gaps right all set "$px" >>/out/width.log 2>&1 || true
      sleep 1
      swaymsg -t get_tree -r > "/out/tree-$px.json" 2>/dev/null || true
      echo "OK"
      ;;
    pss)
      # Sum PSS across app/ATL processes (excluding sway/shell)
      tot=0; n=0; all=0
      for d in /proc/[0-9]*; do
        p=${d#/proc/}
        [ -r "$d/smaps_rollup" ] || continue
        v=$(awk '/^Pss:/{print $2}' "$d/smaps_rollup" 2>/dev/null || true)
        [ -n "$v" ] || continue
        all=$((all + v))
        c=$(tr '\0' ' ' < "$d/cmdline" 2>/dev/null || true)
        case "$c" in
          *android-translation-layer*|*WebKit*|*webkit*|*java*|*dalvik*)
            tot=$((tot + v)); n=$((n + 1));;
        esac
      done
      echo "PSS $tot $all $n"
      ;;
    close)
      swaymsg kill >/dev/null 2>&1 || true
      st=up
      for j in $(seq 20); do
        if ! kill -0 "$APP_PID" 2>/dev/null; then
          st=closed
          break
        fi
        sleep 0.5
      done
      echo "CLOSED $st"
      ;;
    quit)
      kill "$APP_PID" 2>/dev/null || true
      kill "$SWAY_PID" 2>/dev/null || true
      echo "BYE"
      exit 0
      ;;
    *)
      echo "ERR unknown $cmd"
      ;;
  esac
done
'''


def ensure_vmouse(atl_dir, out_dir, image):
    vm = out_dir / 'vmouse'
    if vm.exists():
        return vm
    out_dir.mkdir(parents=True, exist_ok=True)
    src = (Path(atl_dir) / 'vmouse/vmouse.c').read_text()
    old = 'zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(80000);\n\t\t\tfor (int i = 1;'
    if old not in src:
        raise RuntimeError('atl/vmouse/vmouse.c changed; ensure_vmouse needs updating')
    (out_dir / 'vmouse-hold.c').write_text(
        src.replace(old, old.replace('usleep(80000);', 'usleep(down && n == 3 ? x2 * 1000 : 80000);'))
    )
    xml = '/usr/share/wlr-protocols/unstable/wlr-virtual-pointer-unstable-v1.xml'
    built = subprocess.run(
        [
            'docker', 'run', '--rm', '-i', '--network', 'none', image, 'bash', '-ec',
            f'cd "$(mktemp -d)"; cat >m.c; wayland-scanner client-header {xml} vp.h; '
            f'wayland-scanner private-code {xml} vp.c; cc -o m m.c vp.c -lwayland-client; cat m',
        ],
        input=(out_dir / 'vmouse-hold.c').read_bytes(),
        capture_output=True,
        check=True,
    ).stdout
    vm.write_bytes(built)
    vm.chmod(0o755)
    return vm


class AtlAppDriver:
    """Drives one app run inside an interactive ATL container."""

    name = 'atl'

    def __init__(self, image, atl_dir, out_dir, spec, apk, run_dir, data_dir, keep_data=True, container_name=None):
        self.image = image
        self.atl_dir = Path(atl_dir)
        self.out_dir = Path(out_dir)
        self.spec = spec
        self.apk = Path(apk)
        self.pkg = spec['package']
        self.run_dir = Path(run_dir)
        self.data_dir = Path(data_dir)
        self.keep_data = keep_data
        self.container_name = container_name
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / 'documents').mkdir(parents=True, exist_ok=True)
        self.agent_path = self.out_dir / 'atl-agent.sh'
        self.agent_path.write_text(AGENT_SH)
        self.agent_path.chmod(0o755)
        self._proc = None
        self._screen_size = tuple(map(int, spec.get('screen', '540x1100').split()[0].split('x')))
        self._launch_t0 = None
        self.first_screen_s = None
        self.total_time_ms = None
        self.launch_wall_s = None
        self._last_state = 'up'
        self._shot_counter = 0

    def start(self):
        vm = ensure_vmouse(self.atl_dir, self.out_dir, self.image)
        media = self.out_dir / 'media'
        cache = self.atl_dir / f'results/cache{self.image.removeprefix("atl-test")}'
        cache.mkdir(parents=True, exist_ok=True)
        rgid = str(os.stat('/dev/dri/renderD128').st_gid)
        # Keep container's data dir mounted at /out/data, while run outputs go into run_dir mounted at /out.
        # Note: if data_dir is not run_dir/data, mount it directly at /out/data!
        cmd = [
            'docker', 'run', '--rm', '-i', '--init',
            '--network', self.spec.get('net', 'none'),
            '--memory', '2g',
            '--device', '/dev/dri',
            '--group-add', rgid,
        ]
        if self.container_name:
            cmd += ['--name', self.container_name]
        envs = {
            'XDG_RUNTIME_DIR': '/home/b/run',
            'PULSE_LATENCY_MSEC': '60',
            'SECRET_BACKEND': 'file',
            'SECRET_FILE_TEST_PATH': '/out/data/test.keyring',
            'SECRET_FILE_TEST_PASSWORD': 'test',
            'WLR_BACKENDS': 'headless',
            'GIO_USE_NETWORK_MONITOR': 'netlink',
            'WLR_LIBINPUT_NO_DEVICES': '1',
            'ATL_DEBUG_WEBVIEW': '1',
            'WEBKIT_DISABLE_SANDBOX_THIS_IS_DANGEROUS': '1',
            'ATL_DEBUG_LABELS': '/out/labels',
            'SOUND': '' if self.spec.get('sound') else 'no',
            'LINKER_DIE_AT_RUNTIME': '1',
            'SCREEN': self.spec.get('screen', '540x1100'),
            'ATL_ARGS': os.environ.get('ATL_ARGS', '--sdk-int=29'),
            'N': self.apk.stem,
            'ANDROID_APP_DATA_DIR': '/out/data',
        }
        for k, v in envs.items():
            cmd += ['-e', f'{k}={v}']
        cmd += [
            '-v', f'{self.run_dir}:/out',
            '-v', f'{self.data_dir}:/out/data',
            '-v', f'{self.data_dir / "documents"}:/home/b/Documents',
            '-v', f'{cache}:/home/b/.cache',
            '-v', f'{vm}:/usr/bin/vmouse:ro',
            '-v', f'{self.agent_path}:/opt/atl-agent.sh:ro',
            '-v', f'{self.apk}:/opt/atl/apks/{self.apk.stem}.apk:ro',
        ]
        if (media / 'Music').is_dir():
            cmd += [
                '-v', f'{media / "Music"}:/home/b/Music:ro',
                '-v', f'{media / "Pictures"}:/home/b/Pictures:ro',
                '-v', f'{media / "Videos"}:/home/b/Videos:ro',
                '-v', f'{media / "user-dirs.dirs"}:/opt/user-dirs.dirs:ro',
            ]
        cmd += [self.image, 'bash', '/opt/atl-agent.sh']
        self._launch_t0 = time.monotonic()
        self._proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            line = self._proc.stdout.readline()
            if not line:
                break
            if line.startswith('STARTED '):
                parts = line.strip().split()
                if len(parts) >= 4:
                    self._screen_size = (int(parts[2]), int(parts[3]))
                self._launch_t0 = time.monotonic()  # measure from actual ATL launch
                self.launch_wall_s = 0.0
                return
        raise RuntimeError(f'ATL container failed to start for {self.pkg}')

    def _cmd(self, text, timeout=30):
        if not self._proc or self._proc.poll() is not None:
            return ''
        self._proc.stdin.write(text + '\n')
        self._proc.stdin.flush()
        return self._proc.stdout.readline().strip()

    def wait_first_screen(self, timeout=25, color_threshold=3):
        shot = self.run_dir / 'shot.png'
        deadline = self._launch_t0 + timeout
        while time.monotonic() < deadline:
            if not self.alive():
                break
            self._cmd('shot shot.png')
            if shot.exists():
                r = subprocess.run(['magick', 'identify', '-format', '%k', str(shot)], capture_output=True, text=True, timeout=10)
                if r.returncode == 0 and int(r.stdout.strip() or '0') >= color_threshold:
                    self.first_screen_s = round(time.monotonic() - self._launch_t0, 2)
                    return self.first_screen_s
            time.sleep(0.35)
        self._cmd('shot shot.png')
        return self.first_screen_s

    def alive(self):
        return self._cmd('alive') == 'ALIVE'

    def crashed(self):
        log = self.read_log()
        return bool(re.search(r'JNI DETECTED ERROR|Runtime aborting|Fatal signal|ABORTING', log))

    def read_log(self):
        lf = self.run_dir / 'log'
        return lf.read_text(errors='replace') if lf.exists() else ''

    def screenshot(self, path):
        path = Path(path)
        if path.parent == self.run_dir:
            rel = path.name
            self._cmd(f'shot {rel}')
        else:
            self._shot_counter += 1
            tmp = f'_tmp_{self._shot_counter}.png'
            self._cmd(f'shot {tmp}')
            src = self.run_dir / tmp
            if src.exists():
                shutil.move(src, path)
                lbl = self.run_dir / f'_tmp_{self._shot_counter}.labels'
                if lbl.exists():
                    lbl.unlink()

    def labels(self):
        if not self._proc or self._proc.poll() is not None:
            return []
        self._proc.stdin.write('labels\n')
        self._proc.stdin.flush()
        out = []
        while True:
            line = self._proc.stdout.readline()
            if not line or line.strip() == '__END__':
                break
            parts = line.rstrip('\n').split(' ', 2)
            if len(parts) == 3 and parts[0].lstrip('-').isdigit() and parts[1].lstrip('-').isdigit():
                out.append((int(parts[0]) - 20, int(parts[1]) - 20, parts[2]))
        return out

    def size(self):
        return self._screen_size

    def content_box(self):
        w, h = self._screen_size
        return (0, 0, w, h)

    def tap(self, x, y):
        self._cmd(f'tap {int(round(x))} {int(round(y))}')

    def double_tap(self, x, y):
        self._cmd(f'dtap {int(round(x))} {int(round(y))}')

    def swipe(self, x1, y1, x2, y2, ms=300):
        self._cmd(f'swipe {int(round(x1))} {int(round(y1))} {int(round(x2))} {int(round(y2))}')

    def hold(self, x, y, ms=800):
        self._cmd(f'hold {int(round(x))} {int(round(y))} {int(ms)}')

    def type_text(self, text):
        self._cmd(f'type {text}')

    def key(self, name):
        self._cmd(f'key {name}')

    def narrow(self, px):
        self._cmd(f'narrow {int(px)}')

    def pss(self):
        line = self._cmd('pss')
        parts = line.split()
        if len(parts) == 4 and parts[0] == 'PSS':
            app_kb, tot_kb, nprocs = int(parts[1]), int(parts[2]), int(parts[3])
            return {
                'app_pss_mb': round(app_kb / 1024, 1),
                'runtime_total_pss_mb': round(tot_kb / 1024, 1),
                'runtime_procs': nprocs,
            }
        return {'app_pss_mb': None, 'runtime_total_pss_mb': None, 'runtime_procs': 0}

    def close(self):
        res = self._cmd('close', timeout=25)
        self._last_state = res.split()[1] if res.startswith('CLOSED ') else ('closed' if not self.alive() else 'up')
        return self._last_state

    def finalize(self, state=None):
        st = state or self._last_state
        if self.crashed():
            st = f'crashed ({st})'
        (self.run_dir / 'state').write_text(st + '\n')
        try:
            self._cmd('quit', timeout=10)
        except Exception:
            pass
        if self._proc:
            try:
                self._proc.wait(timeout=15)
            except Exception:
                self._proc.kill()
            self._proc = None
