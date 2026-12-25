#!/bin/bash
# Shows the lines that explain why an app stopped: why.sh RESULT_DIR
cat "$1"/log | tr -d '\0' | grep -avE "dex2oat|dbus-daemon|portal|Theme parser|SystemProperties|Grabbing|wolfssl|a11y|atspi|prelinked|linker.c:955|need to be wrapped|SoLoader" |
  grep -anE "Error|Exception|Caused by|ReactNativeJS|System.exit|Fatal|assert|CRITICAL" | grep -av "	at " | cut -c1-240 | tail -${2:-25}
echo "placeholders reached (only in a build with FILL=29):"; tr -d "\0" <"$1"/log | grep -a "^ATL-FILL" | cut -c10-200 | tail -${FILLS:-15}
