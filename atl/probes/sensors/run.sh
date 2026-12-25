#!/bin/bash
# The probe on this computer, on a bus of its own: run.sh OUTDIR [SENSOR_PROXY.py|none]
#   default: against ../../fake-phone.py, a phone lying still, whose charger goes in halfway.
#   SENSOR_PROXY.py: packages/omamobile-sensors/lib/sensor_proxy.py of Omamobile in its test mode, for the real protocol; its made-up
#   readings aren't gravity, so that one check fails. none: a computer with neither service
set -eu
here=$(cd "$(dirname "$0")" && pwd); export out=$1 proxy=${2:-} here; cd "$here/../.."
[ "$proxy" = none ] && { SECS=12 ./test-apks.sh "$out" probes/sensors/out/sensors.apk; exit; }
mkdir -p "$out"; proxy=${proxy:+$(realpath "$proxy")}
dbus-run-session --config-file=fake-bus.conf -- bash -c '
  ./fake-phone.py --charger 11 ${proxy:+--no-sensors} & a=$!; b=; [ -z "$proxy" ] || { python3 "$proxy" --backend test --session 2>"$out/proxy.log" & b=$!; }
  sleep 1; s=${DBUS_SESSION_BUS_ADDRESS#unix:path=}
  SYSBUS=${s%%,*} SECS=14 ./test-apks.sh "$out" probes/sensors/out/sensors.apk; kill $a $b'
