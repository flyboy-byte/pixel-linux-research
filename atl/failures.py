#!/usr/bin/env python3
"""What apps fail on at run time, counted by app: reads the logs test-apks.sh leaves and ranks each missing class, method,
field or native symbol by how many different apps hit it. Only an app's newest run counts, so fixed gaps drop out.
  failures.py RESULTS... [--since DAYS] [--all]"""
import collections, re, sys, time
from pathlib import Path

PATTERNS = [('method', re.compile(r'NoSuchMethodError: (?:No (?:static |virtual |direct |interface )?method )?(.{8,180}?)(?:$| in class| or its super)')),
            ('field', re.compile(r'NoSuchFieldError: (?:No (?:static |instance )?field )?(.{4,160}?)(?:$| in class| or its super)')),
            ('class', re.compile(r'(?:ClassNotFoundException: (?:Didn\'t find class ")?|NoClassDefFoundError: (?:Failed resolution of: )?)L?([\w./$]+)')),
            ('native', re.compile(r'UnsatisfiedLinkError: (?:No implementation found for )?(.{8,180})')),
            ('abstract', re.compile(r'AbstractMethodError: (.{8,180})'))]
OURS = re.compile(r'^(android|java|javax|dalvik|libcore|org[./]json|org[./]xml|com[./]android|com[./]google[./]android)')


def app_of(log):
    name = log.parent.name
    return re.sub(r'[-_]v?\d[\w.]*$', '', name)


def main(args):
    since, every, roots = 0, False, []
    while args:
        a = args.pop(0)
        if a == '--since':
            since = time.time() - 86400 * float(args.pop(0))
        elif a == '--all':
            every = True
        else:
            roots.append(Path(a))
    newest = {}
    for root in roots:
        for log in root.rglob('log'):
            if log.is_file() and log.stat().st_mtime >= since:
                k = app_of(log)
                if k not in newest or log.stat().st_mtime > newest[k].stat().st_mtime:
                    newest[k] = log
    hits = collections.defaultdict(set)
    for app, log in newest.items():
        for line in log.open(errors='replace'):
            for kind, p in PATTERNS:
                m = p.search(line)
                if m:
                    what = m.group(1).strip().replace('/', '.').rstrip(';.')
                    # a class of the app's own that is missing is the app looking for something optional
                    if every or kind != 'class' or OURS.match(what):
                        hits[kind, what].add(app)
    print(f'{len(newest)} apps, newest run of each')
    for (kind, what), apps in sorted(hits.items(), key=lambda x: (-len(x[1]), x[0]))[:40]:
        print(f'{len(apps):3}  {kind:8} {what[:110]}  [{", ".join(sorted(apps))[:70]}]')


if __name__ == '__main__':
    main(sys.argv[1:] or [sys.exit(__doc__)])
