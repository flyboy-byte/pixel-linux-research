#!/bin/bash
# Runs atl/reference probe scenarios on AHL (headless Sway + isolated HOME/XDG_RUNTIME_DIR)
# and diffs each normalized event stream against expected/*.txt (Android 35).
#
# Usage:
#   AHL_BIN=/path/to/AppRun ./on-ahl.sh [OPTIONS] [scenario|config-all|all]
#
# Options:
#   --driver sway|android    Drive config/bgfg transitions via headless Sway (default)
#                            or via AHL's Android shell (cmd window/settings/input)
#   --size WxH               Pass --size WxH when starting each probe package
#   --sway-res WxH           Initial headless Sway resolution (default: 1080x2400)
#   --sway-scale S           Initial headless Sway scale (default: 2.5)
#   --keep-work              Keep AHL_WORK directory on exit
#   --out-dir DIR            Save per-scenario raw logs, event streams, and diffs in DIR
#
# Env:
#   AHL_BIN                  Path to AHL AppRun / binary (or `ahl` on PATH)
#   AHL_WORK                 Isolated work root (must keep $AHL_WORK/home/.local/share/ahl <= 78 bytes)
#   REF_TMP                  Parent dir when creating a temp AHL_WORK (default: $HOME/.cache/ahl-conf)
set -euo pipefail

HERE=$(cd "$(dirname "$0")" && pwd)

CONFIG_SCENARIOS=(
  config-default
  config-flag-orientation
  config-flag-screensize
  config-flag-smallest
  config-flag-orient-size
  config-flag-orient-size-smallest
  config-flag-screenlayout
  config-handled
  config-density
  config-density-handled
  config-fragments
  config-dialogs
  config-alertdialog
)

ALL_SCENARIOS=(
  lifecycle
  lifecycle-immediate
  results
  savedstate
  "${CONFIG_SCENARIOS[@]}"
  bgfg-home
  bgfg-screenoff
)

DRIVER=sway
START_SIZE=""
SWAY_RES="1080x2400"
SWAY_SCALE="2.5"
SWAY_LAND_RES="2400x1080"
SWAY_SMALL_RES="1450x850"
SWAY_ALT_SCALE="2.0"
KEEP_WORK=0
OUT_DIR=${OUT_DIR:-}
REQ=()

while [[ $# -gt 0 ]]; do
  case "$1" in
    --driver) shift; DRIVER=${1:?--driver requires sway or android} ;;
    --size) shift; START_SIZE=${1:?--size requires WxH} ;;
    --sway-res) shift; SWAY_RES=${1:?--sway-res requires WxH} ;;
    --sway-scale) shift; SWAY_SCALE=${1:?--sway-scale requires S} ;;
    --keep-work) KEEP_WORK=1 ;;
    --out-dir) shift; OUT_DIR=${1:?--out-dir requires DIR} ;;
    -h|--help) sed -n '2,23p' "$0"; exit 0 ;;
    *) REQ+=("$1") ;;
  esac
  shift
done

[[ "$DRIVER" == "sway" || "$DRIVER" == "android" ]] || { echo "Invalid --driver: $DRIVER" >&2; exit 2; }

AHL_BIN=${AHL_BIN:-$(command -v ahl || true)}
[[ -n "$AHL_BIN" && -x "$AHL_BIN" ]] || { echo "AHL_BIN not set or not executable (set AHL_BIN=/path/to/AppRun)" >&2; exit 2; }
command -v sway >/dev/null || { echo "sway not found" >&2; exit 2; }
command -v swaymsg >/dev/null || { echo "swaymsg not found" >&2; exit 2; }
command -v dbus-run-session >/dev/null || { echo "dbus-run-session not found" >&2; exit 2; }
command -v python3 >/dev/null || { echo "python3 not found" >&2; exit 2; }

if [[ ${#REQ[@]} -eq 0 || "${REQ[0]}" == "all" ]]; then
  SCENARIOS=("${ALL_SCENARIOS[@]}")
elif [[ "${REQ[0]}" == "config-all" ]]; then
  SCENARIOS=("${CONFIG_SCENARIOS[@]}")
else
  SCENARIOS=("${REQ[@]}")
fi

is_valid_scenario() {
  local want=$1 x
  for x in "${ALL_SCENARIOS[@]}"; do
    [[ "$x" == "$want" ]] && return 0
  done
  return 1
}
for s in "${SCENARIOS[@]}"; do
  is_valid_scenario "$s" || { echo "Unknown scenario: $s" >&2; exit 2; }
done

scenario_meta() {
  local s=$1
  case "$s" in
    lifecycle)           echo "15|A:onDestroy changing=false finishing=true" ;;
    lifecycle-immediate) echo "12|A:onDestroy changing=false finishing=true" ;;
    results)             echo "40|A:onDestroy" ;;
    savedstate)          echo "12|S:onDestroy changing=false finishing=true" ;;
    config-*)            echo "5|:END" ;;
    bgfg-home)           echo "8|B:onResume interactive=true" ;;
    bgfg-screenoff)      echo "8|B:broadcast SCREEN_ON interactive=true" ;;
  esac
}

config_activity() {
  case "$1" in
    config-default)                   echo ".DefaultActivity" ;;
    config-flag-orientation)          echo ".FlagOrientationActivity" ;;
    config-flag-screensize)           echo ".FlagScreenSizeActivity" ;;
    config-flag-smallest)             echo ".FlagSmallestActivity" ;;
    config-flag-orient-size)          echo ".FlagOrientSizeActivity" ;;
    config-flag-orient-size-smallest) echo ".FlagOrientSizeSmallestActivity" ;;
    config-flag-screenlayout)         echo ".FlagScreenLayoutActivity" ;;
    config-handled)                   echo ".HandledActivity" ;;
    config-density)                   echo ".DensityDefaultActivity" ;;
    config-density-handled)           echo ".DensityHandledActivity" ;;
    config-fragments)                 echo ".FragmentsActivity" ;;
    config-dialogs)                   echo ".DialogsActivity" ;;
    config-alertdialog)               echo ".AlertDialogActivity" ;;
  esac
}

# Build missing APKs if needed.
need_build=()
for s in "${SCENARIOS[@]}"; do
  case "$s" in
    lifecycle|lifecycle-immediate) apk="$HERE/lifecycle/out/lifecycle.apk"; p=lifecycle ;;
    results)        apk="$HERE/results/out/results.apk"; p=results ;;
    savedstate)     apk="$HERE/savedstate/out/savedstate.apk"; p=savedstate ;;
    config-*)       apk="$HERE/config/out/config.apk"; p=config ;;
    bgfg-*)         apk="$HERE/bgfg/out/bgfg.apk"; p=bgfg ;;
  esac
  [[ -f "$apk" ]] || need_build+=("$p")
done
if [[ ${#need_build[@]} -gt 0 ]]; then
  mapfile -t uniq_build < <(printf '%s\n' "${need_build[@]}" | sort -u)
  "$HERE/build.sh" "${uniq_build[@]}"
fi

CREATED_WORK=0
if [[ -n "${AHL_WORK:-}" ]]; then
  WORK=$(realpath -m "$AHL_WORK")
  mkdir -p "$WORK"
else
  BASE_TMP=${REF_TMP:-$HOME/.cache/ahl-conf}
  mkdir -p "$BASE_TMP"
  WORK=$(mktemp -d -p "$BASE_TMP" ahl-XXXXXX)
  CREATED_WORK=1
fi

HOME_DIR="$WORK/home"
RUN_DIR="$WORK/run"
AHL_DATA="$HOME_DIR/.local/share/ahl"
AHL_LOG="$AHL_DATA/log"
mkdir -p "$HOME_DIR" "$RUN_DIR"
chmod 700 "$RUN_DIR"

if [[ ${#AHL_DATA} -gt 78 ]]; then
  echo "AHL data path too long (${#AHL_DATA} > 78 bytes): $AHL_DATA" >&2
  echo "Set AHL_WORK to a shorter directory." >&2
  exit 2
fi

if [[ -n "$OUT_DIR" ]]; then
  OUT=$(realpath -m "$OUT_DIR")
  mkdir -p "$OUT"
  CLEAN_OUT=0
else
  OUT=$(mktemp -d -p "$WORK" out-XXXXXX)
  CLEAN_OUT=1
fi

cat > "$WORK/sway.conf" <<CFG
output HEADLESS-1 resolution $SWAY_RES scale $SWAY_SCALE
default_border none
xwayland disable
workspace_layout tabbed
CFG

SWAY_PID=""
WD=""
SS=""
cleanup() {
  if [[ -n "$WD" ]]; then
    dbus-run-session -- env -i PATH=/usr/bin HOME="$HOME_DIR" XDG_RUNTIME_DIR="$RUN_DIR" \
      WAYLAND_DISPLAY="$WD" XDG_CURRENT_DESKTOP=sway AHL_SPLASH=0 \
      "$AHL_BIN" stop >/dev/null 2>&1 || true
  fi
  if [[ -n "$SWAY_PID" ]]; then
    kill "$SWAY_PID" 2>/dev/null || true
    wait "$SWAY_PID" 2>/dev/null || true
  fi
  if [[ "$CLEAN_OUT" == "1" && -d "$OUT" ]]; then
    rm -rf "$OUT"
  fi
  if [[ "$CREATED_WORK" == "1" && "$KEEP_WORK" == "0" ]]; then
    rm -rf "$WORK"
  fi
}
trap cleanup EXIT

WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
  env -i PATH=/usr/bin HOME="$HOME_DIR" XDG_RUNTIME_DIR="$RUN_DIR" \
  WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 \
  sway -c "$WORK/sway.conf" >"$WORK/sway.log" 2>&1 &
SWAY_PID=$!

for i in $(seq 1 50); do
  WD=$(ls "$RUN_DIR" 2>/dev/null | grep -m1 '^wayland-[0-9]*$' || true)
  SS=$(ls "$RUN_DIR"/sway-ipc.* 2>/dev/null | head -1 || true)
  if [[ -n "$WD" && -n "$SS" ]]; then break; fi
  sleep 0.2
done
[[ -n "$WD" && -n "$SS" ]] || { echo "sway failed to start; see $WORK/sway.log" >&2; exit 1; }

# Run all requested scenarios inside one isolated dbus-run-session + AHL broker.
export HERE AHL_BIN HOME_DIR RUN_DIR WD SS AHL_LOG OUT DRIVER START_SIZE
export SWAY_RES SWAY_SCALE SWAY_LAND_RES SWAY_SMALL_RES SWAY_ALT_SCALE
export SCENARIO_LIST="${SCENARIOS[*]}"

dbus-run-session -- env -i \
  PATH=/usr/bin \
  HOME="$HOME_DIR" \
  XDG_RUNTIME_DIR="$RUN_DIR" \
  WAYLAND_DISPLAY="$WD" \
  SWAYSOCK="$SS" \
  XDG_CURRENT_DESKTOP=sway \
  AHL_SPLASH=0 \
  HERE="$HERE" \
  AHL_BIN="$AHL_BIN" \
  AHL_LOG="$AHL_LOG" \
  OUT="$OUT" \
  DRIVER="$DRIVER" \
  START_SIZE="$START_SIZE" \
  SWAY_RES="$SWAY_RES" \
  SWAY_SCALE="$SWAY_SCALE" \
  SWAY_LAND_RES="$SWAY_LAND_RES" \
  SWAY_SMALL_RES="$SWAY_SMALL_RES" \
  SWAY_ALT_SCALE="$SWAY_ALT_SCALE" \
  SCENARIO_LIST="$SCENARIO_LIST" \
  bash -c '
set -euo pipefail

ahl() { "$AHL_BIN" "$@"; }

config_activity() {
  case "$1" in
    config-default)                   echo ".DefaultActivity" ;;
    config-flag-orientation)          echo ".FlagOrientationActivity" ;;
    config-flag-screensize)           echo ".FlagScreenSizeActivity" ;;
    config-flag-smallest)             echo ".FlagSmallestActivity" ;;
    config-flag-orient-size)          echo ".FlagOrientSizeActivity" ;;
    config-flag-orient-size-smallest) echo ".FlagOrientSizeSmallestActivity" ;;
    config-flag-screenlayout)         echo ".FlagScreenLayoutActivity" ;;
    config-handled)                   echo ".HandledActivity" ;;
    config-density)                   echo ".DensityDefaultActivity" ;;
    config-density-handled)           echo ".DensityHandledActivity" ;;
    config-fragments)                 echo ".FragmentsActivity" ;;
    config-dialogs)                   echo ".DialogsActivity" ;;
    config-alertdialog)               echo ".AlertDialogActivity" ;;
  esac
}

log_offset() {
  local f="$1"
  if [[ -f "$f" ]]; then stat -c %s "$f"; else echo 0; fi
}

slice_log() {
  local f="$1" off="$2" dst="$3"
  if [[ -f "$f" ]]; then
    tail -c "+$((off + 1))" "$f" > "$dst"
  else
    : > "$dst"
  fi
}

wait_log_line() {
  local f="$1" off="$2" pat="$3" max="${4:-15}" i
  for i in $(seq 1 "$((max * 2))"); do
    if [[ -f "$f" ]] && tail -c "+$((off + 1))" "$f" 2>/dev/null | grep -aqF -- "$pat"; then
      return 0
    fi
    sleep 0.5
  done
  return 1
}

reset_state() {
  swaymsg workspace 1 >/dev/null 2>&1 || true
  swaymsg output HEADLESS-1 power on >/dev/null 2>&1 || true
  swaymsg output HEADLESS-1 resolution "$SWAY_RES" scale "$SWAY_SCALE" >/dev/null 2>&1 || true
  ahl shell cmd settings put system accelerometer_rotation 0 >/dev/null 2>&1 || true
  ahl shell cmd settings put system user_rotation 0 >/dev/null 2>&1 || true
  ahl shell cmd window size reset >/dev/null 2>&1 || true
  ahl shell cmd window density reset >/dev/null 2>&1 || true
  ahl shell input keyevent KEYCODE_WAKEUP >/dev/null 2>&1 || true
  ahl shell cmd window dismiss-keyguard >/dev/null 2>&1 || true
}

start_pkg() {
  local pkg="$1"; shift
  local args=()
  [[ -n "$START_SIZE" ]] && args+=(--size "$START_SIZE")
  ahl "${args[@]}" "$pkg" -- "$@" >/dev/null
}

echo "==> AHL version: $(ahl --version)"
ahl boot
ahl config logs verbose
echo "==> Display: $(ahl shell dumpsys window displays | grep -m1 "init=" | xargs)"

read -r -a SCENARIOS <<< "$SCENARIO_LIST"

# Install required probe APKs once.
declare -A INSTALLED=()
for s in "${SCENARIOS[@]}"; do
  case "$s" in
    lifecycle|lifecycle-immediate) apk="$HERE/lifecycle/out/lifecycle.apk"; pkg=ref.lifecycle ;;
    results)        apk="$HERE/results/out/results.apk"; pkg=ref.results ;;
    savedstate)     apk="$HERE/savedstate/out/savedstate.apk"; pkg=ref.savedstate ;;
    config-*)       apk="$HERE/config/out/config.apk"; pkg=ref.config ;;
    bgfg-*)         apk="$HERE/bgfg/out/bgfg.apk"; pkg=ref.bgfg ;;
  esac
  if [[ -z "${INSTALLED[$pkg]:-}" ]]; then
    echo "==> Installing $pkg"
    ahl install "$apk" >/dev/null
    INSTALLED[$pkg]=1
  fi
done

for s in "${SCENARIOS[@]}"; do
  case "$s" in
    lifecycle|lifecycle-immediate) pkg=ref.lifecycle; act=.MainActivity ;;
    results)        pkg=ref.results; act=.MainActivity ;;
    savedstate)     pkg=ref.savedstate; act=.MainActivity ;;
    config-*)       pkg=ref.config; act=$(config_activity "$s") ;;
    bgfg-*)         pkg=ref.bgfg; act=.MainActivity ;;
  esac
  logf="$AHL_LOG/$pkg.log"
  raw="$OUT/$s.raw"
  txt="$OUT/$s.txt"

  echo "==> [AHL:$DRIVER] $s"
  ahl shell cmd activity force-stop "$pkg" >/dev/null 2>&1 || true
  if [[ "$s" == config-* || "$s" == bgfg-* ]]; then
    reset_state
    sleep 1.0
  else
    sleep 0.3
  fi
  off=$(log_offset "$logf")

  case "$s" in
    lifecycle)
      start_pkg "$pkg" -n "$pkg/$act"
      wait_log_line "$logf" "$off" "lifecycle A:onDestroy" 20 || true
      sleep 1.0
      ;;
    lifecycle-immediate)
      start_pkg "$pkg" -n "$pkg/$act" --es mode immediate
      wait_log_line "$logf" "$off" "lifecycle-immediate A:onDestroy" 15 || true
      sleep 1.0
      ;;
    results)
      start_pkg "$pkg" -n "$pkg/$act"
      wait_log_line "$logf" "$off" "results A:onDestroy" 25 || true
      sleep 1.0
      ;;
    savedstate)
      start_pkg "$pkg" -n "$pkg/$act"
      wait_log_line "$logf" "$off" "savedstate S:onDestroy changing=false finishing=true" 15 || true
      sleep 1.0
      ;;
    config-density|config-density-handled)
      start_pkg "$pkg" -n "$pkg/$act"
      sleep 1.5
      if [[ "$DRIVER" == "sway" ]]; then
        swaymsg output HEADLESS-1 scale "$SWAY_ALT_SCALE" >/dev/null
        sleep 2.0
        swaymsg output HEADLESS-1 scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
      else
        ahl shell cmd window density 320 >/dev/null
        sleep 1.5
        ahl shell cmd window density reset >/dev/null
        sleep 1.5
      fi
      ahl shell cmd activity broadcast -a ref.config.ACTION_FINISH >/dev/null
      wait_log_line "$logf" "$off" ":END" 10 || true
      sleep 0.5
      ;;
    config-fragments|config-dialogs|config-alertdialog)
      start_pkg "$pkg" -n "$pkg/$act"
      sleep 1.5
      if [[ "$DRIVER" == "sway" ]]; then
        swaymsg output HEADLESS-1 resolution "$SWAY_LAND_RES" scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
        swaymsg output HEADLESS-1 resolution "$SWAY_RES" scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
      else
        ahl shell cmd settings put system user_rotation 1 >/dev/null
        sleep 1.5
        ahl shell cmd settings put system user_rotation 0 >/dev/null
        sleep 1.5
      fi
      ahl shell cmd activity broadcast -a ref.config.ACTION_FINISH >/dev/null
      wait_log_line "$logf" "$off" ":END" 10 || true
      sleep 0.5
      ;;
    config-*)
      start_pkg "$pkg" -n "$pkg/$act"
      sleep 1.5
      if [[ "$DRIVER" == "sway" ]]; then
        swaymsg output HEADLESS-1 resolution "$SWAY_LAND_RES" scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
        swaymsg output HEADLESS-1 resolution "$SWAY_SMALL_RES" scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
        swaymsg output HEADLESS-1 resolution "$SWAY_LAND_RES" scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
        swaymsg output HEADLESS-1 resolution "$SWAY_RES" scale "$SWAY_SCALE" >/dev/null
        sleep 2.0
      else
        ahl shell cmd settings put system user_rotation 1 >/dev/null
        sleep 1.5
        ahl shell cmd window size 900x1600 >/dev/null
        sleep 1.5
        ahl shell cmd window size reset >/dev/null
        sleep 1.5
        ahl shell cmd settings put system user_rotation 0 >/dev/null
        sleep 1.5
      fi
      ahl shell cmd activity broadcast -a ref.config.ACTION_FINISH >/dev/null
      wait_log_line "$logf" "$off" ":END" 10 || true
      sleep 0.5
      ;;
    bgfg-home)
      start_pkg "$pkg" -n "$pkg/$act" --es scenario bgfg-home
      sleep 1.5
      if [[ "$DRIVER" == "sway" ]]; then
        swaymsg workspace 2 >/dev/null
        sleep 2.0
        swaymsg workspace 1 >/dev/null
        sleep 2.0
      else
        ahl shell input keyevent KEYCODE_HOME >/dev/null
        sleep 1.5
        ahl shell cmd activity start-activity -W -n "$pkg/$act" --es scenario bgfg-home >/dev/null
        sleep 1.5
      fi
      ;;
    bgfg-screenoff)
      start_pkg "$pkg" -n "$pkg/$act" --es scenario bgfg-screenoff
      sleep 1.5
      if [[ "$DRIVER" == "sway" ]]; then
        swaymsg output HEADLESS-1 power off >/dev/null
        sleep 2.0
        swaymsg output HEADLESS-1 power on >/dev/null
        sleep 2.0
      else
        ahl shell input keyevent KEYCODE_SLEEP >/dev/null
        sleep 2.0
        ahl shell input keyevent KEYCODE_WAKEUP >/dev/null
        ahl shell cmd window dismiss-keyguard >/dev/null 2>&1 || true
        sleep 1.5
      fi
      ;;
  esac

  slice_log "$logf" "$off" "$raw"
  python3 "$HERE/diff_logs.py" extract-android "$raw" --scenario "$s" > "$txt"
  if [[ "$s" == config-* ]]; then
    grep -a "REFINFO" "$raw" | sed "s/^/    info: /" || true
  fi
  ahl shell cmd activity force-stop "$pkg" >/dev/null 2>&1 || true
  if [[ "$s" == config-* || "$s" == bgfg-* ]]; then
    reset_state
  fi
  echo "    $(wc -l < "$txt") events"
done

ahl stop
'

echo ""
exit_code=0
for s in "${SCENARIOS[@]}"; do
  meta=$(scenario_meta "$s")
  min_ev=${meta%%|*}
  end_mk=${meta#*|}
  diff_file="$OUT/$s.diff"
  if [[ ! -f "$HERE/expected/$s.txt" ]]; then
    echo "MISSING expected/$s.txt"
    exit_code=1
    continue
  fi
  if python3 "$HERE/diff_logs.py" diff "$HERE/expected/$s.txt" "$OUT/$s.txt" \
      --label-a android-35 --label-b "ahl-$DRIVER" --title "$s" \
      --min-events "$min_ev" --end-marker "$end_mk" \
      --raw-b "$OUT/$s.raw" | tee "$diff_file"; then
    :
  else
    rc=${PIPESTATUS[0]}
    exit_code=$(( exit_code > rc ? exit_code : rc ))
  fi
done
exit "$exit_code"
