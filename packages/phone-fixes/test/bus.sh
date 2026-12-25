#!/bin/bash
# phone-ear against stand-ins for the call bridge and the sensor, with hyprctl written down instead of run
set -u; here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; export t here
printf '#!/bin/sh\necho "$*" >>"$t/did"; echo ok\n' > "$t/hyprctl"; chmod +x "$t/hyprctl"; PATH=$t:$PATH
cat > "$t/stand-in.py" <<'P'
import sys
from gi.repository import Gio, GLib
C, CP, S, SP = 'org.mobian_project.CallAudio', '/org/mobian_project/CallAudio', 'net.hadess.SensorProxy', '/net/hadess/SensorProxy'
val = {'AudioMode': ('u', 0), 'SpeakerState': ('u', 0), 'ProximityNear': ('b', False)}
def node(i, methods, props): return Gio.DBusNodeInfo.new_for_xml(f'<node><interface name="{i}">' + ''.join(f'<method name="{m}"/>' for m in methods) + ''.join(f'<property name="{p}" type="{val[p][0]}" access="read"/>' for p in props) + '</interface></node>').interfaces[0]
bus = Gio.bus_get_sync(Gio.BusType.SESSION)
def called(c, s, p, i, m, a, inv): print(m, flush=True); inv.return_value(None)
get = lambda c, s, p, i, k: GLib.Variant(*val[k])
bus.register_object_with_closures2(CP, node(C, [], ['AudioMode', 'SpeakerState']), called, get, None)
bus.register_object_with_closures2(SP, node(S, ['ClaimProximity', 'ReleaseProximity'], ['ProximityNear']), called, get, None)
def change(k, v):
    val[k] = (val[k][0], v); i, p = (S, SP) if k == 'ProximityNear' else (C, CP)
    bus.emit_signal(None, p, 'org.freedesktop.DBus.Properties', 'PropertiesChanged', GLib.Variant('(sa{sv}as)', (i, {k: GLib.Variant(*val[k])}, [])))
for ms, k, v in ((800, 'ProximityNear', True), (900, 'ProximityNear', False), (1000, 'AudioMode', 1), (1300, 'ProximityNear', True), (2200, 'ProximityNear', False),
                 (2600, 'ProximityNear', True), (3400, 'SpeakerState', 1), (3800, 'AudioMode', 0)): GLib.timeout_add(ms, lambda k=k, v=v: change(k, v) and False)
for n in (C, S): Gio.bus_own_name_on_connection(bus, n, 0, None, None)
GLib.timeout_add(4300, lambda: sys.exit(0)); GLib.MainLoop().run()
P
dbus-run-session -- bash -c 'PHONE_EAR_TEST_BUS=1 "$here/phone-ear" >"$t/log" 2>&1 & p=$!; sleep 0.3; python3 "$t/stand-in.py" >"$t/sensor"; kill $p' 2>/dev/null
grep -q 'Traceback' "$t/log" && { cat "$t/log"; exit 1; }
want='screen off touch off touch on screen on screen off touch off touch on screen on'
got=$(sed -E 's/.*action = "(on|off)".*/screen \1/; s/.*enabled = false.*/touch off/; s/.*enabled = true.*/touch on/' "$t/did" | xargs)
[ "$got" = "$want" ] || { echo "got:  $got"; echo "want: $want"; cat "$t/log"; exit 1; }
[ "$(xargs <"$t/sensor")" = "ClaimProximity ReleaseProximity" ] || { echo "the sensor was asked: $(xargs <"$t/sensor")"; exit 1; }
echo "ok - phone-ear over D-Bus: only in a call on the earpiece, dark and light twice, the sensor claimed once and let go"
