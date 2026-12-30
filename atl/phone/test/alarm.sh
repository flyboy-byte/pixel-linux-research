#!/bin/bash
# atl-open and atl-alarm with stand-ins for the sandbox and systemd: the right timer, the right command, nothing the app can bend
set -u; here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); mkdir -p "$t/bin" "$t/home" "$t/run"; export t
cat > "$t/bin/bwrap" <<'B'
#!/bin/bash
echo "app ${*: -3}" >> "$t/did"; [ -e /proc/self/fd/8 ] && echo "LEAKED LOCK" >> "$t/did"
d=$HOME/.local/share/atl-apps/clock/data/clock.apk_; mkdir -p "$d"; [ -f "$t/list" ] && cp "$t/list" "$d/atl-alarms"; sleep "${APP_S:-0}"
B
printf '#!/bin/bash\necho "systemd-run $*" >> "$t/did"\n' > "$t/bin/systemd-run"; printf '#!/bin/bash\n' > "$t/bin/systemctl"
printf "#!/bin/sh\nwhile [ \"\$1\" != -- ]; do shift; done; shift; exec \"\$@\"\n" > "$t/bin/atl-wayland-box"
cp "$here/atl-open" "$here/atl-alarm" "$t/bin/"; chmod +x "$t/bin/"*; touch "$t/clock.apk"
export HOME=$t/home PATH=$t/bin:$PATH XDG_RUNTIME_DIR=$t/run WAYLAND_DISPLAY=wayland-0 ATL_SENSORS=0 ATL_PORTAL=0; d=$HOME/.local/share/atl-apps/clock; bad=0
did() { cat "$t/did" 2>/dev/null; : > "$t/did"; }
ok() { if [[ $2 == $3 ]]; then echo "ok   $1"; else echo "bad  $1"; echo "     got  $2"; echo "     want $3"; bad=1; fi; }
now=$(date +%s); at=$((now + 3600)); line="1 0 2 7 (('x', '', '', @a{sv} {}, 'y'), '')"
printf '%s\n' "$((at + 50))000 $line" "${at}000 $line" > "$t/list"
atl-open clock "$t/clock.apk" net; o=$(did)
ok "a timer for the soonest alarm when the app ends" "$o" "app *systemd-run *--unit=atl-alarm-clock --on-calendar=@$at *atl-alarm ring clock"
ok "the app doesn't get the lock" "$o" "app *--sdk-int=29 /opt/atl/apks/clock.apk"$'\n'"systemd-run*"
atl-alarm ring clock; ok "ringing opens it without a window" "$(did)" "app --sdk-int=29 --background /opt/atl/apks/clock.apk*"
ok "and with the network as before" "$(sed -n 2p "$d/launch")" net
printf '%s\n' "$((now + 5))000 $line" > "$t/list"; cp "$t/list" "$d/data/clock.apk_/atl-alarms"; atl-alarm set clock; o=$(did); r=$(stat -c %Y "$d/rang")
ok "not again within a minute" "$o" "*--on-calendar=@$((r + 60)) *"
APP_S=2 atl-open clock "$t/clock.apk" & sleep 0.7; did >/dev/null; atl-alarm ring clock; ok "an open app rings by itself" "$(did)" ""; wait; did >/dev/null
show=$d/data/clock.apk_/atl-show
APP_S=3 atl-open clock "$t/clock.apk" & sleep 0.7; did >/dev/null; { sleep 0.5; [ -e "$show" ] && unlink "$show"; } & atl-open clock "$t/clock.apk"; ok "opened twice: the open one shows itself" "$? $(did)" "0 "; wait; did >/dev/null
APP_S=2 atl-open clock "$t/clock.apk" & sleep 0.7; did >/dev/null; atl-open clock "$t/clock.apk"; o=$(did); ok "opened while the old one is ending: a new start" "$o" "*app *clock.apk*"; ok "and nothing left behind" "$(ls "$show" 2>&1)" "*No such file*"; wait; did >/dev/null
printf '%s\n' "\$(touch $t/owned)000000000000 $line" "@tomorrow;touch$t/owned $line" "-1 $line" "99 $line" > "$d/data/clock.apk_/atl-alarms"; atl-alarm set clock; ok "a list with commands in it gives no timer" "$(did)" ""
ln -sfn /etc/passwd "$d/data/clock.apk_/atl-alarms"; atl-alarm set clock; ok "nor does a link to another file" "$(did)" ""; [ ! -e "$t/owned" ] || { echo "bad  a command ran"; bad=1; }
atl-alarm ring '../clock' 2>/dev/null; atl-alarm set '-x' 2>/dev/null; ok "a name that is no app is refused" "$(did)" ""
unlink "$d/data/clock.apk_/atl-alarms"; cp "$t/list" "$d/data/clock.apk_/atl-alarms"; atl-alarm all; ok "all apps after logging in" "$(did)" "systemd-run *ring clock"
touch "$d/no-alarms"; atl-alarm set clock; ok "switched off for one app" "$(did)" ""
exit $bad
