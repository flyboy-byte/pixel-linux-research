#!/bin/bash
# On the phone, as root: builds the ARM packages from pinned sources in a root of its own under /home/atl-fresh.
# The installed ATL and the older build root are not touched.   on-phone.sh [ATL_DIR]   (ATL_DIR: a copy of atl/)
set -euo pipefail
atl=$(cd "${1:-$(dirname "$0")/..}" && pwd); base=/home/atl-fresh; mkdir -p $base/out $base/cache
[ -x $base/root/usr/bin/makepkg ] || R=$base/root "$atl/phone/mkroot.sh"
exec systemd-inhibit --what=sleep:idle --who=atl-build --why="ATL build" systemd-nspawn --property=AllowedCPUs=4-7 --property=MemoryHigh=5G --property=MemoryMax=6G \
  -q -D $base/root --as-pid2 --resolv-conf=copy-host --register=no --bind-ro="$atl:/atl" --bind=$base/out:/out --bind=$base/cache:/cache --setenv=JOBS=4 /atl/from-source/inside.sh
