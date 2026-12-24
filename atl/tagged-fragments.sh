#!/bin/bash
# Reproduce tagged FragmentTransaction.replace before and after the candidate patch.
# Usage: ./tagged-fragments.sh results/tagged-fragments-01/run
# Both arms use image sha256:f2ee2e025c01c1ea8563f5601ac71cee2a847bcab3b1e649279ce082a6c7d1e5,
# the same probe APK, default SDK, and fresh data/cache. Only the unfilled JAR changes.
set -euo pipefail
cd "$(dirname "$0")"
out=$(realpath -m "${1:?new output directory}")
image=sha256:f2ee2e025c01c1ea8563f5601ac71cee2a847bcab3b1e649279ce082a6c7d1e5
rev=9cac45091a03d1a0cd849b0b094ef0b5fa4db0b0
base_source=$(realpath results/build-02/source)
base_build=$(realpath results/build-02/build)
timing_patch=$(realpath patches/fragment-creation.patch)
candidate_patch=$(realpath patches/fragment-tagged-replace.patch)
jar_path=/usr/lib/java/dex/android_translation_layer/api-impl.jar

[[ -d $base_source && -d $base_build ]] || { echo "missing private timing-patched base" >&2; exit 2; }
[[ $(docker image inspect --format '{{.Id}}' "$image") == "$image" ]] || { echo "image id mismatch" >&2; exit 2; }
mkdir -m 700 "$out"

bash probes/fragments/build.sh > "$out/probe-build.log"
apk=$(realpath probes/fragments/out/fragments.apk)
cp "$apk" "$out/fragments.apk"

build_jar() {
  local name=$1
  local apply_candidate=$2
  local work="$out/$name"
  mkdir "$work"
  mkdir "$work/source" 
  cp -a --reflink=auto "$base_source/." "$work/source/"
  cp -a --reflink=auto "$base_build" "$work/build"
  if [[ $apply_candidate == yes ]]; then
    git -C "$work/source" apply --no-index "$candidate_patch"
  fi
  # Archive and copied class mtimes can skip javac. Drop classes, keep the jar manifest.
  find "$work/build/src/api-impl/hax.jar.p" -name '*.class' -delete
  rm -f "$work/build/src/api-impl/hax.jar" "$work/build/api-impl.jar"
  docker run --rm --pull never --network none --memory 3g --cpus 3 \
    -v "$work/source:/src" -v "$work/build:/build" atl-dev bash -ec '
      export JAVA_HOME=/usr/lib/jvm/java-17-openjdk PATH=/usr/lib/jvm/java-17-openjdk/bin:$PATH
      ninja -C /build api-impl.jar
    ' > "$work/build.log" 2>&1 || { tail -30 "$work/build.log"; exit 1; }
  cp "$work/build/api-impl.jar" "$work/api-impl.jar"
  sha256sum "$work/api-impl.jar" > "$work/jar.sha256"
}

methods() {
  /usr/lib/jvm/java-21-openjdk/bin/javap -classpath "$1" -public android.app.FragmentTransaction android.app.Fragment android.app.FragmentManager
}

build_jar before no
build_jar after yes

# api-impl.jar is dex-only. javap reads the matching hax.jar from the same build.
methods "$out/before/build/src/api-impl/hax.jar" > "$out/before/methods.txt"
methods "$out/after/build/src/api-impl/hax.jar" > "$out/after/methods.txt"
grep -F 'replace(int, android.app.Fragment);' "$out/before/methods.txt" >/dev/null
if grep -F 'replace(int, android.app.Fragment, java.lang.String);' "$out/before/methods.txt"; then
  echo 'before JAR already has the three-argument replace' >&2
  exit 1
fi
grep -F 'replace(int, android.app.Fragment);' "$out/after/methods.txt" >/dev/null
grep -F 'replace(int, android.app.Fragment, java.lang.String);' "$out/after/methods.txt" >/dev/null
grep -F 'getTag();' "$out/after/methods.txt" >/dev/null
grep -F 'findFragmentByTag(java.lang.String);' "$out/after/methods.txt" >/dev/null
# Timing patch must remain in both runtime JARs. The three-argument method
# must be absent before and present after. Dex stores the signature in pieces,
# so dexdump is the runtime check.
dexdump=${DEXDUMP:-$HOME/Android/Sdk/build-tools/37.0.0/dexdump}
"$dexdump" -d "$out/before/api-impl.jar" > "$out/before/dexdump.txt"
"$dexdump" -d "$out/after/api-impl.jar" > "$out/after/dexdump.txt"
grep -F "android.app.FragmentTransaction.replace:(ILandroid/app/Fragment;)Landroid/app/FragmentTransaction;" "$out/before/dexdump.txt" >/dev/null
if grep -F "android.app.FragmentTransaction.replace:(ILandroid/app/Fragment;Ljava/lang/String;)Landroid/app/FragmentTransaction;" "$out/before/dexdump.txt"; then
  echo 'before runtime JAR already has the three-argument replace' >&2
  exit 1
fi
grep -F "android.app.FragmentTransaction.replace:(ILandroid/app/Fragment;Ljava/lang/String;)Landroid/app/FragmentTransaction;" "$out/after/dexdump.txt" >/dev/null
grep -F "android.app.Fragment.getTag:()Ljava/lang/String;" "$out/after/dexdump.txt" >/dev/null
python3 - "$out/before/api-impl.jar" "$out/after/api-impl.jar" <<'PY'
import sys, zipfile
for path in sys.argv[1:]:
    data = zipfile.ZipFile(path).read('classes.dex')
    if b'creationComplete' not in data:
        raise SystemExit(f'{path} lost the timing patch')
print('both runtime JARs keep creationComplete')
PY

{
  echo "image $image"
  echo "atl $rev"
  echo "sdk default"
  sha256sum "$out/fragments.apk" "$timing_patch" "$candidate_patch" "$out/before/api-impl.jar" "$out/after/api-impl.jar"
  docker image inspect --format '{{.Id}}' atl-dev
} > "$out/inputs"

# WAIT_TOKEN is expanded by the container shell from the environment.
run_arm_wait() {
  local name=$1 jar=$2 token=$3
  local d="$out/$name-run"
  mkdir -p "$d/cache" "$d/data"
  docker run --rm --pull never --network none \
    -v "$jar:$jar_path:ro" --entrypoint sha256sum "$image" "$jar_path" | tee "$d/jar.sha256"
  timeout -k 5 40 docker run --rm --init --network none --memory 2g --cpus 2 \
    --device /dev/dri --group-add "$(stat -c %g /dev/dri/renderD128)" \
    -e XDG_RUNTIME_DIR=/home/b/run -e WLR_BACKENDS=headless -e WLR_LIBINPUT_NO_DEVICES=1 \
    -e ANDROID_APP_DATA_DIR=/out/data -e WAIT_TOKEN="$token" \
    -v "$d:/out" -v "$d/cache:/home/b/.cache" -v "$out/fragments.apk:/opt/atl/apks/fragments.apk:ro" \
    -v "$jar:$jar_path:ro" \
    "$image" bash -c 'mkdir -p -m 700 $XDG_RUNTIME_DIR
      echo "output HEADLESS-1 resolution 540x1100
default_border none" > /tmp/c
      sway -c /tmp/c >/out/sway.log 2>&1 & sleep 2
      export WAYLAND_DISPLAY=$(ls $XDG_RUNTIME_DIR | grep -m1 "^wayland-[0-9]*$") GDK_BACKEND=wayland
      dbus-run-session -- android-translation-layer /opt/atl/apks/fragments.apk >/out/log 2>&1 & p=$!
      for i in $(seq 25); do
        grep -aq "$WAIT_TOKEN" /out/log && break
        kill -0 $p 2>/dev/null || break
        sleep 1
      done
      sleep 1
      grim /out/shot.png 2>/dev/null || true
      kill $p 2>/dev/null || true
      wait $p 2>/dev/null || true
    '
}

expect() {
  grep -aFq "$2" "$out/$1-run/log" || { echo "FAIL $1 expected $2" >&2; exit 1; }
}
reject() {
  if grep -aFq "$2" "$out/$1-run/log"; then
    echo "FAIL $1 unexpected $2" >&2
    exit 1
  fi
}

run_arm_wait before "$out/before/api-impl.jar" 'No virtual method replace(ILandroid/app/Fragment;Ljava/lang/String;)'
run_arm_wait after "$out/after/api-impl.jar" 'ATLFRAG RESULT '

# In-container hashes must match the JARs that were mounted.
grep -F "$(sha256sum "$out/before/api-impl.jar" | awk '{print $1}')" "$out/before-run/jar.sha256" >/dev/null
grep -F "$(sha256sum "$out/after/api-impl.jar" | awk '{print $1}')" "$out/after-run/jar.sha256" >/dev/null

expect before 'ATLFRAG activity.onCreate.returning firstCreated=false'
expect before 'ATLFRAG first.activityCreated afterReturn=true'
expect before 'ATLFRAG replace.second'
expect before 'ATLFRAG first.destroy'
expect before 'ATLFRAG second.activityCreated afterReturn=true'
expect before 'ATLFRAG replace.held'
expect before 'No virtual method replace(ILandroid/app/Fragment;Ljava/lang/String;)Landroid/app/FragmentTransaction;'
reject before 'ATL-FILL'
reject before 'ATLFRAG RESULT pass'
reject before 'ATLFRAG held.lookup'
reject before 'ATLFRAG held.attach'

expect after 'ATLFRAG activity.onCreate.returning firstCreated=false'
expect after 'ATLFRAG first.activityCreated afterReturn=true'
expect after 'ATLFRAG replace.second'
expect after 'ATLFRAG held.lookup same=true tag=held visible=held'
expect after 'ATLFRAG replace.tagged'
expect after 'ATLFRAG lookup firstGone=true heldGone=true taggedSame=true taggedTag=tagged visible=tagged'
expect after 'ATLFRAG RESULT pass visible=tagged taggedSame=true heldGone=true'
reject after 'ATL-FILL'
reject after 'NoSuchMethodError'
reject after 'RESULT fail'
reject after 'Exception'
# Each named callback once. A duplicate would also fail inside the probe.
# ATL log lines can start with a NUL, so strip NULs before anchoring the match.
# Count only the System.out line, not the matching I/ATLFRAG logcat line.
stdout_count() {
  tr -d '\000' < "$out/after-run/log" | grep -cE "^ATLFRAG $1( |$)" || true
}
for name in first second held tagged; do
  for cb in attach create createView viewCreated activityCreated; do
    n=$(stdout_count "${name}\\.${cb}")
    [[ $n == 1 ]] || { echo "FAIL after $name.$cb count=$n" >&2; exit 1; }
  done
done
for name in first second held; do
  for cb in destroyView destroy detach; do
    n=$(stdout_count "${name}\\.${cb}")
    [[ $n == 1 ]] || { echo "FAIL after $name.$cb count=$n" >&2; exit 1; }
  done
done
[[ $(stdout_count 'tagged\.destroy') == 0 ]]
[[ -f $out/after-run/shot.png && -f $out/before-run/shot.png ]]

echo 'PASS before failed on missing replace(int, Fragment, String); after completed tagged replace, lookup and removal' | tee "$out/result"
