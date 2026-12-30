#!/bin/bash
# One line that says what a test result is about. Put it at the top of every report.   stamp.sh [IMAGE]
# Set ATL_ARGS as the run did: anything that turns Android's checks off is named.
here=$(cd -- "$(dirname -- "$0")" && pwd); img=${1:-atl-test-patched}
rev=$(git -C "$here" rev-parse --short HEAD 2>/dev/null || echo unknown)$([ -z "$(git -C "$here" status --porcelain -- . 2>/dev/null)" ] || echo +changes)
series=$(awk '$1=="android_translation_layer"{print substr($4,1,9)}' "$here/patches/series/SOURCES")
id=$(docker image inspect -f '{{.Id}}' "$img" 2>/dev/null | cut -c8-19)
arch=$(docker image inspect -f '{{.Architecture}}' "$img" 2>/dev/null)
case ${ATL_ARGS:-} in *Xverify:none*) x='EXPERIMENTAL(verify off)';; *) x=checks-on;; esac
echo "atl=$rev series-tree=$series image=$img@${id:-none} arch=${arch:-?} where=container $x date=$(date +%F)"
