#!/bin/bash
# run.sh OUTDIR: what the probe asks of a stand-in for the phone's vibration service (../../fake-phone.py)
set -eu
cd "$(dirname "$0")/../.."; export out=$1; mkdir -p "$out"
dbus-run-session --config-file=fake-bus.conf -- bash -c './fake-phone.py >"$out/asked" & a=$!; sleep 1; s=${DBUS_SESSION_BUS_ADDRESS#unix:path=}; ONEBUS=1 SYSBUS=${s%%,*} SECS=8 ./test-apks.sh "$out" probes/vibration/out/vibration.apk; kill $a'
cat "$out/asked"; tr -d '\0' < "$out/vibration/log" | grep -a PROBE
