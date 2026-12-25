#!/usr/bin/env python3
"""What stops a class from loading or a callback from arriving: the shape of the framework, not single methods.

  structure.py ATL_JAR_DIR app.apk ...    Android classes and interfaces that the apps' own classes extend or implement and ATL lacks,
                                          the ones most apps need first
  structure.py ATL_JAR_DIR                ATL's listeners, callbacks and adapters that lack methods the real ones have (Android 10)

ATL_JAR_DIR: a folder with ATL's dex jars (api-impl, core-*). Missing single methods: gaps.py
"""
import collections, os, pathlib, re, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import gaps
API = int(os.environ.get('API', 29)); have = {}
for j in pathlib.Path(sys.argv[1]).glob('*.jar'):
    for d in gaps.dexes(j): have.update(d.classes)
f = sorted(pathlib.Path(os.environ.get('ANDROID_HOME', os.path.expanduser('~/Android/Sdk'))).glob('platforms/*/data/api-versions.xml'))[-1]
real = {c.get('name'): c for c in ET.parse(f).getroot().iter('class')}
since = lambda e, d='1': int((e.get('since') or d).split('.')[0])
if len(sys.argv) > 2:
    use = collections.defaultdict(lambda: collections.defaultdict(list))
    for apk in sys.argv[2:]:
        own, sup = set(), []
        for d in gaps.dexes(apk):
            own |= d.classes.keys(); sup += [(p, k) for k, v in d.classes.items() for p in v[0]]
        for p, k in sup:
            if p not in own and p not in have and p[1:-1] in real and since(real[p[1:-1]]) <= API: use[p][pathlib.Path(apk).name].append(k[1:-1])
    for p in sorted(use, key=lambda p: (-len(use[p]), p)): print(len(use[p]), 'apps', p[1:-1], 'e.g.', next(iter(use[p].values()))[0])
else:
    for k in sorted(have):
        c = real.get(k[1:-1])
        if c is None or not re.search(r'(Listener|Callbacks?|Client|Observer|Receiver|Connection|Handler|Filter|Factory|Adapter|Watcher)$', k[:-1]): continue
        got = set(have[k][1]); miss = [m.get('name') for m in c.findall('method') if since(m, c.get('since') or '1') <= API and not m.get('removed') and m.get('name') not in got and m.get('name')[0] != '<']
        if miss and (not got or len(miss) < 4): print(k[1:-1], '(empty)' if not got else '', *miss)
