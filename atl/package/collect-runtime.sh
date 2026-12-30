#!/bin/bash
# On the phone, as root: gathers ATL's own files (the pieces Arch doesn't have, with our build on top) into one folder, as a package
# would install them. Everything else comes from the phone's own system.   collect-runtime.sh OUT [ROOT] [BENCH]
# EXTRA="webkitgtk-6.0 …": also packages the phone lacks but its repos have, to try it without installing them
set -euo pipefail
out=$1 root=${2:-/home/atl-app-root} # BENCH="" for a root that was built from source: nothing to put on top
inst=${3-/home/logan/atl-bench}; inst=${inst:+$inst/atl-src/build/inst}
[ ! -e "$out" ] || { echo "$out exists already" >&2; exit 1; }
[ -z "$inst" ] || [ -d "$inst/usr" ]; mkdir -p "$out"
for p in android_translation_layer-git art_standalone-git bionic_translation-git libopensles-standalone wolfssl-jni vixl ${EXTRA:-}; do
  pacman -r "$root" -Qlq "$p" 2>/dev/null | grep -v '/$'
done | sed "s#^$root##; s#^/##" | grep -vE '^usr/(include|share/doc|lib/pkgconfig)/|\.a$' | sort -u > "$out.list"
rsync -a --chown=root:root --files-from="$out.list" "$root/" "$out/"; rm "$out.list"
[ -z "$inst" ] || cp -a --no-preserve=ownership --remove-destination "$inst/usr/." "$out/usr/"; chown -R root:root "$out"
# what would replace a file the system has (not asked inside the root it was built in)
cd "$out"; [ "$root" = / ] || find . -type f -o -type l | sed 's#^\.##' | while read -r f; do [ ! -e "$f" ] || echo "already on the system: $f $(pacman -Qoq "$f" 2>/dev/null || true)"; done
mkdir -p usr/share/atl; printf 'pcm.!default { type pulse }\nctl.!default { type pulse }\n' > usr/share/atl/asound.conf
du -sh "$out"
