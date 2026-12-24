"""Offline comparisons. Use trusted APKs and local images only."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HIT = re.compile(rb'ATL-FILL ([\w.$/<>]+\([^)]*\)\[*([VZBCSIJFD]|L[\w/$]+;))')
REVIEW = re.compile(r'AppOps|Permission|Account|Network|save|Storage|Notification|Security|Credential|KeyStore', re.I)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def matrix(args):
    if 'ATL_JAR' not in (ROOT / 'test-apks.sh').read_text():
        sys.exit("Missing optional host runner. See docs/ATL-VALIDATION.md before comparing builds.")
    paths = [p.resolve(strict=True) for p in args.apk]
    apps = {digest(p): p for p in paths}
    if len(apps) != len(paths):
        sys.exit('Duplicate APK content')
    images = {tag: subprocess.check_output(
        ['docker', 'image', 'inspect', '--format', '{{.Id}}', tag], text=True).strip()
        for tag in ['atl-test', 'atl-test-patched']}
    out = args.out.resolve()
    out.mkdir(parents=True)
    jar = out / 'unfilled.jar'
    jar.write_bytes(args.jar.read_bytes())
    manifest = dict(images=images, jar=digest(jar), seconds=args.seconds,
                    arch=os.uname().machine, apps={h:p.name for h,p in apps.items()},
                    runner=digest(ROOT / 'test-apks.sh'))
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))
    failed = False
    for mode in ['plain', 'unfilled', 'discovery']:
        env = {k:os.environ[k] for k in ['PATH','HOME','USER','XDG_RUNTIME_DIR','DOCKER_HOST'] if k in os.environ}
        env.update(IMAGE=images['atl-test' if mode=='plain' else 'atl-test-patched'],
                   SECS=str(args.seconds), NET='none', JOBS='2')
        if mode == 'unfilled':
            env['ATL_JAR'] = str(jar)
        for offset in range(0, len(paths), 2):
            batch = paths[offset:offset+2]
            result = subprocess.run([ROOT/'test-apks.sh', out/mode/str(offset), *batch], env=env)
            failed |= bool(result.returncode)
            for path in batch:
                case = out/mode/str(offset)/path.stem
                state = case/'state'
                status = state.read_text().strip() if state.exists() else 'missing'
                calls = hits_case(case)
                if status == 'up' and (case/'shot.png').is_file() and (case/'log').stat().st_size:
                    colors = int(subprocess.check_output(['magick','identify','-format','%k',case/'shot.png']))
                    status = 'draw candidate' if colors >= 100 else 'low color'
                if mode != 'discovery' and calls:
                    status = 'unexpected placeholder'
                failed |= status != 'draw candidate'
                with (out/'cases.jsonl').open('a') as stream:
                    print(json.dumps(dict(mode=mode, apk=path.name, state=status, calls=calls)),file=stream)
    summarize(out)
    return failed


def exception_class(log):
    """Keep a diagnostic category only. Exception messages can contain app data."""
    if not log.is_file():
        return None
    with log.open('rb') as stream:
        for line in stream:
            match = re.search(rb'^(?:Caused by: )?((?:[\w$]+\.)+[\w$]+(?:Exception|Error)):',
                              line.strip(b'\x00 \t'))
            if match:
                return match[1].decode()
    return None


def summarize(out):
    rows = [json.loads(line) for line in (out/'cases.jsonl').read_text().splitlines()]
    manifest = json.loads((out/'manifest.json').read_text())
    modes = ['plain', 'unfilled', 'discovery']
    results = {(r['apk'], r['mode']): r for r in rows}
    apps = manifest['apps'].values()
    expected = {(app, mode) for app in apps for mode in modes}
    if not expected or set(results) != expected or len(rows) != len(expected):
        raise ValueError("Incomplete or duplicate matrix evidence")
    lines = ['| APK | Plain | Unfilled | Discovery |', '|---|---|---|---|']
    methods = defaultdict(set)
    for app in apps:
        cells = []
        for mode in modes:
            row = results[app, mode]
            cells.append(row['state'])
            for call in row['calls']:
                methods[call].add(app)
        lines.append('| ' + ' | '.join([app, *cells]) + ' |')
    lines.append('')
    for index, app in enumerate(apps):
        for mode in modes:
            if results[app, mode]['state'] == 'draw candidate':
                continue
            case = out / mode / str(index - index % 2) / Path(app).stem
            error = exception_class(case / 'log')
            if error:
                lines.append(f'- {app} ({mode}) first logged exception class: `{error}`')
    lines.append('')
    lines.extend(ranked(methods))
    text = '\n'.join(lines) + '\n'
    (out/'summary.md').write_text(text)
    print(text)


def ranked(methods):
    yield 'Distinct APKs per signature. Flags are name-based triage only.'
    yield ''
    for call, apps in sorted(methods.items(), key=lambda item: (
            -len(item[1]), not REVIEW.search(item[0]), item[0])):
        flag = 'REVIEW' if REVIEW.search(call) else ''
        yield f'- {len(apps)} ({", ".join(sorted(apps))}) {flag} `{call}`'



def hits_case(case):
    log = case/'log'
    return sorted({m[1].decode() for m in HIT.finditer(log.read_bytes())}) if log.exists() else []


def report(runs):
    methods = defaultdict(set)
    print('| Run | Scenario | Distinct placeholders | Review flags |')
    print('|---|---|---:|---:|')
    for run in runs:
        rows = (run/'baseline.txt').read_text().splitlines()
        if not rows:
            sys.exit('Empty baseline')
        for row in rows:
            state, name, *_ = row.split()
            folder = run/name
            if state != 'PASS' or len(list(folder.glob('*/log'))) != 1:
                sys.exit(f'Incomplete evidence for {name}')
            calls = hits_case(next(folder.glob("*/log")).parent)
            print(f'| {run.name} | {name} | {len(calls)} | {sum(bool(REVIEW.search(c)) for c in calls)} |')
            for call in calls:
                methods[call].add('youtube' if name.startswith('youtube-') else name)
    print()
    print(*ranked(methods), sep='\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(required=True, dest='command')
    summary = sub.add_parser('summary')
    summary.add_argument('out', type=Path)
    r = sub.add_parser('report')
    r.add_argument('runs', type=Path, nargs='+')
    m = sub.add_parser('matrix')
    m.add_argument('out', type=Path)
    m.add_argument('jar', type=Path)
    m.add_argument('apk', type=Path, nargs='+')
    m.add_argument('--seconds', type=int, default=25)
    args = p.parse_args()
    if args.command == 'summary':
        summarize(args.out)
    elif args.command == 'report':
        report(args.runs)
    else:
        if len(set(p.stem for p in args.apk)) != len(args.apk):
            sys.exit('APK names must be unique')
        sys.exit(matrix(args))
