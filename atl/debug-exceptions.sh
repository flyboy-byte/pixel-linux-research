#!/bin/bash
# Lists the exceptions an app throws, hidden ones too, with where they come from. debug-exceptions.sh OUTDIR app.apk ['ExceptionClass class:method ...']
# Uses a Java debugger inside the container, so the app runs slowly. env: SECS=30, NET, GMS, ATL_ARGS as in test-apks.sh
export IMAGE=${IMAGE:-atl-test-patched} JDB=${3:-java.io.IOException} SECS=${SECS:-30}
"$(dirname "$0")/test-apks.sh" "$1" "$2" | cut -f1-3
grep -aE "^(Exception occurred|Breakpoint hit|  \[[0-9]+\])|= \"" "$1/$(basename "$2" .apk)/jdb.log"
