#!/usr/bin/env bash
# Read-only local diagnostics; review output before sharing.
set -u
date -u
uname -srmo
for f in /etc/os-release /proc/device-tree/model /proc/device-tree/compatible /sys/power/state /sys/power/mem_sleep; do
  if [[ -r "$f" ]]; then printf '\n%s\n' "$f"; tr '\000' '\n' < "$f"; fi
done
for p in /sys/class/power_supply/*; do
  for field in type status capacity temp voltage_now current_now; do
    if [[ -r "$p/$field" ]]; then printf '\n%s: ' "$p/$field"; cat "$p/$field"; fi
  done
done
if command -v lsmod >/dev/null; then lsmod; fi
if [[ ${1-} == --kernel-log ]]; then dmesg --color=never; fi
