"""The decisions of phone-ear, with a clock of our own."""
import importlib.machinery, importlib.util, os
loader = importlib.machinery.SourceFileLoader('ear', os.path.join(os.path.dirname(__file__), '..', 'phone-ear'))
m = importlib.util.module_from_spec(importlib.util.spec_from_loader('ear', loader)); loader.exec_module(m)

class Out:
    def __init__(self): self.did = []; self.at = None
    def dark(self): self.did.append('dark')
    def light(self): self.did.append('light')
    def wake(self, s): self.at = s

def fresh():
    o = Out(); e = m.Ear(o); e.call(True, 0); return o, e

o, e = fresh(); e.proximity(True, 10); assert o.did == [] and abs(o.at - m.NEAR_S) < 1e-6
e.tick(10.5); assert o.did == ['dark']; e.proximity(False, 20); assert o.did == ['dark', 'light']
o, e = fresh(); e.proximity(True, 10); e.proximity(False, 10.2); e.tick(10.5); assert o.did == [], 'a hand that passes by'
o, e = fresh(); e.touch(9.9); e.proximity(True, 10); e.tick(10.5); assert o.did == [], 'just after a touch'
e.tick(10.95); assert o.did == ['dark'], 'but then it does'
o, e = fresh(); e.proximity(True, 10); e.tick(10.5); e.tick(11, lit=True); assert o.did == ['dark'], 'too early to tell'
e.tick(12.5, lit=True); e.tick(14); assert o.did == ['dark', 'light'], 'the power key wins until the ear has been away'
e.proximity(False, 15); e.proximity(True, 16); e.tick(17); assert o.did == ['dark', 'light', 'dark']
o, e = fresh(); e.proximity(True, 10); e.tick(10.5); e.call(False, 12); assert o.did == ['dark', 'light'], 'the call ends or goes to the speaker'
e.proximity(True, 13); e.tick(14); assert o.did == ['dark', 'light'], 'nothing without a call'
print('ok - phone-ear decides when')
