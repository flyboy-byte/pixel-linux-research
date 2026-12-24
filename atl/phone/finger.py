# virtual touchscreen: finger.py x,y[,hold_ms] ...   coordinates in screen pixels (1080x2400)
import fcntl, os, struct, sys, time
f = os.open('/dev/uinput', os.O_WRONLY | os.O_NONBLOCK)
io = lambda n, v: fcntl.ioctl(f, 0x40045500 | n, v)
for t in (0, 1, 3): io(100, t)
io(101, 0x14a)                      # BTN_TOUCH
for a in (0, 1, 0x2f, 0x35, 0x36, 0x39): io(103, a)
io(110, 1)                          # direct input: a touchscreen
mx = [0] * 64
mx[0] = mx[0x35] = 1079; mx[1] = mx[0x36] = 2399; mx[0x2f] = 9; mx[0x39] = 65535
os.write(f, struct.pack('80sHHHHi', b'atl-test-finger', 6, 1, 1, 1, 0) + struct.pack('64i', *mx) + bytes(768))
fcntl.ioctl(f, 0x5501); time.sleep(1.5)
def ev(*l):
    for t, c, v in l + ((0, 0, 0),): os.write(f, struct.pack('llHHi', 0, 0, t, c, v))
for i, a in enumerate(sys.argv[1:]):
    p = [int(v) for v in a.split(',')]; x, y = p[:2]; hold = p[2] if len(p) > 2 else 90
    ev((3, 0x2f, 0), (3, 0x39, i + 1), (3, 0x35, x), (3, 0x36, y), (1, 0x14a, 1), (3, 0, x), (3, 1, y))
    if len(p) > 4:                  # x,y,ms,x2,y2: swipe
        for k in range(1, 21):
            nx, ny = x + (p[3] - x) * k // 20, y + (p[4] - y) * k // 20
            ev((3, 0x35, nx), (3, 0x36, ny), (3, 0, nx), (3, 1, ny)); time.sleep(hold / 20000)
    time.sleep(hold / 1000 if len(p) < 5 else 0.05); ev((3, 0x39, -1), (1, 0x14a, 0)); time.sleep(1)
fcntl.ioctl(f, 0x5502)
