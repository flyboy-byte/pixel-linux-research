#!/bin/bash
# Shared container settings. The image runs as b (1000). ART requires executable cache mappings.
runtime_args=(
  --pull never --read-only --user 1000:1000
  --cap-drop ALL --security-opt no-new-privileges --pids-limit 512
  --tmpfs /tmp:rw,nosuid,nodev,mode=1777,size=256m
  --tmpfs /home/b:rw,exec,nosuid,nodev,uid=1000,gid=1000,mode=700,size=512m
  --device /dev/dri/renderD128 --group-add "$(stat -c %g /dev/dri/renderD128)"
)
runtime_args+=(--cpus 3)

# Only this sample ships its rose drawable exclusively in drawable-v24.
# Keep developer overrides explicit. Never infer a system-wide SDK from one APK.
apk_profile() {
  case "$1" in
    2bbdec43f1c3d8208a07d6f7c770c6019f9e84f3d3c23a01b45c4b5ce59ec9d8) echo --sdk-int=24 ;;
  esac
}
