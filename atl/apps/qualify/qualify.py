#!/usr/bin/env python3
"""Acceptance runs for the nine apps of atl/apps/MISSING-API.md.    qualify.py [app...]

Each app (apps/<name>.py) is run twice on the same data: run 1 does the job, narrows the window in the
middle and closes it; run 2 opens it again. A cell is "pass" only when its check found what it looked for,
"FAIL" when the run got there and it was missing (or the app stopped before), "not checked" otherwise.

Needs docker, ffmpeg, magick and tesseract. Live apps (net='bridge') depend on the services they ask.

env: IMAGE=atl-test-phone  APKS=folder of <package>.apk  OUT=~/.cache/atl-gem/qualify
"""
import contextlib, json, os, re, runpy, shutil, sqlite3, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ATL = HERE.parent.parent
OUT = Path(os.environ.get('OUT', '~/.cache/atl-gem/qualify')).expanduser()
IMAGE = os.environ.get('IMAGE', 'atl-test-phone')
APKS = Path(os.environ.get('APKS') or next((p for p in (ATL / 'results/panel-apks', ATL.parents[1] / 'wt-atl/atl/results/panel-apks') if p.is_dir()), ATL / 'results/panel-apks'))
CELLS = ('primary', 'saved', 'reopen', 'width')
# what every app file may set; see apps/aegis.py
DEFAULTS = dict(screen='540x1100', net='none', secs=15, sound=False, narrow=140, env={}, run1='', run2='a:reopen,,3',
                primary=[], saved=[], reopen=[], width=[], notes={})
CAUSE = re.compile(r'NoSuchMethodError|NoClassDefFoundError|NoSuchFieldError|UnsatisfiedLinkError|JNI DETECTED|'
                   r'FATAL EXCEPTION|Caused by|SSLException|SSLHandshake|Fatal signal|Runtime aborting')


def media():
    """Synthetic music and a picture, made once."""
    m = OUT / 'media'
    for d in ('Music', 'Pictures', 'Videos'):
        (m / d).mkdir(parents=True, exist_ok=True)
    (m / 'user-dirs.dirs').write_text(''.join(f'XDG_{n.upper()}_DIR="$HOME/{n}"\n' for n in ('Music', 'Pictures', 'Videos')))
    tone = m / 'Music/qualify-tone.mp3'
    if not tone.exists():
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=90', '-metadata',
                        'title=Qualify Tone', '-metadata', 'artist=Synth', '-q:a', '6', str(tone)], check=True)
    pic = m / 'Pictures/qualify.png'
    if not pic.exists():
        subprocess.run(['magick', '-size', '800x600', 'xc:#203060', '-fill', '#f0c020', '-draw', 'circle 400,300 400,120',
                        '-fill', 'white', '-pointsize', '90', '-gravity', 'south', '-annotate', '+0+20', 'QUALIFY', str(pic)], check=True)
    return m


def mouse():
    """atl/vmouse/vmouse.c plus one thing: "X Y MS" holds the button for MS milliseconds (a long press)."""
    src = (ATL / 'vmouse/vmouse.c').read_text()
    old = 'zwlr_virtual_pointer_v1_frame(p); wl_display_roundtrip(dpy); usleep(80000);\n\t\t\tfor (int i = 1;'
    if old not in src:
        sys.exit('atl/vmouse/vmouse.c changed; mouse() needs updating')
    (OUT / 'vmouse-hold.c').write_text(src.replace(old, old.replace('usleep(80000);', 'usleep(down && n == 3 ? x2 * 1000 : 80000);')))
    xml = '/usr/share/wlr-protocols/unstable/wlr-virtual-pointer-unstable-v1.xml'
    built = subprocess.run(['docker', 'run', '--rm', '-i', '--network', 'none', IMAGE, 'bash', '-ec',
                            f'cd "$(mktemp -d)"; cat >m.c; wayland-scanner client-header {xml} vp.h; wayland-scanner private-code {xml} vp.c; '
                            'cc -o m m.c vp.c -lwayland-client; cat m'],
                           input=(OUT / 'vmouse-hold.c').read_bytes(), capture_output=True, check=True).stdout
    (OUT / 'vmouse').write_bytes(built)
    (OUT / 'vmouse').chmod(0o755)


def drive(spec, apk, work, taps):
    env = dict(os.environ, TAPS=taps, IMAGE=IMAGE, JOBS='1', KEEP_DATA='1', NET=spec['net'], SCREEN=spec['screen'],
               SECS=str(spec['secs']), SOUND='' if spec['sound'] else 'no', MEDIA=str(OUT / 'media'), VMOUSE=str(OUT / 'vmouse'), **spec['env'])
    subprocess.run([str(OUT / 'driver.sh'), str(work), str(apk)], env=env, check=True, stdout=subprocess.DEVNULL)


def keep(d, run):
    """Moves a run's evidence aside; the data folder stays for the next run."""
    r = d / run
    r.mkdir()
    for f in d.iterdir():
        if f.name not in ('data', 'run1', 'run2'):
            shutil.move(f, r / f.name)
    return r


def read(path):
    return path.read_text(errors='replace') if path.exists() else ''


def seen(run, mark):
    """The texts of a mark: what ATL says its views show, and what can be read off the picture."""
    png = run / f'a-{mark}.png'
    if not png.exists():
        return None
    ocr = run / f'a-{mark}.ocr'
    if not ocr.exists():
        big = run / f'a-{mark}.big.png'
        subprocess.run(['magick', str(png), '-resize', '200%', '-colorspace', 'gray', str(big)], check=True)
        ocr.write_text(subprocess.run(['tesseract', str(big), '-', '-l', 'afr'], capture_output=True, text=True).stdout)
        big.unlink()
    labels = ''.join(line.split(' ', 2)[-1] + '\n' for line in read(run / f'a-{mark}.labels').splitlines())
    return labels + ocr.read_text()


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
    """-> (True/False/None, detail, evidence file). None: the run never got to the place to look."""
    kind = c[0]
    marks = c[1:] if kind == 'zooms' else c[1:2] if kind in ('see', 'narrowed') else ()
    for m in marks:  # a hung app keeps its last picture up, which proves nothing
        if (run / f'a-{m}.dead').exists():
            return False, f'ATL had already aborted at "{m}"', run / f'a-{m}.png'
    if kind == 'see':  # ('see', mark, regex)
        text = seen(run, c[1])
        if text is None:
            return None, f'no picture "{c[1]}"', None
        found = re.search(c[2], text, re.I)
        return bool(found), f'{"no " if not found else ""}/{c[2]}/ at "{c[1]}"', run / f'a-{c[1]}.png'
    if kind == 'data':  # ('data', glob under the data folder, regex on the bytes)
        for f in sorted((d / 'data').glob(c[1])):
            if f.is_file() and re.search(c[2].encode(), f.read_bytes(), re.S):
                copy = run / ('saved-' + f.name)
                shutil.copy(f, copy)
                return True, f'/{c[2]}/ in {f.name}', copy
        return False, f'/{c[2]}/ in no file {c[1]}', run / 'log'
    if kind == 'sql':  # ('sql', glob under the data folder, query): the database has a row for it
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
    if kind == 'zooms':  # ('zooms', mark, mark): the picture changed after a double tap; no change does not say why
        a, b = (run / f'a-{m}.png' for m in c[1:])
        if not (a.exists() and b.exists()):
            return None, f'no pictures {c[1]}, {c[2]}', None
        r = subprocess.run(['magick', 'compare', '-metric', 'AE', '-fuzz', '5%', str(a), str(b), 'null:'], capture_output=True, text=True)
        n = float(r.stderr.split()[0])
        return (True if n > 20000 else None), f'{n:.0f} pixels changed by the double tap', b
    if kind == 'narrowed':  # ('narrowed', mark): the window did shrink, and no text sits past its new edge
        w, want = window_width(run, spec['narrow']), int(spec['screen'].split('x')[0]) - spec['narrow']
        png = run / f'a-{c[1]}.png'
        if w is None or not png.exists():
            return None, f'no picture "{c[1]}" after narrowing', None
        if w != want:
            return False, f'window {w} px, expected {want}', png
        # informative only: a pager keeps its next page past the edge, so this does not decide anything
        past = [l for l in read(run / f'a-{c[1]}.labels').splitlines()
                if l.split(' ')[0].isdigit() and w < int(l.split(' ')[0]) - 20 < want + spec['narrow']]
        return True, f'window {w} px, app running' + (f' (listed past the edge: {past[0]})' if past else ''), png
    raise ValueError(kind)


def cause(run):
    lines = read(run / 'log').splitlines()
    for pattern in (re.compile('JNI DETECTED'), CAUSE):  # what took the process down first, then anything thrown
        for line in lines:
            if pattern.search(line):
                return line.strip()[:260]
    return ''


def qualify(name):
    spec = dict(DEFAULTS, **runpy.run_path(str(HERE / 'apps' / f'{name}.py'))['APP'])
    apk = APKS / f"{spec['package']}.apk"
    row = {c: ('not checked', spec['notes'].get(c, ''), []) for c in CELLS}
    if not apk.exists():
        return {c: ('not checked', f'no APK {apk}', []) for c in CELLS}
    work = OUT / name
    shutil.rmtree(work, ignore_errors=True)
    d = work / spec['package']
    drive(spec, apk, work, spec['run1'].format(narrow=spec['narrow']))
    one = keep(d, 'run1')

    def judge(cell, run):
        if not spec[cell]:
            return
        results = [check(c, spec, d, run) for c in spec[cell]]
        state = read(run / 'state').strip() or 'no result'
        files = [str(e) for _, _, e in results if e] + [str(run / 'log')]
        detail = '; '.join(t for ok, t, _ in results if ok is not True) or '; '.join(t for _, t, _ in results)
        if all(ok is True for ok, _, _ in results):
            row[cell] = ('pass', detail, files)
        elif any(ok is False or (ok is None and e is None and state not in ('up', 'closed')) for ok, _, e in results):
            last = sorted(run.glob('*.png'), key=lambda p: p.stat().st_mtime)
            why = cause(run)
            row[cell] = ('FAIL', f'{detail} [{state}]' + (f' {why}' if why else ''), files + [str(p) for p in last[-1:]])
        else:
            row[cell] = ('not checked', detail, files)

    for cell in ('primary', 'saved', 'width'):
        judge(cell, one)
    if row['primary'][0] == 'FAIL' and row['width'][0] == 'pass':
        row['width'] = ('not checked', 'the window narrowed and the app kept running, but the job itself had failed: ' + row['width'][1], row['width'][2])
    # reopening only means something if there was something to find again
    if spec['reopen'] and 'pass' in (row['primary'][0], row['saved'][0]):
        state = read(one / 'state').strip()
        drive(spec, apk, work, spec['run2'])
        two = keep(d, 'run2')
        judge('reopen', two)
        status, detail, files = row['reopen']
        if status == 'pass' and state.startswith('crashed'):
            row['reopen'] = (status, detail + ' (run 1 had aborted: this is reopening after a crash)', files)
        elif status == 'pass' and state != 'closed':
            row['reopen'] = ('FAIL', f'data is back, but closing the window did not end the app in run 1 [{state}]', files)
    return row


def main():
    names = sys.argv[1:] or sorted(p.stem for p in (HERE / 'apps').glob('*.py'))
    OUT.mkdir(parents=True, exist_ok=True)
    media()
    mouse()
    subprocess.run([str(HERE / 'driver.sh'), str(OUT / 'driver.sh')], check=True)
    stamp = subprocess.run([str(ATL / 'stamp.sh'), IMAGE], capture_output=True, text=True, check=True).stdout.strip()
    saved = OUT / f'results-{IMAGE}.json'
    rows = json.loads(read(saved) or '{}')
    for name in names:
        rows[name] = qualify(name)
        saved.write_text(json.dumps(rows, indent=1))
        print(name, ' '.join(f'{c}={rows[name][c][0]}' for c in CELLS), flush=True)
    table = [stamp, '', '| app | ' + ' | '.join(CELLS) + ' |', '|---' * (len(CELLS) + 1) + '|']
    table += [f'| {n} | ' + ' | '.join(rows[n][c][0] for c in CELLS) + ' |' for n in sorted(rows)]
    table.append('')
    for n in sorted(rows):
        for c in CELLS:
            status, detail, files = rows[n][c]
            table.append(f'- {n} / {c}: {status}. {detail}' + ''.join(f'\n    {f}' for f in dict.fromkeys(files)))
    (OUT / 'matrix.md').write_text('\n'.join(table) + '\n')
    print('\n'.join(table[:4 + len(rows)]))
    print(f'evidence: {OUT / "matrix.md"}')


if __name__ == '__main__':
    main()
