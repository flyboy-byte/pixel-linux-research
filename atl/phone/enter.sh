#!/bin/bash
# On the phone, as root: runs a command inside /home/atl-root. Usage: enter.sh [nspawn options] -- command
# Limits go on the machine scope nspawn makes, not on the service that starts it.
# Cores, not a CPU quota: the phone's kernel is built without CFS_BANDWIDTH, so a quota is silently ignored.
exec systemd-nspawn --property=AllowedCPUs=${CPU:-4-7} --property=MemoryHigh=5G --property=MemoryMax=6G -q -D /home/atl-root --as-pid2 --resolv-conf=copy-host --register=no "${@}"
