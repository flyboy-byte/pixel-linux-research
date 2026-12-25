#!/bin/bash
# On the phone, as root: opens each app that passes (docs/ATL-APPS.md), takes a picture, counts crashes, closes it.
#   apps-check.sh [NAME...]     none = all of them. NAME is the data folder in ~/.local/share/atl-apps. Pictures and logs: /tmp/atl-check. Look at the pictures: a window that opens can still be blank.
# Needs a person to be logged in, the screen on and unlocked, and the APKs as APKS/<package>.apk.
set -u
APKS=${APKS:-/home/logan/atl-bench/panel} U=${U:-logan} out=/tmp/atl-check; H=$(getent passwd "$U" | cut -d: -f6); R=/run/user/$(id -u "$U")
as() { runuser -u "$U" -- env HOME="$H" XDG_RUNTIME_DIR="$R" WAYLAND_DISPLAY="$(basename "$(ls "$R"/wayland-[0-9] | head -1)")" HYPRLAND_INSTANCE_SIGNATURE="$(ls -t "$R/hypr" | head -1)" DBUS_SESSION_BUS_ADDRESS="unix:path=$R/bus" "$@" </dev/null; }
install -d -o "$U" "$out"; bad=0
list="notes=org.fossify.notes calendar=org.fossify.calendar clock=org.fossify.clock filemanager=org.fossify.filemanager habits=org.isoron.uhabits sudoku=org.secuso.privacyfriendlysudoku
 tasks=org.tasks markor=net.gsantner.markor anki=com.ichi2.anki jellyfin=org.jellyfin.mobile nextcloud=com.nextcloud.client"
for e in $list; do
  name=${e%%=*} pkg=${e#*=}; [ $# = 0 ] || [[ " $* " == *" $name "* ]] || continue
  case $name in jellyfin|nextcloud) net=net;; *) net=;; esac
  as setsid -f /usr/local/bin/atl-open "$name" "$APKS/$pkg.apk" $net > "$out/$pkg.log" 2>&1
  up=0; for i in $(seq 80); do as hyprctl clients | grep -q "class: $pkg" && { up=1; break; }; sleep 0.5; done
  sleep 3; as grim -s 0.3 -t jpeg "$out/$pkg.jpg"
  as hyprctl clients | grep -q "class: $pkg" || up=0 # gone again: it crashed
  n=$(tr -d '\0' < "$out/$pkg.log" | grep -acE 'FATAL EXCEPTION|Fatal signal|Runtime aborting|JNI DETECTED ERROR')
  if [ $up = 1 ] && [ "$n" = 0 ]; then echo "open  $pkg ($name) after $((i/2)) s"; else echo "FAIL  $pkg ($name): window $up, crashes $n"; bad=1; fi
  as hyprctl dispatch "hl.dsp.window.close({ window = \"class:$pkg\" })" >/dev/null
  for _ in $(seq 20); do as hyprctl clients | grep -q "class: $pkg" || break; sleep 0.2; done
done
exit $bad
