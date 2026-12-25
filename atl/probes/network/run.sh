#!/bin/bash
# run.sh OUTDIR route: the container's own default route is taken away after 7 s of the app and given back 5 s later
# run.sh OUTDIR pull: the same with its whole network interface. Goes unnoticed (2026-12-25): GLib's plain monitor hears only of routes;
#   on a desktop the portal reports it instead
# run.sh OUTDIR switch: against ../../fake-phone.py, which goes from Wi-Fi to mobile data, offline and back to Wi-Fi
set -u
cd "$(dirname "$0")/../.."; export out=$1; mkdir -p "$out"; a=probes/network/out/network.apk
if [ "$2" != switch ]; then
  NET=bridge SECS=22 ./test-apks.sh "$out" $a & t=$!
  for _ in $(seq 100); do tr -d "\0" 2>/dev/null < "$out/network/log" | grep -qa "PROBE.*start" && break; sleep 0.1; done
  c=; for i in $(docker ps -q); do docker inspect -f '{{range .Mounts}}{{.Source}} {{end}}' "$i" | grep -qF "$(realpath "$out")/network " && c=$i; done
  [ -n "$c" ] || { echo "the app's container was not found"; exit 1; }; sleep 7
  if [ "$2" = pull ]; then docker network disconnect bridge "$c"; sleep 5; docker network connect bridge "$c"; wait $t; else
  net() { docker run --rm --user 0 --cap-add NET_ADMIN --network "container:$c" atl-dev ip route "$@"; }
  gw=$(net show default | awk '{print $3}'); net del default; sleep 5; net add default via "$gw"; wait $t; fi
else
  export a; dbus-run-session --config-file=fake-bus.conf -- bash -c './fake-phone.py --network 8 & p=$!; sleep 1; s=${DBUS_SESSION_BUS_ADDRESS#unix:path=}
    MONITOR=portal ONEBUS=1 SYSBUS=${s%%,*} SECS=22 ./test-apks.sh "$out" $a; kill $p'
fi
tr -d '\0' < "$out/network/log" | grep -a "PROBE" | sed 's/.*): //'
