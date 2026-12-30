#!/bin/bash
# Runs reference probe scenarios on the headless Android 35 emulator and/or ATL,
# and prints normalized event-stream diffs.
#
# Usage:
#   ./compare.sh [scenario|all]              # run emulator, stop it, run ATL, print diff
#   ./compare.sh --record [scenario|all]     # run emulator, save expected/<scenario>.txt
#   ./compare.sh --vs-expected [scenario|all]# run ATL, diff against expected/<scenario>.txt
#   ./compare.sh --android-only [scenario|all]
#   ./compare.sh --atl-only [scenario|all]
#
# Env:
#   IMAGE=atl-test-patched     Docker image for ATL (read-only)
#   ATL_ARGS="--sdk-int=29"    Extra flags for android-translation-layer
#   EMU_PORT=5556              Fixed emulator console port (never touches physical devices)
#   EMU_MEM=2048               Emulator RAM cap in MB (shared laptop budget <= 3 GB)
#   OUT_DIR=/path              Keep extracted outputs here (default: temp dir, deleted on exit)
#   KEEP_AVD=1                 Keep temporary AVD directory between runs
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)
SDK=${ANDROID_HOME:-$HOME/Android/Sdk}
EMU_BIN="$SDK/emulator/emulator"
AVD_MGR="$SDK/cmdline-tools/latest/bin/avdmanager"
SYS_IMG="system-images;android-35;default;x86_64"
IMAGE=${IMAGE:-atl-test-patched}
ATL_ARGS=${ATL_ARGS:---sdk-int=29}
EMU_PORT=${EMU_PORT:-5556}
EMU_SERIAL="emulator-$EMU_PORT"
EMU_MEM=${EMU_MEM:-2560}

ALL_SCENARIOS=(lifecycle lifecycle-immediate results savedstate config-default config-handled bgfg-home bgfg-screenoff)

MODE=compare
REQ=()
for arg in "$@"; do
  case "$arg" in
    --record) MODE=record ;;
    --vs-expected) MODE=vs-expected ;;
    --android-only) MODE=android-only ;;
    --atl-only) MODE=atl-only ;;
    -h|--help)
      sed -n '2,20p' "$0"
      exit 0
      ;;
    *) REQ+=("$arg") ;;
  esac
done

if [[ ${#REQ[@]} -eq 0 || "${REQ[0]}" == "all" ]]; then
  SCENARIOS=("${ALL_SCENARIOS[@]}")
else
  SCENARIOS=("${REQ[@]}")
fi

for s in "${SCENARIOS[@]}"; do
  case "$s" in
    lifecycle|lifecycle-immediate|results|savedstate|config-default|config-handled|bgfg-home|bgfg-screenoff) ;;
    *) echo "Unknown scenario: $s (valid: ${ALL_SCENARIOS[*]} all)" >&2; exit 2 ;;
  esac
done

# Ensure APKs are built.
need_build=()
for s in "${SCENARIOS[@]}"; do
  case "$s" in
    lifecycle|lifecycle-immediate) apk="$HERE/lifecycle/out/lifecycle.apk" ; p=lifecycle ;;
    results) apk="$HERE/results/out/results.apk" ; p=results ;;
    savedstate) apk="$HERE/savedstate/out/savedstate.apk" ; p=savedstate ;;
    config-*) apk="$HERE/config/out/config.apk" ; p=config ;;
    bgfg-*) apk="$HERE/bgfg/out/bgfg.apk" ; p=bgfg ;;
  esac
  [[ -f "$apk" ]] || need_build+=("$p")
done
if [[ ${#need_build[@]} -gt 0 ]]; then
  mapfile -t uniq_build < <(printf '%s\n' "${need_build[@]}" | sort -u)
  "$HERE/build.sh" "${uniq_build[@]}"
fi

CLEAN_WORK=0
BASE_TMP=${REF_TMP:-$HOME/.cache/atl-gem}
mkdir -p "$BASE_TMP"
export TMPDIR="$BASE_TMP"
if [[ -n "${OUT_DIR:-}" ]]; then
  WORK=$(realpath -m "$OUT_DIR")
  mkdir -p "$WORK"
else
  WORK=$(mktemp -d -p "$BASE_TMP" run-XXXXXX)
  CLEAN_WORK=1
fi
mkdir -p "$WORK/android" "$WORK/atl" "$HERE/expected"

EMU_PID=""
AVD_DIR=""
cleanup() {
  if [[ -n "$EMU_PID" ]]; then
    stop_emulator || true
  fi
  if [[ -n "$AVD_DIR" && "${KEEP_AVD:-0}" != "1" ]]; then
    rm -rf "$AVD_DIR"
  fi
  if [[ "$CLEAN_WORK" == "1" ]]; then
    rm -rf "$WORK"
  fi
  rmdir "$BASE_TMP" 2>/dev/null || true
}
trap cleanup EXIT

e_adb() {
  # Strictly scoped to our headless emulator serial; never touches physical devices.
  [[ "$EMU_SERIAL" == emulator-* ]] || { echo "refusing non-emulator serial: $EMU_SERIAL" >&2; exit 2; }
  adb -s "$EMU_SERIAL" "$@"
}

start_emulator() {
  if [[ ! -x "$EMU_BIN" ]]; then
    echo "Android emulator not found at $EMU_BIN" >&2
    exit 1
  fi
  if [[ ! -d "$SDK/system-images/android-35/default/x86_64" ]]; then
    echo "android-35 default x86_64 system image not found under $SDK" >&2
    exit 1
  fi

  # Guard: never leave a stale process on our port.
  if adb devices | awk '{print $1}' | grep -qx "$EMU_SERIAL"; then
    echo "Emulator $EMU_SERIAL is already running; reusing it."
    return 0
  fi

  if [[ "${KEEP_AVD:-0}" == "1" && -d "$BASE_TMP/avd/atl-ref-35.avd" ]]; then
    AVD_DIR="$BASE_TMP/avd"
  else
    AVD_DIR=$(mktemp -d -p "$BASE_TMP" avd-XXXXXX)
    echo "==> Creating temporary AVD in $AVD_DIR"
    ANDROID_AVD_HOME="$AVD_DIR" "$AVD_MGR" create avd --force \
      -n atl-ref-35 -k "$SYS_IMG" --device "pixel_6" >/dev/null <<'EOF'
no
EOF
    # Cap RAM/heap and keep disk footprint minimal in config.ini.
    cat >> "$AVD_DIR/atl-ref-35.avd/config.ini" <<EOF
hw.ramSize=${EMU_MEM}
hw.cpu.ncore=2
hw.audioInput=no
hw.audioOutput=no
hw.keyboard=yes
hw.gpu.enabled=yes
hw.gpu.mode=swiftshader_indirect
disk.dataPartition.size=1024M
EOF
  fi

  echo "==> Starting headless Android 35 emulator ($EMU_SERIAL, ${EMU_MEM} MB RAM)"
  TMPDIR="$BASE_TMP" ANDROID_AVD_HOME="$AVD_DIR" "$EMU_BIN" \
    -avd atl-ref-35 \
    -port "$EMU_PORT" \
    -memory "$EMU_MEM" \
    -cores 2 \
    -no-window -no-audio -no-boot-anim -no-snapshot -no-metrics \
    -gpu swiftshader_indirect \
    -wipe-data \
    >"$WORK/emulator.log" 2>&1 &
  EMU_PID=$!

  local i
  for i in $(seq 1 180); do
    if ! kill -0 "$EMU_PID" 2>/dev/null; then
      echo "Emulator exited early; tail of $WORK/emulator.log:" >&2
      tail -n 30 "$WORK/emulator.log" >&2 || true
      exit 1
    fi
    if e_adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' | grep -qx "1"; then
      break
    fi
    sleep 1
  done
  if ! e_adb shell getprop sys.boot_completed 2>/dev/null | tr -d '\r' | grep -qx "1"; then
    echo "Emulator did not finish booting within 180s" >&2
    tail -n 30 "$WORK/emulator.log" >&2 || true
    exit 1
  fi
  # Disable lock screen / stay awake for deterministic scenarios.
  e_adb shell settings put global window_animation_scale 0 >/dev/null 2>&1 || true
  e_adb shell settings put global transition_animation_scale 0 >/dev/null 2>&1 || true
  e_adb shell settings put global animator_duration_scale 0 >/dev/null 2>&1 || true
  e_adb shell wm disable-blur 1 >/dev/null 2>&1 || true
  e_adb shell locksettings set-disabled true >/dev/null 2>&1 || true
  e_adb shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
  e_adb shell wm dismiss-keyguard >/dev/null 2>&1 || true
  e_adb shell settings put system accelerometer_rotation 0 >/dev/null 2>&1 || true
  e_adb shell settings put system user_rotation 0 >/dev/null 2>&1 || true
  e_adb shell wm size reset >/dev/null 2>&1 || true
  # Let first-boot display/configuration changes settle before running probes.
  sleep 6
  echo "==> Emulator booted ($EMU_SERIAL)"
}

stop_emulator() {
  echo "==> Stopping emulator ($EMU_SERIAL)"
  adb -s "$EMU_SERIAL" emu kill >/dev/null 2>&1 || true
  local i
  for i in $(seq 1 30); do
    if [[ -z "$EMU_PID" ]] || ! kill -0 "$EMU_PID" 2>/dev/null; then
      break
    fi
    sleep 1
  done
  if [[ -n "$EMU_PID" ]] && kill -0 "$EMU_PID" 2>/dev/null; then
    kill -9 "$EMU_PID" 2>/dev/null || true
    wait "$EMU_PID" 2>/dev/null || true
  fi
  EMU_PID=""
}

wait_android_line() {
  local pat=$1 max=${2:-15} i
  for i in $(seq 1 "$((max * 2))"); do
    if e_adb logcat -d -v brief -s REFPROBE:I 2>/dev/null | grep -qF -- "$pat"; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}

run_android_scenario() {
  local s=$1 raw="$WORK/android/$s.raw" out="$WORK/android/$s.txt"
  local apk pkg act
  echo "==> [Android] $s"
  if [[ "$s" == config-* ]]; then
    e_adb shell settings put system accelerometer_rotation 0 >/dev/null 2>&1 || true
    e_adb shell settings put system user_rotation 0 >/dev/null 2>&1 || true
    e_adb shell wm size reset >/dev/null 2>&1 || true
    sleep 1.5
  fi
  e_adb shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
  e_adb shell wm dismiss-keyguard >/dev/null 2>&1 || true
  e_adb shell input keyevent KEYCODE_HOME >/dev/null 2>&1 || true
  sleep 1.0

  case "$s" in
    lifecycle|lifecycle-immediate) apk="$HERE/lifecycle/out/lifecycle.apk"; pkg=ref.lifecycle; act=.MainActivity ;;
    results)        apk="$HERE/results/out/results.apk"; pkg=ref.results; act=.MainActivity ;;
    savedstate)     apk="$HERE/savedstate/out/savedstate.apk"; pkg=ref.savedstate; act=.MainActivity ;;
    config-default) apk="$HERE/config/out/config.apk"; pkg=ref.config; act=.DefaultActivity ;;
    config-handled) apk="$HERE/config/out/config.apk"; pkg=ref.config; act=.HandledActivity ;;
    bgfg-*)         apk="$HERE/bgfg/out/bgfg.apk"; pkg=ref.bgfg; act=.MainActivity ;;
  esac

  e_adb install -r -t "$apk" >/dev/null
  e_adb shell am force-stop "$pkg" >/dev/null 2>&1 || true
  e_adb logcat -c >/dev/null 2>&1 || true

  case "$s" in
    lifecycle)
      e_adb shell am start -W -n "$pkg/$act" >/dev/null
      wait_android_line "lifecycle A:onDestroy" 20 || true
      sleep 0.5
      ;;
    lifecycle-immediate)
      e_adb shell am start -W -n "$pkg/$act" --es mode immediate >/dev/null
      wait_android_line "lifecycle-immediate A:onDestroy" 15 || true
      sleep 0.5
      ;;
    results)
      e_adb shell am start -W -n "$pkg/$act" >/dev/null
      wait_android_line "results A:onDestroy" 25 || true
      sleep 0.5
      ;;
    savedstate)
      e_adb shell am start -W -n "$pkg/$act" >/dev/null
      wait_android_line "savedstate S:onDestroy changing=false finishing=true" 15 || true
      sleep 0.5
      ;;
    config-default|config-handled)
      e_adb shell am start -W -n "$pkg/$act" >/dev/null
      sleep 1.2
      # Rotate to landscape
      e_adb shell settings put system user_rotation 1 >/dev/null
      sleep 1.5
      # Resize display while in landscape (width/height change)
      e_adb shell wm size 900x1600 >/dev/null
      sleep 1.5
      # Restore display size and rotate back to portrait
      e_adb shell wm size reset >/dev/null
      sleep 1.5
      e_adb shell settings put system user_rotation 0 >/dev/null
      sleep 1.5
      ;;
    bgfg-home)
      e_adb shell am start -W -n "$pkg/$act" --es scenario bgfg-home >/dev/null
      sleep 1.2
      e_adb shell input keyevent KEYCODE_HOME >/dev/null
      sleep 1.5
      e_adb shell am start -W -n "$pkg/$act" --es scenario bgfg-home >/dev/null
      sleep 1.5
      ;;
    bgfg-screenoff)
      e_adb shell am start -W -n "$pkg/$act" --es scenario bgfg-screenoff >/dev/null
      sleep 1.2
      e_adb shell input keyevent KEYCODE_SLEEP >/dev/null
      sleep 2.0
      e_adb shell input keyevent KEYCODE_WAKEUP >/dev/null
      e_adb shell wm dismiss-keyguard >/dev/null 2>&1 || true
      sleep 1.5
      ;;
  esac

  e_adb logcat -d -v brief -s REFPROBE:I REFINFO:I > "$raw" 2>/dev/null || true
  python3 "$HERE/diff_logs.py" extract-android "$raw" --scenario "$s" > "$out"
  if [[ "$s" == config-* ]]; then
    grep -E "REFINFO" "$raw" | sed 's/^/    info: /' || true
  fi
  e_adb shell am force-stop "$pkg" >/dev/null 2>&1 || true
  if [[ "$s" == config-* ]]; then
    e_adb shell settings put system user_rotation 0 >/dev/null 2>&1 || true
    e_adb shell wm size reset >/dev/null 2>&1 || true
    sleep 1.5
  fi
  if [[ "$s" == bgfg-screenoff ]]; then
    e_adb shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
    e_adb shell wm dismiss-keyguard >/dev/null 2>&1 || true
  fi
  echo "    $(wc -l < "$out") events"
}

run_atl_scenario() {
  local s=$1 d="$WORK/atl/$s" out="$WORK/atl/$s.txt"
  local apk act="" extra_args="" script=""
  echo "==> [ATL] $s"
  rm -rf "$d"
  mkdir -p "$d/data"

  case "$s" in
    lifecycle)      apk="$HERE/lifecycle/out/lifecycle.apk" ;;
    lifecycle-immediate) apk="$HERE/lifecycle/out/lifecycle.apk"; extra_args="-e mode=immediate" ;;
    results)        apk="$HERE/results/out/results.apk" ;;
    savedstate)     apk="$HERE/savedstate/out/savedstate.apk" ;;
    config-default) apk="$HERE/config/out/config.apk"; act="-l ref.config.DefaultActivity" ;;
    config-handled) apk="$HERE/config/out/config.apk"; act="-l ref.config.HandledActivity" ;;
    bgfg-home)      apk="$HERE/bgfg/out/bgfg.apk"; extra_args="-e scenario=bgfg-home" ;;
    bgfg-screenoff) apk="$HERE/bgfg/out/bgfg.apk"; extra_args="-e scenario=bgfg-screenoff" ;;
  esac

  case "$s" in
    lifecycle|lifecycle-immediate|results|savedstate)
      script='
for i in $(seq 1 20); do kill -0 $p 2>/dev/null || break; sleep 1; done
kill -0 $p 2>/dev/null && { kill $p 2>/dev/null; sleep 1; }
'
      ;;
    config-default|config-handled)
      script='
sleep 2
export SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc* | head -1)
{
  echo "--- initial ---"
  swaymsg -t get_outputs | grep -E "current_mode|width|height|power" || true
  swaymsg output HEADLESS-1 resolution 1100x540
  sleep 2
  echo "--- 1100x540 ---"
  swaymsg -t get_tree | grep -E "rect|width|height|app_id" | head -n 12 || true
  swaymsg output HEADLESS-1 resolution 800x450
  sleep 2
  echo "--- 800x450 ---"
  swaymsg -t get_tree | grep -E "rect|width|height|app_id" | head -n 12 || true
  swaymsg output HEADLESS-1 resolution 540x1100
  sleep 2
  echo "--- 540x1100 ---"
  swaymsg -t get_tree | grep -E "rect|width|height|app_id" | head -n 12 || true
} >/out/sway-cmds.log 2>&1 || true
kill $p 2>/dev/null || true
sleep 1
'
      ;;
    bgfg-home)
      script='
sleep 2
export SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc* | head -1)
{
  echo "--- before workspace 2 ---"
  swaymsg -t get_workspaces | grep -E "\"name\"|\"focused\"|\"visible\"" || true
  swaymsg workspace 2
  sleep 2
  echo "--- on workspace 2 ---"
  swaymsg -t get_workspaces | grep -E "\"name\"|\"focused\"|\"visible\"" || true
  swaymsg workspace 1
  sleep 2
  echo "--- back on workspace 1 ---"
  swaymsg -t get_workspaces | grep -E "\"name\"|\"focused\"|\"visible\"" || true
} >/out/sway-cmds.log 2>&1 || true
kill $p 2>/dev/null || true
sleep 1
'
      ;;
    bgfg-screenoff)
      script='
sleep 2
export SWAYSOCK=$(ls $XDG_RUNTIME_DIR/sway-ipc* | head -1)
{
  echo "--- before power off ---"
  swaymsg -t get_outputs | grep -E "\"power\"|\"dpms\"" || true
  swaymsg output HEADLESS-1 power off
  sleep 2
  echo "--- during power off ---"
  swaymsg -t get_outputs | grep -E "\"power\"|\"dpms\"" || true
  swaymsg output HEADLESS-1 power on
  sleep 2
  echo "--- after power on ---"
  swaymsg -t get_outputs | grep -E "\"power\"|\"dpms\"" || true
} >/out/sway-cmds.log 2>&1 || true
kill $p 2>/dev/null || true
sleep 1
'
      ;;
  esac

  local rgid
  rgid=$(stat -c %g /dev/dri/renderD128)
  mkdir -p "$WORK/atl-cache"

  docker run --rm --init --network none --memory 2g --cpus 2 \
    --device /dev/dri --group-add "$rgid" \
    -e XDG_RUNTIME_DIR=/home/b/run \
    -e WLR_BACKENDS=headless \
    -e WLR_LIBINPUT_NO_DEVICES=1 \
    -e ANDROID_APP_DATA_DIR=/out/data \
    -e ATL_ARGS="$ATL_ARGS" \
    -e ATL_ACT="$act" \
    -e ATL_EXTRA="$extra_args" \
    -e ATL_APK_NAME="$s.apk" \
    -e SCENARIO_SCRIPT="$script" \
    -v "$d:/out" \
    -v "$WORK/atl-cache:/home/b/.cache" \
    -v "$apk:/opt/atl/apks/$s.apk:ro" \
    "$IMAGE" \
    bash -c '
mkdir -p -m 700 "$XDG_RUNTIME_DIR"
cat > /tmp/sway.conf <<CFG
output HEADLESS-1 resolution 540x1100
default_border none
CFG
sway -c /tmp/sway.conf >/out/sway.log 2>&1 &
sleep 1.5
export WAYLAND_DISPLAY=$(ls "$XDG_RUNTIME_DIR" | grep -m1 "^wayland-[0-9]*$")
export GDK_BACKEND=wayland
dbus-run-session -- android-translation-layer $ATL_ARGS $ATL_ACT $ATL_EXTRA /opt/atl/apks/$ATL_APK_NAME >/out/log 2>&1 &
p=$!
eval "$SCENARIO_SCRIPT"
wait $p 2>/dev/null || true
' >/dev/null 2>&1 || true

  rm -rf "$d/data"
  python3 "$HERE/diff_logs.py" extract-atl "$d/log" --scenario "$s" > "$out"
  echo "    $(wc -l < "$out") events"
}

# Phase 1: Android emulator (runs and stops completely before any Docker container starts)
if [[ "$MODE" == "compare" || "$MODE" == "record" || "$MODE" == "android-only" ]]; then
  start_emulator
  for s in "${SCENARIOS[@]}"; do
    run_android_scenario "$s"
    if [[ "$MODE" == "record" ]]; then
      cp "$WORK/android/$s.txt" "$HERE/expected/$s.txt"
      echo "    saved expected/$s.txt"
    fi
  done
  stop_emulator
fi

# Phase 2: ATL container (one at a time, after emulator is stopped)
if [[ "$MODE" == "compare" || "$MODE" == "vs-expected" || "$MODE" == "atl-only" ]]; then
  for s in "${SCENARIOS[@]}"; do
    run_atl_scenario "$s"
  done
fi

# Phase 3: Print results / diffs
exit_code=0
for s in "${SCENARIOS[@]}"; do
  case "$MODE" in
    android-only|record)
      echo "--- $s (android) ---"
      cat "$WORK/android/$s.txt"
      ;;
    atl-only)
      echo "--- $s (atl) ---"
      cat "$WORK/atl/$s.txt"
      ;;
    compare)
      python3 "$HERE/diff_logs.py" diff "$WORK/android/$s.txt" "$WORK/atl/$s.txt" \
        --label-a android-35 --label-b atl --title "$s" || exit_code=1
      ;;
    vs-expected)
      if [[ ! -f "$HERE/expected/$s.txt" ]]; then
        echo "MISSING expected/$s.txt"
        exit_code=1
      else
        python3 "$HERE/diff_logs.py" diff "$HERE/expected/$s.txt" "$WORK/atl/$s.txt" \
          --label-a expected --label-b atl --title "$s" || exit_code=1
      fi
      ;;
  esac
done

exit "$exit_code"
