#!/bin/bash
# On the phone, as root: runs a command inside /home/atl-root. Usage: enter.sh [nspawn options] -- command
# Limits go on the machine scope nspawn makes, not on the service that starts it.
exec systemd-nspawn --property=CPUQuota=${CPU:-400%} --property=MemoryHigh=5G --property=MemoryMax=6G -q -D /home/atl-root --as-pid2 --resolv-conf=copy-host --register=no "${@}"
