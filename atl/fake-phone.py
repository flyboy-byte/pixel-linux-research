#!/usr/bin/env python3
"""A stand-in phone for the tests: UPower and the sensor proxy, on the bus in DBUS_SESSION_BUS_ADDRESS.

  fake-phone.py [--charger SECONDS] [--no-sensors] [--network SECONDS]
It lies still on its back at 57 %, unplugged; the charger goes in after so many seconds. --network: a portal
that reports Wi-Fi, and after so many seconds mobile data, 4 s later nothing, 4 s later Wi-Fi again. An accelerometer, light and proximity;
no gyroscope. Vibration (feedbackd) and notifications are written to stdout; one titled "tap me" is tapped, "press me" gets its first button pressed. Streams as Omamobile's omamobile-sensors describes them (org.omamobile.SensorProxy.Accel1).
"""
import argparse, socket, struct, time
from gi.repository import Gio, GLib
P = '/org/freedesktop/UPower'; N = 'org.freedesktop.UPower'
state = {P: {'OnBattery': ('b', True)}}
common = {'Type': ('u', 2), 'PowerSupply': ('b', True), 'IsPresent': ('b', True), 'Percentage': ('d', 57.0), 'State': ('u', 2), 'Energy': ('d', 11.0), 'EnergyRate': ('d', 2.0), 'TimeToFull': ('x', 0)}
state[P + '/devices/DisplayDevice'] = {**common, 'Temperature': ('d', 0.0), 'Voltage': ('d', 0.0)}
state[P + '/devices/mouse'] = {**common, 'PowerSupply': ('b', False), 'Percentage': ('d', 3.0), 'Temperature': ('d', 1.0), 'Voltage': ('d', 1.0)}
state[P + '/devices/battery'] = {**common, 'Temperature': ('d', 31.4), 'Voltage': ('d', 4.0)}
def xml(path):
    dev = path != P
    props = ''.join(f'<property name="{k}" type="{t}" access="read"/>' for k, (t, _) in state[path].items())
    return f'<node><interface name="{N}{".Device" if dev else ""}">{"" if dev else "<method name=%sEnumerateDevices%s><arg type=%sao%s direction=%sout%s/></method>" % (("\"",) * 6)}{props}</interface></node>'
args = argparse.ArgumentParser(); args.add_argument('--charger', type=int); args.add_argument('--no-sensors', action='store_true'); args.add_argument('--network', type=int); args = args.parse_args()

def on_bus(bus, name):
    for path in state:
        bus.register_object_with_closures2(path, Gio.DBusNodeInfo.new_for_xml(xml(path)).interfaces[0],
            lambda c, s, p, i, m, a, inv: inv.return_value(GLib.Variant('(ao)', ([P + '/devices/mouse', P + '/devices/battery'],))),
            lambda c, s, p, i, prop: GLib.Variant(*state[p][prop]), None)
    def change(path, **new):
        state[path].update(new)
        bus.emit_signal(None, path, 'org.freedesktop.DBus.Properties', 'PropertiesChanged',
            GLib.Variant('(sa{sv}as)', (N + ('' if path == P else '.Device'), {k: GLib.Variant(*v) for k, v in new.items()}, [])))
    def plug():
        change(P, OnBattery=('b', False)); change(P + '/devices/DisplayDevice', State=('u', 1), Percentage=('d', 58.0))
    if args.charger: GLib.timeout_add_seconds(args.charger, plug)

SP = '/net/hadess/SensorProxy'; SN = 'net.hadess.SensorProxy'; AC = 'org.omamobile.SensorProxy.Accel1'
METHODS = ''.join(f'<method name="{m}{k}"/>' for m in ('Claim', 'Release') for k in ('Accelerometer', 'Light', 'Proximity'))
SENSORS = {'HasAccelerometer': ('b', True), 'AccelerometerOrientation': ('s', 'normal'), 'HasAmbientLight': ('b', True), 'LightLevelUnit': ('s', 'lux'),
           'LightLevel': ('d', 120.0), 'HasProximity': ('b', True), 'ProximityNear': ('b', False)}
STREAM = {'HasAccelerometer': ('b', True), 'MinRate': ('u', 15), 'MaxRate': ('u', 480), 'RecordSize': ('u', 24), 'TimestampClock': ('s', 'monotonic')}
CLAIM = '<method name="ClaimAccelerometer"><arg name="r" type="u" direction="in"/><arg name="s" type="h" direction="out"/><arg name="a" type="u" direction="out"/></method><method name="ReleaseAccelerometer"/>'
clients = {} # sender -> its timer
def stop(sender):
    if sender in clients: GLib.source_remove(clients.pop(sender))
def claim(sender, rate):
    ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET); ours.setblocking(False)
    run = next((15 << i for i in range(6) if 15 << i >= rate), 480); at = {'t': time.monotonic_ns(), 'n': 0}; stop(sender)
    def tick():
        while at['t'] <= time.monotonic_ns():
            try: ours.send(struct.pack('<QfffI', at['t'], 0.05, -0.05, 9.8, at['n']))
            except BlockingIOError: pass
            except OSError: clients.pop(sender, None); ours.close(); return False
            at['t'] += 10**9 // run; at['n'] += 1
        return True
    clients[sender] = GLib.timeout_add(8, tick)
    return theirs, run
def sensors(bus, name):
    def node(iface, methods, props): return Gio.DBusNodeInfo.new_for_xml(f'<node><interface name="{iface}">{methods}' + ''.join(f'<property name="{k}" type="{t}" access="read"/>' for k, (t, _) in props.items()) + '</interface></node>').interfaces[0]
    def on_stream(c, sender, p, i, method, a, inv):
        if method.startswith('Release'): stop(sender); return inv.return_value(None)
        theirs, run = claim(sender, a.unpack()[0])
        inv.return_value_with_unix_fd_list(GLib.Variant('(hu)', (0, run)), Gio.UnixFDList.new_from_array([theirs.detach()]))
    bus.register_object_with_closures2(SP, node(SN, METHODS, SENSORS), lambda c, s, p, i, m, a, inv: inv.return_value(None), lambda c, s, p, i, k: GLib.Variant(*SENSORS[k]), None)
    bus.register_object_with_closures2(SP + '/Accelerometer', node(AC, CLAIM, STREAM), on_stream, lambda c, s, p, i, k: GLib.Variant(*STREAM[k]), None)
if not args.no_sensors: Gio.bus_own_name(Gio.BusType.SESSION, SN, Gio.BusNameOwnerFlags.NONE, sensors, None, None)
def network(bus, name):
    NM = 'org.freedesktop.portal.NetworkMonitor'; now = {'available': True, 'metered': False, 'connectivity': 4}
    status = lambda: {'available': GLib.Variant('b', now['available']), 'metered': GLib.Variant('b', now['metered']), 'connectivity': GLib.Variant('u', now['connectivity'])}
    replies = {'GetStatus': lambda: GLib.Variant('(a{sv})', (status(),)), 'GetAvailable': lambda: GLib.Variant('(b)', (now['available'],)), 'GetMetered': lambda: GLib.Variant('(b)', (now['metered'],)), 'GetConnectivity': lambda: GLib.Variant('(u)', (now['connectivity'],))}
    kinds = {'GetStatus': 'a{sv}', 'GetAvailable': 'b', 'GetMetered': 'b', 'GetConnectivity': 'u'}
    x = '<node><interface name="%s">%s<signal name="changed"/><property name="version" type="u" access="read"/></interface></node>' % (NM, ''.join(f'<method name="{m}"><arg type="{k}" direction="out"/></method>' for m, k in kinds.items()))
    bus.register_object_with_closures2('/org/freedesktop/portal/desktop', Gio.DBusNodeInfo.new_for_xml(x).interfaces[0], lambda c, s, p, i, m, a, inv: inv.return_value(replies[m]()), lambda *a: GLib.Variant('u', 3), None)
    def change(**new): now.update(new); bus.emit_signal(None, '/org/freedesktop/portal/desktop', NM, 'changed', None)
    for at, new in ((0, dict(metered=True)), (4, dict(available=False, metered=False, connectivity=1)), (8, dict(available=True, connectivity=4))):
        GLib.timeout_add_seconds(args.network + at, lambda new=new: change(**new) and False)
if args.network: Gio.bus_own_name(Gio.BusType.SESSION, 'org.freedesktop.portal.Desktop', Gio.BusNameOwnerFlags.NONE, network, None, None)
def feedback(bus, name):
    def on_call(c, sender, p, i, method, a, inv):
        app, steps = a.unpack(); print(f'{time.monotonic():.2f} vibrate {app} ' + (' '.join(f'{s:.2f}x{ms}ms' for s, ms in steps) or 'stop'), flush=True)
        inv.return_value(GLib.Variant('(b)', (True,)))
    bus.register_object_with_closures2('/org/sigxcpu/Feedback', Gio.DBusNodeInfo.new_for_xml('<node><interface name="org.sigxcpu.Feedback.Haptic"><method name="Vibrate"><arg type="s" direction="in"/><arg type="a(du)" direction="in"/><arg type="b" direction="out"/></method></interface></node>').interfaces[0], on_call, None, None)
def notifications(bus, name):
    NN = 'org.freedesktop.Notifications'; last = [0]
    def on_call(c, sender, p, i, method, a, inv):
        if method == 'GetCapabilities': return inv.return_value(GLib.Variant('(as)', (['actions', 'body'],)))
        if method == 'GetServerInformation': return inv.return_value(GLib.Variant('(ssss)', ('fake-phone', 'test', '1', '1.2')))
        if method == 'CloseNotification':
            print('notification closed', a.unpack()[0], flush=True); inv.return_value(None)
            return bus.emit_signal(sender, p, NN, 'NotificationClosed', GLib.Variant('(uu)', (a.unpack()[0], 3)))
        app, old, icon, title, body, actions, hints, time = a.unpack(); n = old or last[0] + 1; last[0] = max(n, last[0])
        picture = next((f' picture {v[0]}x{v[1]}' for k, v in hints.items() if k in ('image-data', 'image_data', 'icon_data')), ' picture' if hints.get('image-path') else '')
        print(f'notification {n}{" again" if old else ""}: {title!r} {body!r} urgency {hints.get("urgency")} actions {actions[1::2]}{picture}', flush=True)
        inv.return_value(GLib.Variant('(u)', (n,)))
        for word, key in (('tap me', 'default'), ('press me', None)): # what a user does a second later
            if word in title: GLib.timeout_add(1000, lambda key=key: bus.emit_signal(sender, p, NN, 'ActionInvoked', GLib.Variant('(us)', (n, key or [k for k in actions[::2] if k != 'default'][0]))) and False)
    s = lambda *names: ''.join(f'<arg type="{t}" direction="{d}"/>' for d, t in names)
    x = f'<node><interface name="{NN}"><method name="Notify">' + s(*(('in', t) for t in ('s', 'u', 's', 's', 's', 'as', 'a{sv}', 'i')), ('out', 'u')) + '</method><method name="CloseNotification">' + s(('in', 'u')) + '</method><method name="GetCapabilities">' + s(('out', 'as')) + '</method><method name="GetServerInformation">' + s(*[('out', 's')] * 4) + '</method></interface></node>'
    bus.register_object_with_closures2('/org/freedesktop/Notifications', Gio.DBusNodeInfo.new_for_xml(x).interfaces[0], on_call, None, None)
Gio.bus_own_name(Gio.BusType.SESSION, 'org.freedesktop.Notifications', Gio.BusNameOwnerFlags.NONE, notifications, None, None)
Gio.bus_own_name(Gio.BusType.SESSION, 'org.sigxcpu.Feedback', Gio.BusNameOwnerFlags.NONE, feedback, None, None)
Gio.bus_own_name(Gio.BusType.SESSION, N, Gio.BusNameOwnerFlags.NONE, on_bus, None, None)
GLib.MainLoop().run()
