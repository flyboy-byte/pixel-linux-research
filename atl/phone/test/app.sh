#!/bin/bash
# atl-app on this computer, in a throwaway folder: app.sh APP.apk (one with this processor's code or none, and internet)
set -u; apk=$(realpath "$1") || exit 1; cd "$(dirname "$0")/.." || exit 1; t=$(mktemp -d); export XDG_DATA_HOME=$t; bad=0; me=$PWD/atl-app
ok() { if eval "$2"; then echo "ok   $1"; else echo "bad  $1"; bad=1; fi; }
eval "$("$me" show "$apk" | sed -n 's/^package=/p=/p')"; d=$t/atl-apps/$p; e=$t/applications/$p.desktop
"$me" install "$apk" >/dev/null; mkdir -p "$d/data"; echo keep > "$d/data/file"
ok "installed: file, entry, icon" '[ -s $d/$p.apk ] && [ -s $e ] && [ -s $t/icons/hicolor/scalable/apps/$p.svg ]'
ok "the entry is valid" 'desktop-file-validate $e'
ok "internet when the app asks for it" 'grep -q "^Exec=.* net$" $e'
"$me" install "$apk" --no-net >/dev/null; ok "installed again: data stays, internet off" '[ -s $d/data/file ] && ! grep -q " net$" $e'
"$me" install "$apk" >/dev/null; ok "an update keeps internet off" '! grep -q " net$" $e'
"$me" install "$apk" --net >/dev/null; ok "until --net says otherwise" 'grep -q " net$" $e'; "$me" install "$apk" --no-net >/dev/null
cp "$apk" "$t/changed.apk"; printf 'xxxx' | dd of="$t/changed.apk" bs=1 seek=5000 conv=notrunc status=none
ok "a changed file is refused" '"$me" install $t/changed.apk 2>&1 | grep -q "signature does not hold" && cmp -s $d/$p.apk $apk'
rm "$t/changed.apk"
: > "$d/signer"; ok "a damaged signer record lets nothing in" '! "$me" install $apk >/dev/null 2>&1'
rm "$d/signer"; ok "a missing one is read from the installed file" '"$me" install $apk >/dev/null 2>&1 && [ -s $d/signer ]'
printf '%064d\n' 0 > "$d/signer"; ok "another signer is refused" '"$me" install $apk 2>&1 | grep -q "another key" && [ -s $d/data/file ]'; rm "$d/signer"
ok "listed" '"$me" list | grep -q "^$p"'
exec 7>>"$d/lock"; flock -n 7; "$me" remove "$p" 2>/dev/null; ok "not removed while open" '[ -s $e ]'
"$me" install "$apk" 2>/dev/null >&2; ok "nor updated" '! grep -q " net$" $e'; exec 7>&-
"$me" remove "$p" --keep-data >/dev/null; ok "removed, data kept" '[ -s $d/data/file ] && [ ! -e $e ] && [ ! -e $d/$p.apk ]'
"$me" install "$apk" >/dev/null; "$me" remove "$p" >/dev/null; ok "removed whole" '[ -z "$(find $t -type f ! -name "*.cache")" ]'
printf '[Desktop Entry]\nType=Application\nName=Other\nExec=true\n' > "$e"; "$me" install "$apk" 2>/dev/null; "$me" remove "$p" 2>/dev/null; ok "another program's entry is left alone" 'grep -q Name=Other $e'; rm "$e"
mkdir -p "$t/outside"; echo x > "$t/outside/f"
for n in ../../outside .. "" "a b" com.not.there; do "$me" remove "$n" 2>/dev/null && bad=1; done; ok "names that are no installed app are refused" '[ -s $t/outside/f ]'
head -c 3000 "$apk" > "$t/cut.apk"; ok "a broken file is refused in words" '"$me" install $t/cut.apk 2>&1 | grep -q "^atl-app: "'
rm -r -- "$t"; exit $bad
