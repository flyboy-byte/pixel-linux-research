#!/usr/bin/env python3
"""On the phone, as root, unlocked with the screen on: switches between Android apps for a while and says what broke.

  soak.py [MINUTES=60] [SEED=1]     ONLY=clock,notes takes just those; memory is noted ten times or every 5 minutes

Each turn brings one app to the front, scrolls and taps in it. Taps are random but repeat with the same SEED.
An app that ends is started again and counted: "crash" when its log has a crash or it ended with an error, "closed" when
it left by itself (a tap can do that). The other apps and the desktop must keep running: "lost" counts those that did not.
No touch is sent unless that app has the focus and no phone call exists. Log: /tmp/atl-soak/soak.log, app logs beside it.
"""
import fcntl, json, os, pwd, random, re, struct, subprocess, sys, time
MIN, SEED = (int(a) for a in (sys.argv[1:] + ['60', '1'][len(sys.argv) - 1:])[:2])
APKS = os.environ.get('APKS', '/home/logan/atl-bench/panel'); USER = os.environ.get('U', 'logan')
APPS = dict(notes='org.fossify.notes', calendar='org.fossify.calendar', clock='org.fossify.clock', habits='org.isoron.uhabits',
            markor='net.gsantner.markor', anki='com.ichi2.anki')
if os.environ.get('ONLY'): APPS = {a: APPS[a] for a in os.environ['ONLY'].split(',')}
CRASH = rb'FATAL EXCEPTION|Fatal signal|Runtime aborting|JNI DETECTED ERROR'
OUT = '/tmp/atl-soak'; os.makedirs(OUT, exist_ok=True); pw = pwd.getpwnam(USER); os.chown(OUT, pw.pw_uid, pw.pw_gid)
R = f'/run/user/{pw.pw_uid}'; random.seed(SEED)
env = dict(HOME=pw.pw_dir, PATH='/usr/local/bin:/usr/bin', XDG_RUNTIME_DIR=R, DBUS_SESSION_BUS_ADDRESS=f'unix:path={R}/bus', LANG='C.UTF-8',
           WAYLAND_DISPLAY=next(n for n in sorted(os.listdir(R)) if re.fullmatch(r'wayland-\d', n)),
           HYPRLAND_INSTANCE_SIGNATURE=max(os.listdir(R + '/hypr'), key=lambda n: os.path.getmtime(f'{R}/hypr/{n}')))
as_user = dict(user=pw.pw_uid, group=pw.pw_gid, extra_groups=os.getgrouplist(USER, pw.pw_gid), env=env, cwd=pw.pw_dir)
def sh(*c, t=10):
    try: return subprocess.run(c, capture_output=True, text=True, timeout=t, **as_user).stdout
    except subprocess.TimeoutExpired: return ''
def js(*c):
    try: return json.loads(sh('hyprctl', '-j', *c))
    except ValueError: return []
def call():
    o = sh('busctl', '--user', '--timeout=2', 'call', 'org.omamobile.Phone1', '/org/omamobile/Phone1', 'org.omamobile.Phone1', 'ListCalls').strip()
    return not o.endswith(' 0')   # no answer counts as a call
log = open(OUT + '/soak.log', 'w', buffering=1); t0 = time.time()
def say(*a):
    s = f'{int(time.time() - t0):5d} ' + ' '.join(map(str, a)); print(s, flush=True); log.write(s + '\n')

f = os.open('/dev/uinput', os.O_WRONLY | os.O_NONBLOCK)   # a touchscreen, as in finger.py
io = lambda n, v: fcntl.ioctl(f, 0x40045500 | n, v)
for t in (0, 1, 3): io(100, t)
io(101, 0x14a)
for a in (0, 1, 0x2f, 0x35, 0x36, 0x39): io(103, a)
io(110, 1); mx = [0] * 64; mx[0] = mx[0x35] = 1079; mx[1] = mx[0x36] = 2399; mx[0x2f] = 9; mx[0x39] = 65535
os.write(f, struct.pack('80sHHHHi', b'atl-test-finger', 6, 1, 1, 1, 0) + struct.pack('64i', *mx) + bytes(768)); fcntl.ioctl(f, 0x5501); time.sleep(1.5)
def ev(*l):
    for t, c, v in l + ((0, 0, 0),): os.write(f, struct.pack('llHHi', 0, 0, t, c, v))
n = 0
def touch(pkg, x, y, x2=None, y2=None):
    global n
    if (js('activewindow') or {}).get('class') != pkg or call(): return False
    n += 1; ev((3, 0x2f, 0), (3, 0x39, n), (3, 0x35, x), (3, 0x36, y), (1, 0x14a, 1), (3, 0, x), (3, 1, y))
    for k in range(1, 16) if x2 is not None else ():
        a, b = x + (x2 - x) * k // 15, y + (y2 - y) * k // 15; ev((3, 0x35, a), (3, 0x36, b), (3, 0, a), (3, 1, b)); time.sleep(0.015)
    time.sleep(0.09); ev((3, 0x39, -1), (1, 0x14a, 0)); time.sleep(0.5); return True

run, count = {}, {a: dict(turns=0, crash=0, closed=0, lost=0, blocked=0) for a in APPS}
def window(pkg): return next((c for c in js('clients') if c.get('class') == pkg), None)
def start(a):
    k = sum(1 for x in os.listdir(OUT) if x.startswith(a + '-')); path = f'{OUT}/{a}-{k}.log'
    run[a] = subprocess.Popen(['atl-open', a, f'{APKS}/{APPS[a]}.apk'], stdin=subprocess.DEVNULL, stdout=open(path, 'wb'), stderr=subprocess.STDOUT, start_new_session=True, **as_user), path
    for i in range(80):
        if window(APPS[a]): time.sleep(2); return
        time.sleep(0.5)
    say('NO WINDOW', a)
def ended(front, before=None):
    """Apps that are gone. The one in front may have been closed by our tap; one behind it should never go.
    A turn ends with the Back gesture and an app needs a moment to close, so it may only be noticed in the next turn: that counts as
    closed when it was in front just before and its log ends with Back and an orderly end."""
    for a, (p, path) in list(run.items()):
        if p.poll() is None: continue
        text = open(path, 'rb').read().replace(b'\0', b''); why = re.search(CRASH, text)
        kind = 'crash' if why or p.returncode else 'closed'
        by_back = a == before and re.search(rb'onBackPressed\(\) called(?:(?!onResume).)*onDestroy(?:(?!onResume).)*System\.exit called, status: 0\s*$', text, re.S)
        if a != front and kind == 'closed' and not by_back: kind = 'lost'
        count[a][kind] += 1; say(kind.upper(), a, f'exit {p.returncode}', why.group().decode() if why else '', 'in front' if a == front else 'closed by Back' if kind == 'closed' else 'in the background', path); start(a)
def pid(name): return sh('pgrep', '-o', '-x', name).strip()
def rss(p):
    """memory of a process and all below it, shared pages split between their users (kB)"""
    below, total, todo = {}, 0, [str(p)]
    for q in filter(str.isdigit, os.listdir('/proc')):
        try: below.setdefault(open(f'/proc/{q}/stat').read().rsplit(')', 1)[1].split()[1], []).append(q)
        except OSError: pass
    while todo:
        q = todo.pop(); todo += below.get(q, [])
        try: total += int(re.search(r'^Pss:\s+(\d+)', open(f'/proc/{q}/smaps_rollup').read(), re.M).group(1))
        except (OSError, AttributeError): pass
    return total
def state():
    m = dict(re.findall(r'^(\w+):\s+(\d+)', open('/proc/meminfo').read(), re.M))
    return f"free {int(m['MemAvailable']) // 1024} MB, swap {(int(m['SwapTotal']) - int(m['SwapFree'])) // 1024} MB; " + ', '.join(f'{a} {rss(p.pid) // 1024}' for a, (p, _) in run.items())

if js('activewindow') is None: sys.exit('no desktop')
desk = {x: pid(x) for x in ('Hyprland', 'quickshell')}; say('desktop', desk)
for a in APPS: start(a); say('open', a)
say(state()); shown = time.time(); turn = 0
while time.time() - t0 < MIN * 60:
    before = a if turn else None
    a = random.choice([x for x in APPS if x != (a if turn else None)] or list(APPS)); pkg = APPS[a]; turn += 1; count[a]['turns'] += 1
    sh('hyprctl', 'dispatch', f'hl.dsp.focus({{ window = "class:{pkg}" }})'); time.sleep(0.8)
    ok = touch(pkg, 540, 1500, 540, 700); ok = touch(pkg, 540, 700, 540, 1500) and ok
    for _ in range(random.randint(0, 2)): ok = touch(pkg, random.randint(120, 960), random.randint(350, 1400)) and ok
    if random.random() < 0.5: touch(pkg, 5, 1100, 500, 1100)   # back, so it doesn't stay in one dialog
    if not ok: count[a]['blocked'] += 1
    ended(a, before)
    now = {x: pid(x) for x in desk}
    if now != desk: say('DESKTOP RESTARTED', desk, '->', now); desk = now; count.setdefault('desktop', dict(lost=0))['lost'] += 1
    if time.time() - shown > min(300, MIN * 6): say(state()); shown = time.time()
say(state())
for a, (p, _) in run.items(): sh('hyprctl', 'dispatch', f'hl.dsp.window.close({{ window = "class:{APPS[a]}" }})')
time.sleep(6)
for a, (p, _) in run.items():
    if p.poll() is None: say('STILL RUNNING after closing', a); p.terminate()
for a, c in count.items(): say(a, c)
bad = sum(c.get('crash', 0) + c.get('lost', 0) for c in count.values()); say(f'{turn} turns in {MIN} min:', 'PASS' if not bad else f'{bad} crashed or lost'); fcntl.ioctl(f, 0x5502)
sys.exit(bool(bad))
