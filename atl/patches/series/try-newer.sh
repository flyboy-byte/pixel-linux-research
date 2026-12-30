#!/bin/bash
# Which of our patches still apply on another ATL revision? Works in a temporary checkout; touches nothing else.
#   try-newer.sh SOURCES [REV]     REV defaults to origin/master (fetch it first). Lists the patches that no longer apply,
#                                  each tried on top of those that did; nothing is built.
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd); src=$(cd -- "${1:?folder with the source checkouts}" && pwd)/android_translation_layer
rev=${2:-origin/master}; t=$(mktemp -d); trap 'rm -rf "$t"; git -C "$src" worktree prune' EXIT
git -C "$src" worktree add -q --detach "$t/atl" "$rev"
ok=0 bad=0
for p in "$here"/atl/*.patch; do
  if git -C "$t/atl" -c user.name=check -c user.email=check@invalid am -q -3 "$p" >/dev/null 2>&1; then ok=$((ok + 1))
  else bad=$((bad + 1)); echo "no longer applies: ${p##*/}"; git -C "$t/atl" am --abort; fi
done
echo "on $(git -C "$src" log -1 --format='%h %cs' "$rev"): $ok apply, $bad don't"
[ $bad = 0 ]
