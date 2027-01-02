#!/usr/bin/env python3
"""What AHL holds in memory, measured the same way every time. As root on the phone, with no Android app's window open and
AHL settled (90 s after the last one closed):   ssh root@phone python3 - [--stop] < scripts/ahl-mem.py
PSS counts shared pages once, split between their users; private is what only that process holds. --stop also stops AHL
and says how much MemAvailable came back, which is what the phone really gets."""
import os, re, collections, subprocess, sys, time


def available():
    return int(re.search(r"MemAvailable:\s+(\d+)", open("/proc/meminfo").read()).group(1)) // 1024


def rd(p):
    try: return open(p,'rb').read().decode('utf-8','replace')
    except OSError: return ''
procs = {}
for d in os.listdir('/proc'):
    if d.isdigit():
        st = rd(f'/proc/{d}/status')
        if not st or re.search(r'^Uid:\s+0\s', st, re.M): pass
        procs[int(d)] = (int(re.search(r'^PPid:\s+(\d+)', st, re.M).group(1)) if 'PPid' in st else 0, rd(f'/proc/{d}/cmdline').split('\0'), st)
def ahl(p):
    while p > 1 and p in procs:
        c = ' '.join(procs[p][1])
        if 'ahl' in c.lower() and ('ahl-aarch64' in c or '/app/ahl' in c or 'ahl.AppImage' in c or c.startswith('ahl ')): return True
        p = procs[p][0]
    return False
g = collections.defaultdict(lambda: [0, 0, 0, 0])
for p, (pp, cmd, st) in procs.items():
    if not ahl(p): continue
    name = os.path.basename(cmd[0].split(' ')[0]) if cmd and cmd[0] else re.search(r'^Name:\s+(\S+)', st, re.M).group(1)
    r = rd(f'/proc/{p}/smaps_rollup')
    f = lambda k: int(m.group(1)) if (m := re.search(rf'^{k}:\s+(\d+)', r, re.M)) else 0
    w = 0
    for t in os.listdir(f'/proc/{p}/task') if os.path.isdir(f'/proc/{p}/task') else []:
        w += sum(int(x) for x in re.findall(r'ctxt_switches:\s+(\d+)', rd(f'/proc/{p}/task/{t}/status')))
    x = g[name]; x[0] += 1; x[1] += f('Pss'); x[2] += f('Private_Clean') + f('Private_Dirty'); x[3] += w
print(f'{"name":28}  n  pss_MB  private_MB')
for n, x in sorted(g.items(), key=lambda i: -i[1][1]): print(f'{n[:28]:28} {x[0]:2} {x[1]/1024:7.1f} {x[2]/1024:7.1f}')
print('total', sum(x[0] for x in g.values()), round(sum(x[1] for x in g.values())/1024), round(sum(x[2] for x in g.values())/1024))
print('MemAvailable', available(), 'MB')
if '--stop' in sys.argv:
    before = available()
    subprocess.run(['sudo', '-u', 'logan', 'XDG_RUNTIME_DIR=/run/user/1000', '/home/logan/Applications/ahl-aarch64.AppImage', 'stop'], timeout=90)
    time.sleep(30)
    print('stopping gave back', available() - before, 'MB')
