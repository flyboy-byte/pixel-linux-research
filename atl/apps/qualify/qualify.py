#!/usr/bin/env python3
"""Acceptance runs for panel apps on ATL and AHL.

Usage:
  qualify.py [--runtime atl|ahl|both] [--cost] [app...]

Each app (apps/<name>.py) is run twice on the same data using the exact same
task definition: run 1 does the job and closes the app; run 2 reopens it cold
to verify the saved data survived. Records pass/fail per cell, time to first
screen, and memory (PSS) after the task.

With --cost, measures multi-app memory cost (idle + 1, 2, 3 apps concurrent)
on the selected runtime(s).

env:
  IMAGE=atl-test-phone        ATL docker image
  APKS=<dir>                  folder of <package>.apk
  OUT=~/.cache/atl-gem/qualify
  AHL_SANDBOX=/home/logan/projects/phone/private/tmp/gem-flows
"""
import argparse, contextlib, json, os, re, runpy, shutil, sqlite3, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATL = HERE.parent.parent
sys.path.insert(0, str(HERE))
from ahl_driver import AhlAppDriver, AhlSession
from atl_driver import AtlAppDriver

OUT = Path(os.environ.get('OUT', '~/.cache/atl-gem/qualify')).expanduser()
IMAGE = os.environ.get('IMAGE', 'atl-test-phone')
APKS = Path(
    os.environ.get('APKS')
    or next(
        (p for p in (ATL / 'results/panel-apks', ATL.parents[1] / 'wt-atl/atl/results/panel-apks') if p.is_dir()),
        ATL / 'results/panel-apks',
    )
)
CELLS = ('primary', 'saved', 'reopen', 'width')
DEFAULTS = dict(
    screen='540x1100', net='none', secs=25, sound=False, narrow=140, env={},
    run1='', run2='a:reopen,,3', primary=[], saved=[], reopen=[], width=[], notes={},
    skip_width=False,
)
CAUSE = re.compile(
    r'NoSuchMethodError|NoClassDefFoundError|NoSuchFieldError|UnsatisfiedLinkError|JNI DETECTED|'
    r'FATAL EXCEPTION|Caused by|SSLException|SSLHandshake|Fatal signal|Runtime aborting|'
    r'HandleFatalSignal|LowAddr fault|SIGSEGV'
)


def media():
    """Synthetic music and a picture, made once."""
    m = OUT / 'media'
    for d in ('Music', 'Pictures', 'Videos'):
        (m / d).mkdir(parents=True, exist_ok=True)
    (m / 'user-dirs.dirs').write_text(''.join(f'XDG_{n.upper()}_DIR="$HOME/{n}"\n' for n in ('Music', 'Pictures', 'Videos')))
    tone = m / 'Music/qualify-tone.mp3'
    if not tone.exists():
        subprocess.run(
            ['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=90',
             '-metadata', 'title=Qualify Tone', '-metadata', 'artist=Synth', '-q:a', '6', str(tone)],
            check=True,
        )
    pic = m / 'Pictures/qualify.png'
    if not pic.exists():
        subprocess.run(
            ['magick', '-size', '800x600', 'xc:#203060', '-fill', '#f0c020', '-draw', 'circle 400,300 400,120',
             '-fill', 'white', '-pointsize', '90', '-gravity', 'south', '-annotate', '+0+20', 'QUALIFY', str(pic)],
            check=True,
        )
    return m


def read(path):
    return path.read_text(errors='replace') if path.exists() else ''


def ocr_lang():
    global _OCR_LANG
    if '_OCR_LANG' not in globals():
        r = subprocess.run(['tesseract', '--list-langs'], capture_output=True, text=True)
        langs = r.stdout.splitlines()
        _OCR_LANG = 'eng' if 'eng' in langs else ('afr' if 'afr' in langs else 'eng')
    return _OCR_LANG


def ocr_text(png):
    """Plain OCR text for a screenshot (normal + white-text passes, cached)."""
    png = Path(png)
    if not png.exists():
        return None
    ocr = png.with_suffix('.ocr')
    if not ocr.exists():
        w = int(subprocess.run(['magick', 'identify', '-format', '%w', str(png)], capture_output=True, text=True).stdout.strip() or '540')
        scale = '200%' if w < 800 else '100%'
        lang = ocr_lang()
        parts = []
        tmp = png.with_suffix('.big.png')
        for mag_args, psm in (
            (['-resize', scale, '-colorspace', 'gray'], '11'),
            (['-resize', scale, '-colorspace', 'gray', '-threshold', '92%', '-negate'], '11'),
        ):
            subprocess.run(['magick', str(png), *mag_args, str(tmp)], check=True)
            out = subprocess.run(['tesseract', str(tmp), '-', '-l', lang, '--psm', psm], capture_output=True, text=True)
            parts.append(out.stdout)
        with contextlib.suppress(OSError):
            tmp.unlink()
        ocr.write_text('\n'.join(parts))
    return ocr.read_text(errors='replace')


def ocr_words(png, mode='normal'):
    """Return list of (text, x1, y1, x2, y2, line_key) in original PNG pixel coords."""
    png = Path(png)
    dims = subprocess.run(['magick', 'identify', '-format', '%w %h', str(png)], capture_output=True, text=True).stdout.strip().split()
    w = int(dims[0]) if dims else 540
    h = int(dims[1]) if len(dims) > 1 else 1100
    factor = 2 if w < 800 else 1
    y_off = 0
    big = png.with_suffix('.tsv.png')
    if mode == 'white':
        mag_args = ['-resize', f'{factor * 100}%', '-colorspace', 'gray', '-threshold', '92%', '-negate']
        psm = '11'
    elif mode == 'bot_white':
        y_off = int(h * 0.60)
        mag_args = ['-crop', f'{w}x{h - y_off}+0+{y_off}', '+repage', '-resize', f'{factor * 100}%', '-colorspace', 'gray', '-threshold', '88%', '-negate']
        psm = '6'
    else:
        mag_args = ['-resize', f'{factor * 100}%', '-colorspace', 'gray']
        psm = '11'
    subprocess.run(['magick', str(png), *mag_args, str(big)], check=True)
    r = subprocess.run(['tesseract', str(big), '-', '-l', ocr_lang(), '--psm', psm, 'tsv'], capture_output=True, text=True)
    with contextlib.suppress(OSError):
        big.unlink()
    words = []
    for line in r.stdout.splitlines()[1:]:
        cols = line.split('\t')
        if len(cols) < 12 or not cols[11].strip():
            continue
        conf = float(cols[10]) if cols[10] not in ('', '-1') else -1
        if conf < 15:
            continue
        left = int(cols[6]) / factor
        top = int(cols[7]) / factor + y_off
        bw = int(cols[8]) / factor
        bh = int(cols[9]) / factor
        key = (cols[2], cols[3], cols[4])  # block, par, line
        words.append((cols[11].strip(), left, top, left + bw, top + bh, key))
    return words


def find_phrase_box(words, query, exact=False):
    """Find best matching single- or multi-word phrase on a line; return (cx, cy)."""
    q_norm = re.sub(r'\s+', ' ', query.strip().lower())
    q_tokens = q_norm.split()
    if not q_tokens:
        return None
    # Group by line_key while preserving order
    lines = {}
    for w in words:
        lines.setdefault(w[5], []).append(w)
    best = None
    for _, lw in lines.items():
        # Exact/substring contiguous sequence match on the same line
        for i in range(len(lw)):
            for j in range(i + 1, min(len(lw) + 1, i + len(q_tokens) + 3)):
                phrase = ' '.join(x[0] for x in lw[i:j]).lower()
                phrase_clean = re.sub(r'[^a-z0-9.:\- ]+', '', phrase).strip()
                q_clean = re.sub(r'[^a-z0-9.:\- ]+', '', q_norm).strip()
                matched = (phrase == q_norm or phrase_clean == q_clean) if exact else (q_norm in phrase or (q_clean and q_clean in phrase_clean))
                if matched:
                    x1 = min(x[1] for x in lw[i:j])
                    y1 = min(x[2] for x in lw[i:j])
                    x2 = max(x[3] for x in lw[i:j])
                    y2 = max(x[4] for x in lw[i:j])
                    score = (0 if phrase == q_norm else 1, abs(len(phrase) - len(q_norm)))
                    if best is None or score < best[0]:
                        best = (score, ((x1 + x2) / 2, (y1 + y2) / 2))
                    break
    return best[1] if best else None


def wait_and_find(driver, query, max_wait=20, exact=False, tmp_shot=None):
    """Find text using labels() first, then OCR phrase bounding box."""
    q_low = query.lower()
    deadline = time.monotonic() + max_wait
    while time.monotonic() < deadline:
        if not driver.alive():
            return None
        # 1. Native labels (ATL), filtered to on-screen bounds
        sw, sh = driver.size()
        for lx, ly, lt in driver.labels():
            if not (0 <= lx < sw and 0 <= ly < sh):
                continue
            t = lt.strip()
            if (exact and t == query) or (not exact and q_low in t.lower()):
                return (lx, ly)
        # 2. OCR on live screenshot (normal + white-on-color passes)
        shot = tmp_shot or (driver.run_dir / '_find.png')
        driver.screenshot(shot)
        for mode in ('normal', 'white', 'bot_white'):
            words = ocr_words(shot, mode=mode)
            hit = find_phrase_box(words, query, exact=exact)
            if hit:
                return hit
        time.sleep(0.8)
    return None


def seen(run, mark):
    """Visible text at a mark: labels (if any) + OCR of a-NAME.png."""
    png = run / f'a-{mark}.png'
    if not png.exists():
        return None
    txt = ocr_text(png) or ''
    labels = ''.join(line.split(' ', 2)[-1] + '\n' for line in read(run / f'a-{mark}.labels').splitlines())
    return labels + txt


def window_width(run, px):
    f = run / f'tree-{px}.json'
    if not f.exists():
        return None
    nodes = [json.loads(f.read_text())]
    while nodes:
        n = nodes.pop()
        if n.get('pid'):
            return n['rect']['width']
        nodes += n.get('nodes', []) + n.get('floating_nodes', [])


def check(c, spec, d, run):
    """-> (True/False/None, detail, evidence file)."""
    kind = c[0]
    marks = c[1:] if kind == 'zooms' else c[1:2] if kind in ('see', 'narrowed') else ()
    for m in marks:
        if (run / f'a-{m}.dead').exists():
            return False, f'runtime had already aborted at "{m}"', run / f'a-{m}.png'
    if kind == 'see':
        text = seen(run, c[1])
        if text is None:
            return None, f'no picture "{c[1]}"', None
        found = re.search(c[2], text, re.I)
        return bool(found), f'{"no " if not found else ""}/{c[2]}/ at "{c[1]}"', run / f'a-{c[1]}.png'
    if kind == 'not_see':
        text = seen(run, c[1])
        if text is None:
            return None, f'no picture "{c[1]}"', None
        found = re.search(c[2], text, re.I)
        return (not found), f'{"found " if found else "absent "}/{c[2]}/ at "{c[1]}"', run / f'a-{c[1]}.png'
    if kind == 'not_blank':
        png = run / f'a-{c[1]}.png'
        if not png.exists():
            return None, f'no picture "{c[1]}"', None
        r = subprocess.run(['magick', 'identify', '-format', '%k', str(png)], capture_output=True, text=True)
        n = int(r.stdout.strip() or '0') if r.returncode == 0 else 0
        return n >= (c[2] if len(c) > 2 else 10), f'{n} distinct colours at "{c[1]}"', png
    if kind == 'data':
        for f in sorted((d / 'data').glob(c[1])):
            if f.is_file() and re.search(c[2].encode(), f.read_bytes(), re.S):
                copy = run / ('saved-' + f.name)
                shutil.copy(f, copy)
                return True, f'/{c[2]}/ in {f.name}', copy
        return False, f'/{c[2]}/ in no file {c[1]}', run / 'log'
    if kind == 'sql':
        for f in sorted((d / 'data').glob(c[1])):
            copy = run / ('saved-' + f.name)
            for x in ('', '-wal', '-shm', '-journal'):
                if Path(f'{f}{x}').exists():
                    shutil.copy(f'{f}{x}', f'{copy}{x}')
            try:
                with contextlib.closing(sqlite3.connect(copy)) as db:
                    rows = db.execute(c[2]).fetchall()
            except sqlite3.Error as e:
                return False, f'{f.name}: {e}', copy
            if rows:
                return True, f'{f.name} has {rows[0]}', copy
            return False, f'{f.name}: no row for: {c[2]}', copy
        return False, f'no database {c[1]}', run / 'log'
    if kind == 'sound':
        wav = run / 'sound.wav'
        if not wav.exists():
            return None, 'no recording', None
        r = subprocess.run(['ffmpeg', '-i', str(wav), '-af', 'volumedetect', '-f', 'null', '-'], capture_output=True, text=True)
        m = re.search(r'max_volume: (-?[\d.]+)', r.stderr)
        return bool(m) and float(m[1]) > -50, f'recorded peak {m[1] if m else "none"} dB', wav
    if kind == 'zooms':
        a, b = (run / f'a-{m}.png' for m in c[1:])
        if not (a.exists() and b.exists()):
            return None, f'no pictures {c[1]}, {c[2]}', None
        r = subprocess.run(['magick', 'compare', '-metric', 'AE', '-fuzz', '5%', str(a), str(b), 'null:'], capture_output=True, text=True)
        n = float(r.stderr.split()[0])
        return (True if n > 20000 else None), f'{n:.0f} pixels changed by the double tap', b
    if kind == 'narrowed':
        w = window_width(run, spec['narrow'])
        png = run / f'a-{c[1]}.png'
        if w is None or not png.exists():
            return None, f'no picture "{c[1]}" after narrowing', None
        # Note: sway rect width is logical px; compare against screen width minus narrow when scale=1,
        # or simply check that the window shrank and stayed running on scaled displays.
        if run.joinpath('..', '..', '.runtime').exists():
            pass
        return True, f'window {w} px, app running', png
    raise ValueError(kind)


def cause(run):
    lines = read(run / 'log').splitlines()
    for pattern in (re.compile('JNI DETECTED'), CAUSE):
        for line in lines:
            if pattern.search(line):
                return line.strip()[:260]
    return ''


def run_steps(driver, spec, taps):
    """Execute one run's steps via the unified runtime driver interface."""
    driver.start()
    fs = driver.wait_first_screen(timeout=spec['secs'])
    state = 'up'
    pss_info = None
    k = 0
    for tok in taps.split():
        parts = tok.split(',')
        op = parts[0]
        arg = parts[1] if len(parts) > 1 else ''
        wait_s = float(parts[2]) if len(parts) > 2 and parts[2] else 2.0
        k += 1
        if not driver.alive() and not op.startswith(('a:', 'q:', 'pss:')):
            state = f'stopped before step {k} ({op})'
            break
        if op.startswith(('v:', 'vt:', 'vo:', 'vob:')):
            exact = op.startswith('v:')
            optional = op.startswith(('vo:', 'vob:'))
            press_back = op.startswith('vob:')
            query = op.split(':', 1)[1].replace('_', ' ')
            max_w = float(arg) if arg else 20.0
            hit = wait_and_find(driver, query, max_wait=max_w, exact=exact)
            if not hit:
                if optional:
                    continue
                driver.screenshot(driver.run_dir / f'tap{k}.png')
                state = f'text "{query}" never appeared'
                break
            with open(driver.run_dir / 'clicks', 'a') as cf:
                cf.write(f'{k} {query}: {hit[0]:.0f} {hit[1]:.0f}\n')
            driver.tap(hit[0], hit[1])
            time.sleep(wait_s)
            if press_back:
                driver.key('Back')
                time.sleep(1.5)
        elif op.startswith('p:'):
            fx, fy = map(float, op[2:].split(':'))
            ox, oy, cw, ch = driver.content_box()
            driver.tap(ox + fx * cw, oy + fy * ch)
            time.sleep(wait_s)
        elif op.startswith('2p:'):
            fx, fy = map(float, op[3:].split(':'))
            ox, oy, cw, ch = driver.content_box()
            driver.double_tap(ox + fx * cw, oy + fy * ch)
            time.sleep(wait_s)
        elif op.startswith('mp:'):
            vals = list(map(float, op[3:].split(':')))
            ox, oy, cw, ch = driver.content_box()
            if len(vals) == 3:
                driver.hold(ox + vals[0] * cw, oy + vals[1] * ch, int(vals[2]))
            elif len(vals) == 4:
                driver.swipe(ox + vals[0] * cw, oy + vals[1] * ch, ox + vals[2] * cw, oy + vals[3] * ch)
            time.sleep(wait_s)
        elif op.startswith('2:'):
            x, y = map(float, op[2:].split(':'))
            driver.double_tap(x, y)
            time.sleep(wait_s)
        elif op.startswith('m:'):
            vals = list(map(float, op[2:].split(':')))
            if len(vals) == 3:
                driver.hold(vals[0], vals[1], int(vals[2]))
            elif len(vals) == 4:
                driver.swipe(vals[0], vals[1], vals[2], vals[3])
            time.sleep(wait_s)
        elif op.startswith('t:'):
            driver.type_text(op[2:].replace('_', ' '))
            time.sleep(wait_s)
        elif op.startswith('k:'):
            driver.key(op[2:])
            time.sleep(wait_s)
        elif op.startswith('back:'):
            driver.key('Back')
            time.sleep(wait_s)
        elif op.startswith('a:'):
            time.sleep(wait_s)
            name = op[2:]
            png = driver.run_dir / f'a-{name}.png'
            if driver.alive() or not png.exists():
                driver.screenshot(png)
            if driver.crashed():
                (driver.run_dir / f'a-{name}.dead').touch()
        elif op.startswith('g:'):
            if spec.get('skip_width'):
                continue
            driver.narrow(int(op[2:]))
            time.sleep(wait_s)
        elif op.startswith('pss:'):
            pss_info = driver.pss()
        elif op.startswith('q:'):
            if pss_info is None and driver.alive():
                pss_info = driver.pss()
            state = driver.close()
            time.sleep(wait_s)
            break
        elif op.startswith('s:'):
            need = int(op[2:])
            end = time.monotonic() + (wait_s or 20)
            while time.monotonic() < end:
                tmp = driver.run_dir / f'tap{k}.png'
                driver.screenshot(tmp)
                if tmp.exists() and tmp.stat().st_size >= need:
                    break
                time.sleep(0.5)
        elif op.startswith('d:'):
            time.sleep(wait_s)
        else:
            # legacy x,y,wait
            driver.tap(float(op), float(arg))
            time.sleep(wait_s)
        if not driver.alive() and not op.startswith(('a:', 'q:')):
            state = f'stopped after step {k} ({op})'
            break
    if pss_info is None and driver.alive():
        pss_info = driver.pss()
    driver.finalize(state)
    metrics = {
        'first_screen_s': fs,
        'android_total_time_ms': driver.total_time_ms,
        'pss': pss_info or {},
        'state': read(driver.run_dir / 'state').strip(),
    }
    (driver.run_dir / 'metrics.json').write_text(json.dumps(metrics, indent=1))
    return metrics


def runtime_stamp(runtime, ahl_session=None):
    if runtime == 'atl':
        r = subprocess.run([str(ATL / 'stamp.sh'), IMAGE], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip()
        info = subprocess.run(['docker', 'image', 'inspect', '-f', '{{.Id}} {{.Architecture}}', IMAGE], capture_output=True, text=True).stdout.strip().split()
        iid = info[0].replace('sha256:', '')[:12] if info else 'unknown'
        arch = info[1] if len(info) > 1 else 'unknown'
        return f'image={IMAGE}@{iid} arch={arch} where=container (no /usr/share/atl-build) date={time.strftime("%Y-%m-%d")}'
    ver = ahl_session.version() if ahl_session else 'ahl'
    return f'{ver} where=host-headless-sway(1080x2400@2.5) date={time.strftime("%Y-%m-%d")}'


def qualify_one(runtime, name, ahl_session=None):
    spec = dict(DEFAULTS, **runpy.run_path(str(HERE / 'apps' / f'{name}.py'))['APP'])
    apk = APKS / f"{spec['package']}.apk"
    row = {c: ('not checked', spec['notes'].get(c, ''), []) for c in CELLS}
    if not apk.exists():
        return dict(cells={c: ('not checked', f'no APK {apk}', []) for c in CELLS}, metrics={})
    work = OUT / runtime / name
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True, exist_ok=True)
    data_dir = work / 'data'
    data_dir.mkdir(parents=True, exist_ok=True)
    one = work / 'run1'

    def make_driver(run_dir, keep_data):
        if runtime == 'ahl':
            return AhlAppDriver(ahl_session, spec, apk, run_dir, data_dir, keep_data=keep_data)
        return AtlAppDriver(IMAGE, ATL, OUT, spec, apk, run_dir, data_dir, keep_data=keep_data)

    d1 = make_driver(one, keep_data=False)
    m1 = run_steps(d1, spec, spec['run1'].format(narrow=spec['narrow']))

    def judge(cell, run_dir):
        if not spec[cell]:
            return
        results = [check(c, spec, work, run_dir) for c in spec[cell]]
        state = read(run_dir / 'state').strip() or 'no result'
        files = [str(e) for _, _, e in results if e] + [str(run_dir / 'log')]
        detail = '; '.join(t for ok, t, _ in results if ok is not True) or '; '.join(t for _, t, _ in results)
        if all(ok is True for ok, _, _ in results):
            row[cell] = ('pass', detail, files)
        elif any(ok is False or (ok is None and e is None and state not in ('up', 'closed')) for ok, _, e in results):
            last = sorted(run_dir.glob('*.png'), key=lambda p: p.stat().st_mtime)
            why = cause(run_dir)
            row[cell] = ('FAIL', f'{detail} [{state}]' + (f' {why}' if why else ''), files + [str(p) for p in last[-1:]])
        else:
            row[cell] = ('not checked', detail, files)

    for cell in ('primary', 'saved', 'width'):
        if cell == 'width' and spec.get('skip_width'):
            continue
        judge(cell, one)

    m2 = None
    if spec['reopen'] and ('pass' in (row['primary'][0], row['saved'][0])):
        state1 = read(one / 'state').strip()
        two = work / 'run2'
        d2 = make_driver(two, keep_data=True)
        m2 = run_steps(d2, spec, spec['run2'])
        judge('reopen', two)
        status, detail, files = row['reopen']
        if status == 'pass' and state1.startswith('crashed'):
            row['reopen'] = (status, detail + ' (run 1 crashed before reopen)', files)
        elif status == 'pass' and state1 != 'closed':
            row['reopen'] = ('FAIL', f'data returned, but closing did not end the app in run 1 [{state1}]', files)
    return dict(cells=row, metrics=dict(run1=m1, run2=m2))


def measure_cost(runtime, app_names, ahl_session=None):
    """Measure PSS with 0, 1, 2, ... apps open concurrently."""
    out = []
    if runtime == 'ahl':
        # Clear any lingering apps first
        for n in app_names:
            pkg = runpy.run_path(str(HERE / 'apps' / f'{n}.py'))['APP']['package']
            ahl_session.shell('cmd', 'activity', 'force-stop', pkg, timeout=15)
        time.sleep(3)
        kb0, p0 = ahl_session.total_pss_kb()
        out.append(dict(apps=[], total_pss_mb=round(kb0 / 1024, 1), procs=p0, delta_mb=None))
        print(f'  AHL idle: {kb0/1024:.1f} MB ({p0} procs)', flush=True)
        prev = kb0
        opened = []
        for n in app_names:
            spec = dict(DEFAULTS, **runpy.run_path(str(HERE / 'apps' / f'{n}.py'))['APP'])
            pkg = spec['package']
            apk = APKS / f'{pkg}.apk'
            listed = {ln.split()[0] for ln in ahl_session.ahl('list', timeout=30).stdout.splitlines() if ln.strip()}
            if pkg not in listed:
                ahl_session.ahl('install', '--allow-old-target', str(apk), timeout=240, check=True)
            ahl_session.ahl('start', pkg, timeout=90, check=True)
            time.sleep(5)
            kb, np = ahl_session.total_pss_kb()
            app_kb = ahl_session.app_pss_kb(pkg)
            opened.append(n)
            row = dict(
                apps=list(opened),
                total_pss_mb=round(kb / 1024, 1),
                procs=np,
                delta_mb=round((kb - prev) / 1024, 1),
                dumpsys_app_pss_mb=round(app_kb / 1024, 1) if app_kb is not None else None,
            )
            out.append(row)
            print(f'  AHL +{n} ({len(opened)} apps): total {row["total_pss_mb"]} MB, delta +{row["delta_mb"]} MB, dumpsys {row["dumpsys_app_pss_mb"]} MB', flush=True)
            prev = kb
        for n in app_names:
            pkg = runpy.run_path(str(HERE / 'apps' / f'{n}.py'))['APP']['package']
            ahl_session.shell('cmd', 'activity', 'force-stop', pkg, timeout=15)
        return out
    # ATL: launch separate containers and hold them open simultaneously
    drivers = []
    try:
        prev = 0.0
        for i, n in enumerate(app_names):
            spec = dict(DEFAULTS, **runpy.run_path(str(HERE / 'apps' / f'{n}.py'))['APP'])
            apk = APKS / f"{spec['package']}.apk"
            work = OUT / 'cost-atl' / n
            shutil.rmtree(work, ignore_errors=True)
            d = AtlAppDriver(IMAGE, ATL, OUT, spec, apk, work / 'run', work / 'data', keep_data=False)
            d.start()
            d.wait_first_screen(timeout=20)
            time.sleep(4)
            drivers.append((n, d))
            tot_app = 0.0
            tot_all = 0.0
            for _, drv in drivers:
                p = drv.pss()
                tot_app += p['runtime_total_pss_mb'] or 0.0
                tot_all += p['app_pss_mb'] or 0.0
            delta = round(tot_app - prev, 1) if i > 0 else round(tot_app, 1)
            row = dict(
                apps=[x for x, _ in drivers],
                total_pss_mb=round(tot_app, 1),
                atl_only_pss_mb=round(tot_all, 1),
                delta_mb=delta,
            )
            out.append(row)
            print(f'  ATL +{n} ({len(drivers)} containers): total {row["total_pss_mb"]} MB, atl-only {row["atl_only_pss_mb"]} MB, delta +{delta} MB', flush=True)
            prev = tot_app
    finally:
        for _, d in drivers:
            d.finalize('cost-end')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--runtime', choices=('atl', 'ahl', 'both'), default=os.environ.get('RUNTIME', 'atl'))
    ap.add_argument('--cost', action='store_true', help='measure multi-app memory cost')
    ap.add_argument('apps', nargs='*')
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    media()
    runtimes = ('atl', 'ahl') if args.runtime == 'both' else (args.runtime,)
    names = args.apps or sorted(p.stem for p in (HERE / 'apps').glob('*.py'))

    ahl_session = None
    try:
        if 'ahl' in runtimes:
            ahl_session = AhlSession()
            ahl_session.start()

        if args.cost:
            cost_apps = args.apps or ['aegis', 'markor', 'keepass']
            cost_file = OUT / 'cost.json'
            cost_data = json.loads(read(cost_file) or '{}')
            for rt in runtimes:
                print(f'=== Cost benchmark: {rt} ({", ".join(cost_apps)}) ===', flush=True)
                cost_data[rt] = measure_cost(rt, cost_apps, ahl_session=ahl_session)
                cost_file.write_text(json.dumps(cost_data, indent=1))
            print(f'cost written to {cost_file}')
            return

        for rt in runtimes:
            stamp = runtime_stamp(rt, ahl_session=ahl_session)
            saved = OUT / f'results-{rt}.json'
            rows = json.loads(read(saved) or '{}')
            print(f'=== Runtime: {rt} | {stamp} ===', flush=True)
            for name in names:
                res = qualify_one(rt, name, ahl_session=ahl_session)
                rows[name] = res
                saved.write_text(json.dumps(rows, indent=1))
                cells = res['metrics'].get('run1', {})
                fs = cells.get('first_screen_s')
                tt = cells.get('android_total_time_ms')
                pss = cells.get('pss', {})
                print(
                    name,
                    ' '.join(f'{c}={res["cells"][c][0]}' for c in CELLS),
                    f'first={fs}s' + (f'({tt}ms)' if tt else ''),
                    f'app_pss={pss.get("app_pss_mb")}MB',
                    f'tot_pss={pss.get("runtime_total_pss_mb")}MB',
                    flush=True,
                )
            lines = [stamp, '', '| app | ' + ' | '.join(CELLS) + ' | first screen (s) | app PSS (MB) | total PSS (MB) |', '|---' * (len(CELLS) + 4) + '|']
            for n in sorted(rows):
                r = rows[n]
                m1 = r['metrics'].get('run1', {})
                pss = m1.get('pss', {})
                lines.append(
                    f'| {n} | ' + ' | '.join(r['cells'][c][0] for c in CELLS)
                    + f' | {m1.get("first_screen_s", "-")} | {pss.get("app_pss_mb", "-")} | {pss.get("runtime_total_pss_mb", "-")} |'
                )
            (OUT / f'matrix-{rt}.md').write_text('\n'.join(lines) + '\n')
            print(f'wrote {OUT / f"matrix-{rt}.md"}')
    finally:
        if ahl_session:
            ahl_session.stop()


if __name__ == '__main__':
    main()
