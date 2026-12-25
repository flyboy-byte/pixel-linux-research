#!/usr/bin/env python3
"""List the Android methods that apps call and that ATL has, but with nothing in them.

  stubs.py ATL_JAR_DIR app.apk [app2.apk ...]     ATL_JAR_DIR: a folder with ATL's dex jars (see gaps.py)
  MIN=3 stubs.py ...                              only those that this many apps refer to

A missing method (gaps.py) stops the app; an empty one lies to it. "nothing" does nothing, "itself" gives the object back unchanged,
"constant" always gives the same number, truth value or null. Many are right as they are (no telephone, no home screen widgets), and
the methods an app is meant to override (on...) are left out: the list says where to look, not what is broken.
"""
import collections, os, pathlib, struct, sys
import gaps

def bodies(b, d):                       # class -> {method: kind} for the methods with an empty body
    u = lambda off, n=1: struct.unpack_from('<%dI' % n, b, off)
    cn, co = u(0x60, 2); out = {}
    for i in range(cn):
        c, _, _, _, _, _, p, _ = u(co + 32 * i, 8)
        if not p: continue
        n = []; mine = out.setdefault(d.types[c], {})
        for _ in range(4): v, p = gaps.uleb(b, p); n.append(v)
        for k in range(4):
            idx = 0
            for _ in range(n[k]):
                a, p = gaps.uleb(b, p); idx += a; _, p = gaps.uleb(b, p)
                if k < 2: continue
                code, p = gaps.uleb(b, p)
                if not code: continue
                size = u(code + 12)[0]; w = struct.unpack_from('<%dH' % size, b, code + 16); op = w[0] & 255
                wide = {0x12: 1, 0x13: 2, 0x14: 3, 0x15: 2, 0x16: 2, 0x17: 3, 0x18: 5, 0x19: 2}.get(op)      # const...
                if w == (0x0e,): mine[d.methods[idx][1]] = 'nothing'
                elif size == 1 and op == 0x11: mine[d.methods[idx][1]] = 'itself'
                elif wide and size == wide + 1 and w[wide] & 255 in (0x0f, 0x10, 0x11): mine[d.methods[idx][1]] = 'constant'
    return out

def main():
    import zipfile
    have, empty = {}, {}
    for j in sorted(pathlib.Path(sys.argv[1]).glob('*.jar')):
        with zipfile.ZipFile(j) as z:
            for n in sorted(z.namelist()):
                if n.startswith('classes') and n.endswith('.dex'):
                    b = z.read(n); d = gaps.Dex(b)
                    for k, v in d.classes.items(): have.setdefault(k, v)
                    for k, v in bodies(b, d).items(): empty.setdefault(k, v)
    def owner(cls, name):               # the class whose version is used
        c = have.get(cls)
        if not c: return None
        if name in c[1]: return cls
        return next((o for o in (owner(p, name) for p in c[0]) if o), None)
    apps = collections.defaultdict(set)
    for apk in sys.argv[2:]:
        own, meths = set(), set()
        for d in gaps.dexes(apk): own |= d.classes.keys(); meths |= set(d.methods)
        for c, n in meths:
            if c in own or not c.startswith('Landroid/') or n.startswith('<') or n[:2] == 'on' and n[2:3].isupper(): continue
            o = owner(c, n)
            if o and n in empty.get(o, {}): apps[o, n].add(apk)
    for (c, n), a in sorted(apps.items(), key=lambda x: (-len(x[1]), x[0])):
        if len(a) >= int(os.environ.get('MIN', 1)): print(f'{len(a):3} {empty[c][n]:8} {c[1:-1].replace("/", ".")} {n}')

if __name__ == "__main__": main()
