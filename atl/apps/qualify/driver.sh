#!/bin/bash
# Writes a copy of atl/test-apks.sh with two more TAPS actions:
#   a:NAME,,S  wait S s, then keep a picture and the visible texts as a-NAME.png / a-NAME.labels (only while the app runs);
#              a-NAME.dead marks one taken after ATL had already aborted (the last frame stays up)
#   2:X:Y,,S     double tap
#   g:PX,,S    narrow the app window by PX (sway gap on the right), and keep the window tree as tree-PX.json
# HOMEKEEP=1 keeps the container's ~/Documents in the data folder, and VMOUSE=FILE uses that virtual mouse
# (qualify.py builds one that also holds: m:X:Y:MS,,S is a long press).
set -eu
src=$(dirname "$(realpath "$0")")/../../test-apks.sh; dst=$1
add='2:*) x=${x#2:}; printf "%s\n%s\n" "${x//:/ }" "${x//:/ }" >\&3;; a:*) sleep ${w:-2}; w=0; kill -0 $p 2>/dev/null \&\& { grim /out/a-${x#a:}.png; cp /out/labels /out/a-${x#a:}.labels 2>/dev/null; grep -qaE "JNI DETECTED|Runtime aborting|Fatal signal" /out/log \&\& touch /out/a-${x#a:}.dead; };; g:*) export SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc* | head -1); swaymsg gaps right all set ${x#g:} >>/out/width.log 2>\&1; sleep 1; swaymsg -t get_tree -r >/out/tree-${x#g:}.json;; '
sed -e "s| d:\*) touch /out/labels.dump;;| ${add//|/\\|}d:*) touch /out/labels.dump;;|" \
    -e 's|mkdir -p "$d/data"; rm |mkdir -p "$d/data" ${HOMEKEEP:+"$d/data/documents"}; rm |' \
    -e 's|-v "\$d:/out" |-v "$d:/out" ${HOMEKEEP:+-v "$d/data/documents:/home/b/Documents"} ${VMOUSE:+-v "$VMOUSE:/usr/bin/vmouse:ro"} |' "$src" > "$dst"
grep -q 'a:\*) sleep' "$dst" && grep -q HOMEKEEP "$dst" || { echo "test-apks.sh changed; driver.sh needs updating" >&2; exit 1; }
chmod +x "$dst"
