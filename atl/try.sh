#!/bin/bash
# One development round: rebuild patched ATL, run one APK, say why it stopped. try.sh NAME app.apk [seconds]
cd "$(dirname "$0")"; ./rebuild-patched.sh >results/build.log 2>&1 || { grep -aE "error|undefined" -A3 results/build.log | cut -c1-200 | head -30; exit 1; }
IMAGE=atl-test-patched NET=${NET:-none} SECS=${3:-15} ./test-apks.sh "results/$1" "$2" 2>/dev/null; ./why.sh results/$1/$(basename "$2" .apk) ${LINES_:-14}
