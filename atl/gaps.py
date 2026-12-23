#!/usr/bin/env python3
"""List the Android classes, methods and fields an app refers to that ATL does not have.

  gaps.py ATL_JAR_DIR app.apk [app2.apk ...]     ATL_JAR_DIR: a folder with ATL's dex jars (api-impl, core-*)
  API=29 gaps.py ...                             only what already existed in that Android version

ATL tells an app it runs on the app's own minSdkVersion, so with API=<minSdk> the list is what can really be hit.
Versions come from the SDK's api-versions.xml (ANDROID_HOME or ~/Android/Sdk); names not in it are kept out with API set.

A gap only matters when the app reaches that code, and apps often guard newer calls by Android version.
"""
import collections, os, pathlib, struct, sys, zipfile
import xml.etree.ElementTree as ET

def uleb(b, p):
    r = s = 0
    while True:
        c = b[p]; p += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, p

class Dex:
    def __init__(self, b):
        u = lambda off, n=1: struct.unpack_from('<%dI' % n, b, off)
        sn, so, tn, to, pn, po, fn, fo, mn, mo, cn, co = u(0x38, 12)
        stro = u(so, sn)
        def string(i):
            _, p = uleb(b, stro[i]); return b[p:b.index(b'\0', p)].decode('utf-8', 'replace')
        self.types = [string(i) for i in u(to, tn)] if tn else []
        protos = []
        for i in range(pn):
            _, r, a = u(po + 12 * i, 3)
            n = u(a)[0] if a else 0
            args = struct.unpack_from('<%dH' % n, b, a + 4) if n else ()
            protos.append('(' + ''.join(self.types[x] for x in args) + ')' + self.types[r])
        self.fields = [(self.types[c], string(n)) for c, _, n in (struct.unpack_from('<HHI', b, fo + 8 * i) for i in range(fn))]
        self.methods = [(self.types[c], string(n) + protos[p]) for c, p, n in (struct.unpack_from('<HHI', b, mo + 8 * i) for i in range(mn))]
        self.classes = {}
        for i in range(cn):
            c, _, sup, ifs, _, _, data, _ = u(co + 32 * i, 8)
            parents = [self.types[sup]] if sup != 0xffffffff else []
            if ifs: parents += [self.types[x] for x in struct.unpack_from('<%dH' % u(ifs)[0], b, ifs + 4)]
            ms, fs = set(), set()
            if data:
                p = data; n = []
                for _ in range(4): v, p = uleb(b, p); n.append(v)
                for k in range(4):
                    idx = 0
                    for _ in range(n[k]):
                        d, p = uleb(b, p); idx += d; _, p = uleb(b, p)
                        if k < 2: fs.add(self.fields[idx][1])
                        else: _, p = uleb(b, p); ms.add(self.methods[idx][1])
            self.classes[self.types[c]] = (parents, ms, fs)

def dexes(path):
    with zipfile.ZipFile(path) as z:
        for n in sorted(z.namelist()):
            if n.startswith('classes') and n.endswith('.dex'): yield Dex(z.read(n))

def since():                            # class -> (version, {member: version}, parents)
    sdk = pathlib.Path(os.environ.get('ANDROID_HOME', pathlib.Path.home() / 'Android/Sdk'))
    f = sorted(sdk.glob('platforms/*/data/api-versions.xml'))[-1]
    v = lambda e, d: int(e.get('since', str(d)).split('.')[0])
    out = {}
    for c in ET.parse(f).getroot().iter('class'):
        s = v(c, 1)
        out['L' + c.get('name') + ';'] = (s, {m.get('name'): v(m, s) for m in c if m.tag in ('method', 'field')},
                                          ['L' + m.get('name') + ';' for m in c if m.tag in ('extends', 'implements')])
    return out

def main():
    have = {}
    api = int(os.environ.get('API', 0)); vers = since() if api else {}
    def old(cls, name=None):            # did it exist in Android version `api`?
        if not api: return True
        c = vers.get(cls)
        if not c or c[0] > api: return False
        if name is None: return True
        n = name if name in c[1] else name.split(')')[0] + ')V' if name.startswith('<init>') else name
        if n in c[1]: return c[1][n] <= api
        return any(old(p, name) for p in c[2])
    for j in sorted(pathlib.Path(sys.argv[1]).glob('*.jar')):
        for d in dexes(j):
            for k, v in d.classes.items(): have.setdefault(k, v)
    def find(cls, name, kind):          # True, False, or None when a parent is unknown
        c = have.get(cls)
        if not c: return None
        if name in c[kind]: return True
        r = [find(p, name, kind) for p in c[0]]
        return True if True in r else None if None in r else False
    for apk in sys.argv[2:]:
        own, types, meths, flds = set(), set(), set(), set()
        for d in dexes(apk):
            own |= d.classes.keys(); types |= set(d.types); meths |= set(d.methods); flds |= set(d.fields)
        sysc = lambda t: t.startswith(('Landroid/', 'Ljava/', 'Ljavax/', 'Ldalvik/', 'Llibcore/')) and t not in own
        gone = sorted(t for t in types if sysc(t) and t not in have and old(t))
        out = collections.defaultdict(list)
        for refs, kind in ((meths, 1), (flds, 2)):
            for c, n in refs:
                if sysc(c) and c in have and find(c, n, kind) is False and old(c, n): out[c].append(n)
        print(f'# {pathlib.Path(apk).name}: {len(gone)} classes missing, {sum(map(len, out.values()))} members missing in {len(out)} classes')
        for t in gone: print('class ', t[1:-1].replace('/', '.'))
        for c in sorted(out):
            for n in sorted(out[c]): print('member', c[1:-1].replace('/', '.'), n)

if __name__ == "__main__": main()
