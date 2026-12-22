"""Offline mobile Linux board studies. Never contacts a phone or runs device profiles."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys
import subprocess
import tempfile

from port_audit import audit, fdt, walk

PROFILES = Path(__file__).resolve().parents[1] / 'ports'
SYMBOL = re.compile(r'CONFIG_[A-Z0-9_]+')
NAME = re.compile(r'[a-z0-9][a-z0-9_-]*')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_profile(path):
    data = json.loads(path.read_text())
    require(isinstance(data, dict) and data.get('version') == 1, 'expected profile version 1')
    for key in ('name', 'soc'):
        require(isinstance(data.get(key), str) and NAME.fullmatch(data[key]), 'invalid ' + key)
    for key in ('variant', 'next', 'reference'):
        require(isinstance(data.get(key), str) and data[key].strip(), 'missing ' + key)
    require(isinstance(data.get('root'), list) and data['root'] and
            all(isinstance(x, str) and x for x in data['root']), 'missing root compatibles')
    require(re.fullmatch('[0-9a-f]{40}', str(data.get('revision'))), 'expected a full Git revision')
    require(isinstance(data.get('checks'), list), 'checks must be a list')
    names = set()
    for item in data['checks']:
        require(isinstance(item, dict) and isinstance(item.get('id'), str)
                and NAME.fullmatch(item['id']) and item['id'] not in names, 'invalid or duplicate check')
        names.add(item['id'])
        require(item.get('expect') in ('enabled', 'disabled', 'inspect'), 'invalid expectation')
        require(isinstance(item.get('compatible'), str) and item['compatible'], 'missing compatible')
        config = item.get('config', {})
        require(isinstance(config, dict) and all(SYMBOL.fullmatch(k) and v in ('y', 'n', 'm')
                for k, v in config.items()), 'invalid config requirement')
        if 'label' in item:
            require(isinstance(item['label'], str) and NAME.fullmatch(item['label']), 'invalid DT label')
        require(set(item) <= {'id', 'expect', 'compatible', 'config', 'label'}, 'unknown check key')
    require(set(data) <= {'version', 'name', 'variant', 'soc', 'next', 'reference',
                          'revision', 'root', 'checks', 'dts'}, 'unknown profile key')
    if 'dts' in data:
        require(isinstance(data['dts'], str) and data['dts'].endswith('.dts'), 'invalid dts')
    return data


def revision(kernel):
    def git(*args):
        return subprocess.check_output(['git', '-C', kernel, *args], text=True).strip()
    require((kernel / 'drivers').is_dir() and Path(git('rev-parse', '--show-toplevel')).resolve()
            == kernel.resolve(), 'use a Linux Git checkout root')
    require(not git('status', '--porcelain', '--untracked-files=normal'), 'use a clean kernel checkout')
    return git('rev-parse', 'HEAD')


def catalog(repo, soc):
    """Read only the scalar identity fields of Omamobile descriptors, never source them."""
    require((repo / 'device').is_dir(), 'expected an Omamobile tree with device/')
    rows = []
    for path in sorted((repo / 'device').glob('*/device.conf')):
        fields = {}
        for line in path.read_text().splitlines():
            key, _, value = line.partition('=')
            if key in ('SOC', 'NAME', 'COMPATIBLE', 'BOOT_METHOD', 'DTB'):
                parts = shlex.split(value, comments=True)
                if len(parts) == 1:
                    fields[key] = parts[0]
        if not soc or fields.get('SOC') == soc:
            rows.append(dict(device=path.parent.name, soc=fields.get('SOC', '?'),
                             compatible=fields.get('COMPATIBLE', '?'),
                             method=fields.get('BOOT_METHOD', 'android-v4 (default)'),
                             dtb=fields.get('DTB', '-')))
    return rows


def compile_board(kernel, source, dest):
    tree = (kernel / 'arch/arm64/boot/dts').resolve()
    source = (tree / source).resolve(strict=True)
    require(source.is_relative_to(tree), 'DTS must be under arch/arm64/boot/dts')
    includes = kernel / 'scripts/dtc/include-prefixes'
    raw = subprocess.check_output(['cpp', '-nostdinc', '-I', includes, '-undef',
                                   '-D__DTS__', '-x', 'assembler-with-cpp', source])
    subprocess.run(['dtc', '-@', '-I', 'dts', '-O', 'dtb', '-o', dest], input=raw, check=True)


def read_config(path):
    result = {}
    for line in path.read_text().splitlines():
        set_value = re.fullmatch(r'(CONFIG_\w+)=(.*)', line)
        unset = re.fullmatch(r'# (CONFIG_\w+) is not set', line)
        if set_value or unset:
            key = (set_value or unset)[1]
            value = set_value[2] if set_value else 'n'
            require(key not in result or result[key] == value, 'conflicting assignments for ' + key)
            result[key] = value
    require(result.get('CONFIG_ARM64') == 'y', 'expected a resolved arm64 .config')
    return result


def inventory(blob):
    """Seed inventory only. Users choose dependencies and required states."""
    candidates = {}
    for node in walk(blob):
        if not node['compatible'] or node['path'] == '/':
            continue
        unit = node['path'].rsplit('/', 1)[-1].split('@')[0]
        if unit not in ('usb', 'ufs', 'ufshc', 'touchscreen', 'panel', 'gpu', 'wifi',
                        'bluetooth', 'remoteproc', 'modem', 'sound') and not node['firmware']:
            continue
        compat = node['compatible'][0]
        key = re.sub('[^a-z0-9_-]+', '-', compat.lower()).strip('-')
        if key and key not in candidates:
            candidates[key] = dict(id=key, compatible=compat, expect='inspect')
    return list(candidates.values())


def evaluate(check, nodes, config, labels=None):
    found = [r for r in nodes if check['compatible'] in r['compatible']]
    if 'label' in check:
        found = [r for r in found if r['path'] == (labels or {}).get(check['label'])]
    enabled = [r for r in found if r['enabled']]
    gaps, review = [], []
    mode = check['expect']
    if not found:
        gaps.append('node or label missing' if 'label' in check else 'node missing')
    elif mode == 'disabled' and enabled:
        gaps.append('unexpectedly enabled')
    elif mode == 'enabled' and not enabled:
        gaps.append('disabled here or by parent')
    if mode == 'inspect':
        review.append('inventory only')
    if len(found) > 1:
        review.append('multiple instances, verify wiring')
    for r in found:
        if r['match'] != 'first':
            review.append(r['match'] + ' at ' + r['path'])
    states = {}
    for key, want in check.get('config', {}).items():
        actual = config.get(key, 'unknown')
        states[key] = actual
        if actual == 'unknown':
            review.append(key + ' unverified')
        elif actual != want:
            gaps.append(f'{key}={actual}, need {want}')
    return dict(id=check['id'], expect=mode, compatible=check['compatible'],
                state='gap' if gaps else 'review' if review else 'consistent',
                gaps=gaps, review=review, config=states, expected_config=check.get('config', {}),
                paths=[r['path'] for r in found], enabled=[r['path'] for r in enabled],
                drivers=sorted({s for r in found for s in r['sources']}))


def study(args):
    profile = load_profile(args.profile)
    require(profile['checks'], 'add reviewed checks to the draft profile first')
    kernel = args.kernel.resolve()
    rev = revision(kernel)
    require(rev == profile['revision'], 'kernel revision differs from profile, review and repin')
    config = read_config(args.config) if args.config else {}
    with tempfile.TemporaryDirectory() as tmp:
        blob = args.dtb
        if not blob:
            require('dts' in profile, 'supply --dtb from the board-specific build')
            blob = Path(tmp) / 'study.dtb'
            compile_board(kernel, profile['dts'], blob)
        require(fdt(blob.resolve(strict=True), '/', 'compatible') == profile['root'],
                'wrong DTB root or compatible order')
        labels = {}
        for check in profile['checks']:
            if 'label' in check:
                key = check['label']
                labels[key] = ' '.join(fdt(blob.resolve(), '/__symbols__', key))
        raw = audit(kernel, blob, args.sibling)
        identity = dict(kernel=rev, dtb=digest(blob), profile=digest(args.profile),
                        config=digest(args.config) if args.config else None,
                        sibling=digest(args.sibling) if args.sibling else None)
    checks = [evaluate(c, raw['nodes'], config, labels) for c in profile['checks']]
    return dict(version=1, name=profile['name'], variant=profile['variant'], inputs=identity,
                source=profile['reference'], checks=checks, next=profile['next'], audit=raw)


def summary(report):
    print(f"{report['name']} / {report['variant']} | source and host checks only")
    if not report['inputs']['config']:
        print('No final .config supplied. Build dependencies remain unverified.')
    for c in report['checks']:
        reasons = c['gaps'] + c['review']
        print(f"{c['state']:10} {c['id']} [{c['expect']}]  {', '.join(reasons) or c['compatible']}")
    raw = report['audit']
    print('DT firmware names (including disabled nodes):',
          ', '.join(sorted({f for n in raw['nodes'] for f in n['firmware']})) or 'none declared')
    if 'sibling' in raw:
        print('Target-only compatibles:', ', '.join(raw['target_only']) or 'none')
        print('Sibling-only compatibles:', ', '.join(raw['sibling_only']) or 'none')
        print('Changed effective status:', len(raw['changed_status']))
    first = next((c for c in report['checks'] if c['gaps']), None)
    if first:
        print('Resolve first:', first['id'], first['gaps'][0])
    print('Profile follow-up:', report['next'])
    print('No hardware result or installation permission.')


def contrast(left, right):
    for r in (left, right):
        require(r.get('version') == 1 and r.get('checks'), 'expected a study report')
    before, after = ({c['id']: c for c in r['checks']} for r in (left, right))
    print(left['name'], '->', right['name'])
    print('Changed inputs:', ', '.join(k for k in left['inputs']
                                        if left['inputs'][k] != right['inputs'].get(k)) or 'none')
    def firmware(report):
        return {name for n in report['audit']['nodes'] for name in n['firmware']}
    old, new = firmware(left), firmware(right)
    if old != new:
        print('DT firmware names removed:', ', '.join(sorted(old - new)) or 'none')
        print('DT firmware names added:', ', '.join(sorted(new - old)) or 'none')
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if not a or not b:
            print(key, 'check added' if b else 'check removed')
            continue
        changed = [k for k in a if a[k] != b.get(k)]
        if changed:
            print(key, a['state'], '->', b['state'], '|', ', '.join(changed))
            for field in ('compatible', 'config', 'drivers', 'gaps'):
                if field in changed:
                    print(' ', field, a[field], '->', b[field])
        else:
            print(key, 'same recorded evidence', a['state'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='cmd', required=True)
    cat = cmds.add_parser('catalog', help='find existing Omamobile descriptors by SoC')
    cat.add_argument('repo', type=Path)
    cat.add_argument('--soc')
    new = cmds.add_parser('new', help='start a draft profile from a public DTB, prints JSON')
    new.add_argument('name')
    new.add_argument('kernel', type=Path)
    new.add_argument('dtb', type=Path)
    for key in ('variant', 'soc', 'reference'):
        new.add_argument('--' + key, required=True)
    check = cmds.add_parser('study', help='check a profile against a pinned kernel')
    check.add_argument('profile', type=Path)
    check.add_argument('kernel', type=Path)
    check.add_argument('--dtb', type=Path, help='prebuilt public board DTB instead of the plain DTS')
    check.add_argument('--config', type=Path, help='resolved arm64 .config')
    check.add_argument('--sibling', type=Path, help='public sibling DTB to compare')
    check.add_argument('--save', type=Path, help='new private JSON report, never overwritten')
    check.add_argument('--strict', action='store_true', help='exit 2 on gaps or unverified config requirements')
    diff = cmds.add_parser('compare', help='compare saved studies by check ID')
    diff.add_argument('before', type=Path)
    diff.add_argument('after', type=Path)
    cmds.add_parser('list', help='validate and list bundled studies')
    args = parser.parse_args()
    try:
        if args.cmd == 'catalog':
            for row in catalog(args.repo, args.soc):
                print('{device:14} {soc:12} {method:22} {compatible:26} {dtb}'.format(**row))
        elif args.cmd == 'list':
            for path in sorted(PROFILES.glob('*.json')):
                p = load_profile(path)
                print(p['name'], p['soc'], p['variant'], p['revision'][:12])
        elif args.cmd == 'new':
            root = fdt(args.dtb.resolve(strict=True), '/', 'compatible')
            require(root and NAME.fullmatch(args.name) and NAME.fullmatch(args.soc), 'invalid identity')
            print(json.dumps(dict(version=1, name=args.name, variant=args.variant, soc=args.soc,
                                  reference=args.reference, revision=revision(args.kernel), root=root,
                                  checks=inventory(args.dtb.resolve()), next='Review board identity and define checks.'), indent=2))
        elif args.cmd == 'compare':
            contrast(json.loads(args.before.read_text()), json.loads(args.after.read_text()))
        else:
            report = study(args)
            summary(report)
            if args.save:
                with args.save.open('x') as out:
                    json.dump(report, out, indent=2)
                    out.write('\n')
            if args.strict and (all(c['expect'] == 'inspect' for c in report['checks']) or
                                any(c['gaps'] or 'unknown' in c['config'].values()
                                    for c in report['checks'])):
                print('Unmet or undefined study requirements', file=sys.stderr)
                raise SystemExit(2)
    except (ValueError, OSError, subprocess.CalledProcessError, KeyError, TypeError) as exc:
        parser.error(str(exc))
