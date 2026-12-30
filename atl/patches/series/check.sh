#!/bin/bash
# Does the series give the code we build? Applies it to a clean checkout of the pinned revisions and compares the trees.
#   check.sh SOURCES   SOURCES holds our android_translation_layer and art_standalone checkouts (../../../../atl-src here)
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd); src=$(cd -- "${1:?folder with the source checkouts}" && pwd); t=$(mktemp -d); trap 'rm -rf "$t"; for r in "$src"/android_translation_layer "$src"/art_standalone; do git -C "$r" worktree prune; done' EXIT
while read -r name series base tree; do
  [[ $name == \#* || -z $series ]] && continue
  git -C "$src/$name" worktree add -q --detach "$t/$name" "$base"
  git -C "$t/$name" -c user.name=check -c user.email=check@invalid am -q "$here/$series"/*.patch
  got=$(git -C "$t/$name" rev-parse 'HEAD^{tree}')
  [[ $got == "$tree" ]] && echo "ok   $name: $(ls "$here/$series" | wc -l) patches on ${base:0:9}" || { echo "bad  $name: tree $got, want $tree"; exit 1; }
done < "$here/SOURCES"
