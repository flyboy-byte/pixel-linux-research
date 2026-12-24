"""Compare two complete ATL baseline directories, including failed scenarios."""
import argparse
from pathlib import Path
import re
import sys

from compare import hits_case, REVIEW

EXPECTED = ('probe', 'accelerometer', 'multitouch', 'compose', 'demo', 'gles3',
            'dragtree', 'newpipe', 'youtube-home', 'youtube-search', 'youtube-video')


def valid_picture(path):
    if not path.is_file():
        return False
    with path.open('rb') as stream:
        return stream.read(8) == bytes.fromhex('89504e470d0a1a0a')


def load(folder):
    rows = {}
    for line in (folder / 'baseline.txt').read_text().splitlines():
        fields = line.split()
        if len(fields) < 2 or fields[0] not in ('PASS', 'FAIL', 'SKIP'):
            raise ValueError('Malformed baseline row')
        state, name = fields[:2]
        if name not in EXPECTED or name in rows:
            raise ValueError(f'Unknown or duplicate scenario {name}')
        case = folder / name
        records = list(case.glob('*/log'))
        summary = case / 'summary.tsv'
        apk = '?'
        gaps = None
        if len(records) == 1 and records[0].stat().st_size and summary.is_file():
            run = records[0].parent
            data = summary.read_text(errors='replace').splitlines()
            parts = data[0].split('\t') if len(data) == 1 else []
            if (len(parts) >= 4 and parts[0] == run.name
                    and re.fullmatch('[0-9a-f]{8}', parts[3])):
                apk = parts[3]
                gaps = set(hits_case(run))
                if state == 'PASS' and (parts[1] != 'up' or
                        not (run / 'state').is_file() or
                        (run / 'state').read_text().strip() != 'up' or
                        not valid_picture(folder / (name + '.png'))):
                    state = 'INCOMPLETE'
        if gaps is None and state == 'PASS':
            state = 'INCOMPLETE'
        rows[name] = state, apk, gaps
    return rows


def diff(before, after):
    failed = False
    print('| Scenario | Before | After | APK prefixes | New / absent calls |')
    print('|---|---|---|---|---|')
    flags = set()
    for name in EXPECTED:
        old, left, a = before.get(name, ('MISSING', '?', None))
        new, right, b = after.get(name, ('MISSING', '?', None))
        delta = 'unknown'
        failed |= old != 'PASS' or new != 'PASS'
        if a is not None and b is not None:
            delta = f'+{len(b-a)} / -{len(a-b)}'
            flags.update((name, method) for method in b-a if REVIEW.search(method))
            failed |= bool(b-a)
        print(f'| {name} | {old} | {new} | {left} → {right} | {delta} |')
    print('\nNew calls require review. Different APK prefixes indicate different inputs.')
    print('An absent call may mean a code path was never reached.')
    for name, method in sorted(flags):
        print(f'- {name} needs review for `{method}`')
    return failed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before', type=Path)
    parser.add_argument('after', type=Path)
    args = parser.parse_args()
    try:
        sys.exit(diff(load(args.before), load(args.after)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
