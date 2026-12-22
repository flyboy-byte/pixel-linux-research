#!/usr/bin/env python3
"""Compare public, compiled Linux board DTBs to driver source. No device I/O."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

# A literal in an OF match table is a lead. Macros, bus IDs and dynamic matching
# need manual review. Never equate a source hit with a driver bound on hardware.
MATCH = re.compile(rb'\.compatible\s*=\s*"([^"]+)"')


def fdt(blob, path, prop=None):
    args = ['fdtget', '-l'] if prop is None else ['fdtget', '-t', 's', '-d', '']
    if prop is not None:
        args += [str(blob), path, prop]
    else:
        args += [str(blob), path]
    return subprocess.check_output(args, text=True).split()


def walk(blob, path='/', parent=True):
    state = fdt(blob, path, 'status')
    enabled = parent and state in ([], ['ok'], ['okay'])
    compat = fdt(blob, path, 'compatible')
    firmware = fdt(blob, path, 'firmware-name')
    if compat or firmware:
        yield dict(path=path, enabled=enabled, compatible=compat, firmware=firmware)
    for child in fdt(blob, path):
        if child not in ('__symbols__', '__fixups__', '__local_fixups__'):
            yield from walk(blob, path.rstrip('/') + '/' + child, enabled)


def index(kernel, wanted):
    hits = {value: [] for value in wanted}
    for folder in ('drivers', 'sound'):
        for source in sorted((kernel / folder).rglob('*.c')):
            if source.is_symlink():
                continue
            for value in set(MATCH.findall(source.read_bytes())):
                name = value.decode('ascii', errors='ignore')
                if name in hits:
                    hits[name].append(str(source.relative_to(kernel)))
    return hits


def classify(compat, hits):
    for pos, value in enumerate(compat):
        if hits.get(value):
            return ('fallback' if pos else 'first'), value, hits[value]
    return 'unresolved', None, []


def audit(kernel, dtb, compare=None):
    rows = list(walk(dtb.resolve(strict=True)))
    if not rows or rows[0]['path'] != '/' or not rows[0]['compatible']:
        raise ValueError('expected a complete board DTB with root compatible')
    names = {c for row in rows for c in row['compatible']}
    hits = index(kernel, names)
    for row in rows:
        kind, value, sources = classify(row['compatible'], hits)
        row.update(match=kind, matched=value, sources=sources)
    result = dict(board=rows[0]['compatible'], nodes=rows)
    if compare:
        sibling = list(walk(compare.resolve(strict=True)))
        if not sibling or sibling[0]['path'] != '/' or not sibling[0]['compatible']:
            raise ValueError('expected a complete sibling DTB')
        other = {c for row in sibling for c in row['compatible']}
        result['sibling'] = sibling[0]['compatible']
        # Compare enabled state only where both path and compatible list agree.
        prior = {(r['path'], tuple(r['compatible'])): r['enabled'] for r in sibling}
        result['changed_status'] = [r['path'] for r in rows
                                    if prior.get((r['path'], tuple(r['compatible'])),
                                                 r['enabled']) != r['enabled']]
        result.update(target_only=sorted(names - other), sibling_only=sorted(other - names))
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('kernel', type=Path)
    p.add_argument('dtb', type=Path)
    p.add_argument('--compare', type=Path, help='optional sibling DTB')
    args = p.parse_args()
    if not (args.kernel / 'drivers').is_dir():
        p.error('provide a Linux source tree')
    try:
        result = audit(args.kernel, args.dtb, args.compare)
    except (ValueError, OSError, subprocess.CalledProcessError) as exc:
        p.error(str(exc))
    json.dump(result, sys.stdout, indent=2)
    print()


if __name__ == '__main__':
    main()
