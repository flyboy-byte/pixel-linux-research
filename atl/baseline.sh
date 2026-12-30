#!/bin/bash
# The baseline: runs every app we care about and says PASS or FAIL for each. Usage: baseline.sh OUTDIR
#   env: IMAGE=atl-test-patched, ONLY=regex to pick cases
# A case passes when the app is still running at the end, its last picture is not blank, and its log has the
# text that proves the screen, or the screen shows it (labels). VIDEO=1: the picture must also move and make sound. A PASS is about the laptop build, not the phone.
# Needs in results/: apks/ (the test apps), apks-yt/ (YouTube, local only) and microG.
set -u
cd "$(dirname "$0")" || exit 1
# the apps see a phone that lies still: its sensors and battery come from fake-phone.py, on a bus of their own
if [ -z "${SYSBUS:-}" ]; then
  exec dbus-run-session --config-file=fake-bus.conf -- bash -c './fake-phone.py & p=$!; sleep 1; s=${DBUS_SESSION_BUS_ADDRESS#unix:path=}; SYSBUS=${s%%,*} ./baseline.sh "$@"; r=$?; kill $p; exit $r' - "$@"
fi
out=${1:?output directory}; mkdir -p "$out"; export IMAGE=${IMAGE:-atl-test-patched}
gms=$(ls results/apks/com.google.android.gms-*.apk | sort -V | tail -1); yt=$(ls results/apks-yt/youtube-*.apk | sort -V | tail -1)
samples=../../atl-src/atl_test_apks

# name | apk | minimum colours | text the log must have | text it must not have | settings
cases() { cat <<EOF
probe|probe/out/probe.apk|100|||NET=none SECS=8
accelerometer|$(ls $samples/*accelerometer*.apk)|100|||NET=none SECS=8
multitouch|$(ls $samples/*multitouch*.apk)|100|||NET=none SECS=8
compose|$samples/compose_demo_app.apk|100|||NET=none SECS=8
demo|$samples/demo_app.apk|100|||NET=none SECS=8
gles3|$samples/gles3jni.apk|1000|||NET=none SECS=8
dragtree|$(ls results/apks/drag-tree-*.apk)|300|||NET=none SECS=9 TAPS=270,1020,3;270,1020,8
newpipe|$(ls results/apks/NewPipe*.apk | head -1)|800|||NET=bridge SECS=14
youtube-home|$yt|300|Search with your voice||NET=bridge SECS=4 GMS=$gms ATL_ARGS=-X;-Xverify:none;--sdk-int=29 ATL_DEBUG_KEEP_OPEN=1 TAPS=s:16500,,40
youtube-search|$yt|2000|Big Buck Bunny||NET=bridge SECS=4 GMS=$gms ATL_ARGS=-X;-Xverify:none;--sdk-int=29 ATL_DEBUG_KEEP_OPEN=1 TAPS=v:Search_YouTube,40,3;t:big_buck_bunny,,1;k:Return,,2;s:200000,,30
youtube-video|$yt|2000|onPlaying(role=PRIMARY)||VIDEO=1 NET=bridge SECS=4 GMS=$gms ATL_ARGS=-X;-Xverify:none;--sdk-int=29 ATL_DEBUG_KEEP_OPEN=1 TAPS=v:Search_YouTube,40,3;t:big_buck_bunny,,1;k:Return,,1;v:Big_Buck_Bunny_60fps_4K_-_Official_Blender_Foundation_Short_Film,40,14;k:Shift_L,,4;k:Shift_L,,2
EOF
}

one() {
  IFS='|' read -r name apk colours want avoid settings <<<"$1"
  [[ -f $apk ]] || { echo "FAIL  $name (no APK)"; return; }
  [[ $name != youtube-* || -f $gms ]] || { echo "FAIL  $name (no microG)"; return; }
  env_args=(); for s in $settings; do env_args+=("${s//;/ }"); done
  env "${env_args[@]}" JOBS=1 ./test-apks.sh "$out/$name" "$apk" >/dev/null 2>&1
  d=$(ls -d "$out/$name"/*/ | head -1); state=$(cat "$d/state" 2>/dev/null || echo 'no result'); why=
  shot=$(ls "$d"/tap*.png 2>/dev/null | sort -V | tail -1); shot=${shot:-$d/shot.png}
  n=$(magick identify -format %k "$shot" 2>/dev/null || echo 0)
  [[ $state == up ]] || why="$state"
  ((n >= colours)) || why="${why:+$why; }picture has $n colours, expected $colours or more"
  [[ -z $want ]] || cat "$d/log" "$d/labels" 2>/dev/null | tr -d '\0' | grep -aqF -- "$want" || why="${why:+$why; }\"$want\" missing"
  [[ -z $avoid ]] || ! tr -d '\0' <"$d/log" | grep -aqF -- "$avoid" || why="${why:+$why; }\"$avoid\" present"
  if [[ $name == dragtree ]]; then # no launch sensor on the bench: the run must end as LATE and be the first in the history
    # the first screen, before any click, must show the blue strip of the tree: ATL once drew it only after a click
    blue=$(magick "$d/shot.png" -fill black +opaque 'srgb(26,58,92)' -fill white -opaque 'srgb(26,58,92)' -format '%[fx:int(mean*w*h)]' info:)
    ((${blue:-0} > 1000)) || why="${why:+$why; }first screen incomplete"
    for label in LATE 'HISTORY (1)' 'TAP TO RESET'; do
      cut -d' ' -f3- "$d/labels" 2>/dev/null | grep -Fx -- "$label" >/dev/null || why="${why:+$why; }missing $label"
    done
  fi
  if [[ " $settings " == *" VIDEO=1 "* ]]; then # the picture must move and the recording must not be silent
    prev=$(ls "$d"/tap*.png 2>/dev/null | sort -V | tail -2 | head -1)
    moved=$(magick compare -metric AE -fuzz 5% "$prev" "$shot" null: 2>&1 | grep -oE '^[0-9]+'); ((${moved:-0} >= 3000)) || why="${why:+$why; }picture did not move (${moved:-0} pixels changed)"
    # the black Subscribe button is at the right edge for UNKNOWN_FORM_FACTOR (sw=0) and inline on the left for SMALL_FORM_FACTOR (sw>0)
    dark=$(magick "$shot" -crop 540x120+0+380 -fill white +opaque '#0f0f0f' -fill black -opaque '#0f0f0f' -format '%[fx:int((1-mean)*w*h)]' info:)
    ((${dark:-0} > 500)) || why="${why:+$why; }page too wide (no Subscribe button in row)"
    # reject a Subscribe label pushed off the 540 px viewport (labels include the 20 px window shadow)
    awk '$3=="Subscribe" && $1-20>=0 && $1-20<=540 && $2-20>=350 && $2-20<=580 {ok=1} END {exit !ok}' "$d/labels" 2>/dev/null || why="${why:+$why; }Subscribe label missing or off-screen"
    db=$(ffmpeg -hide_banner -i "$d/sound.wav" -af volumedetect -f null - 2>&1 | grep -oP 'max_volume: -?\K[0-9]+'); ((${db:-99} < 25)) || why="${why:+$why; }no sound (peak -${db:-none} dB)"
  fi
  cp "$shot" "$out/$name.png" 2>/dev/null
  local x=; ! cases | grep "^$name|" | grep -q Xverify:none || x=" [experimental: verify off]"
  echo "$([[ -z $why ]] && echo PASS || echo FAIL)  $name${why:+ ($why)}$x"
}
export -f one; export out gms
cases | grep -E "^(${ONLY:-.*})\|" | tr '\n' '\0' | xargs -0 -P "${JOBS:-3}" -I{} bash -c 'one "$1"' _ {} | sort -k2 | tee "$out/baseline.txt"
magick montage "$out"/*.png -tile 5x -geometry 300x611+4+4 "$out/sheet.jpg" 2>/dev/null
want=$(cases | grep -cE "^(${ONLY:-.*})\|"); ((want > 0)) && [[ $(grep -c '^PASS ' "$out/baseline.txt") -eq $want ]]
