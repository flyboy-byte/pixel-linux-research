#!/bin/bash
# One command from a clean checkout to ATL packages. Needs only Docker and the network.
#   build.sh OUT [CACHE]     OUT gets the packages and logs; CACHE (default OUT/cache) keeps downloads for the next run
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd); . "$here/PINS"
mkdir -p "${1:?folder for the packages}"; out=$(cd "$1" && pwd); cache=${2:-$out/cache}; mkdir -p "$cache"; cache=$(cd "$cache" && pwd)
exec docker run --rm --init --cpus "${CPUS:-6}" --memory "${MEMORY:-8g}" -e JOBS="${CPUS:-6}" \
  -v "$here/..:/atl:ro" -v "$out:/out" -v "$cache:/cache" "$BASE_IMAGE" /atl/from-source/inside.sh
