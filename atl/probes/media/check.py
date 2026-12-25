#!/usr/bin/env python3
"""check.py sound.wav: what was heard, as stretches of one pitch, against what the probe should have played"""
import struct, sys, numpy as np
raw = open(sys.argv[1], 'rb').read(); ch, rate = struct.unpack('<HI', raw[22:28]) # the recorder is killed, so the lengths in the header are empty
raw = raw[raw.index(b'data') + 8:]; s = np.frombuffer(raw[:len(raw) // (2 * ch) * 2 * ch], '<i2').reshape(-1, ch).mean(1) / 32768; n = rate // 50; heard = []
for i in range(0, len(s) - n, n):
    part = s[i:i + n]; loud = float(np.sqrt((part ** 2).mean())); f = np.fft.rfft(part * np.hanning(n), 8 * n)
    pitch = int(round(np.abs(f).argmax() * rate / (8 * n) / 100) * 100) if loud > 0.003 else 0
    if heard and heard[-1][0] == pitch: heard[-1][1] += 0.02; heard[-1][2].append(loud)
    else: heard.append([pitch, 0.02, [loud]])
heard = [(p, round(d, 2), round(float(np.median(l)), 3)) for p, d, l in heard if d > 0.03]
print('heard (Hz, s, loudness):', *heard)
bad = 0
def check(ok, what):
    global bad; bad |= not ok; print('ok  ' if ok else 'bad ', what)
def find(pitch, more=lambda l: True): return [h for h in heard if h[0] == pitch and more(h[2])]
near = lambda a, b, by: abs(a - b) <= by
a = find(300); check(len(a) == 1 and near(a[0][1], 1, 0.06), 'the short sound whole, once')
full, soft = find(800, lambda l: l > 0.15), find(800, lambda l: l < 0.15)
if not (a and full and soft and find(2000)): print('bad  something was never heard'); sys.exit(1)
check(bool(full) and near(sum(h[1] for h in full), 0.5, 0.2), 'after going to 2 s the pitch of the third second')
check(bool(soft) and near(soft[0][2] / full[0][2], 0.25, 0.04), 'after the pause a quarter as loud')
check(bool(full and soft) and near(full[0][1] + soft[0][1], 1, 0.13), 'nothing lost or twice around the pause') # the virtual card swallows up to two of its 60 ms blocks
check(bool(find(1000)), 'then the fourth second'); check(not find(400) and not find(600), 'and nothing of the first two')
b = find(2000); check(len(b) == 1 and near(b[0][1], 1.5, 0.2), 'the loop without gaps')
check(bool(b and a) and near(b[0][2] / a[0][2], 0.5, 0.05), "at half the app's volume")
sys.exit(bad)
