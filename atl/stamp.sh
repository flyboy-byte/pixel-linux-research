#!/bin/bash
# One line that says what a test result is about, read from inside the image that was tested. Put it at the top of every report.
#   stamp.sh [IMAGE]     fails if the image is not there or does not say what it was built from
# Set ATL_ARGS as the run did: anything that turns Android's checks off is named.
set -euo pipefail
img=${1:-atl-test-patched}
id=$(docker image inspect -f '{{.Id}}' "$img" | cut -c8-19); arch=$(docker image inspect -f '{{.Architecture}}' "$img")
built=$(docker run --rm --network none "$img" cat /usr/share/atl-build) || { echo "$img does not say what it was built from; rebuild it" >&2; exit 1; }
case ${ATL_ARGS:-} in *Xverify:none*) x='EXPERIMENTAL(verify off)';; *) x=checks-on;; esac
echo "$built image=$img@$id arch=$arch where=container $x date=$(date +%F)"
