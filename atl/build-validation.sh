#!/bin/bash
# Rebuild the unfilled runtime privately from the matching ATL source and configured Ninja tree.
# Usage: ./build-validation.sh results/build-02 atl-validation:fragment-02
set -euo pipefail
cd "$(dirname "$0")"
work=$(realpath -m "${1:?new directory}")
tag=${2:?new atl-validation tag}
[[ $tag == atl-validation:* ]] || exit 2
if docker image inspect "$tag" >/dev/null 2>&1; then echo "Choose an unused tag" >&2; exit 2; fi
base=${ATL_SOURCE_DIR:-../../atl-src}
rev=9cac45091a03d1a0cd849b0b094ef0b5fa4db0b0
mkdir -m 700 "$work"
mkdir "$work/source" "$work/context"
git -C "$base/android_translation_layer" archive "$rev" | tar -xC "$work/source"
git -C "$work/source" --work-tree="$work/source" apply --no-index "$PWD/patches/fragment-creation.patch"
cp -a --reflink=auto "$base/build" "$work/build"
# Archive mtimes are older than a previous compile. Drop class files so ninja
# rebuilds from the mounted source. Keep META-INF/MANIFEST.MF; the jar step needs it.
find "$work/build/src/api-impl/hax.jar.p" -name '*.class' -delete
rm -f "$work/build/src/api-impl/hax.jar"
if [[ -e $work/build/api-impl.jar ]]; then
  mv "$work/build/api-impl.jar" "$work/previous.jar"
fi
{
  echo "$rev"
  sha256sum patches/fragment-creation.patch Dockerfile.runtime
  docker image inspect --format '{{.Id}}' atl-dev atl-test-patched
} > "$work/inputs"
docker run --rm --pull never --network none --memory 3g --cpus 3 \
  -v "$work/source:/src" -v "$work/build:/build" atl-dev bash -ec '
    export JAVA_HOME=/usr/lib/jvm/java-17-openjdk PATH=/usr/lib/jvm/java-17-openjdk/bin:$PATH
    ninja -C /build api-impl.jar
  ' > "$work/build.log" 2>&1 || { tail -20 "$work/build.log"; exit 1; }
cp "$work/build/api-impl.jar" "$work/context/"
sha256sum "$work/context/api-impl.jar" >> "$work/inputs"
docker build --network none --pull=false -q -t "$tag" -f Dockerfile.runtime "$work/context"
