#!/bin/bash
# phone-fixes on a made-up file: puts in, sees that it is in, takes out, keeps upstream's changed file, undoes what doesn't parse
set -eu; here=$(cd "$(dirname "$0")/.." && pwd); t=$(mktemp -d); trap 'rm -rf "$t"' EXIT; mkdir -p "$t/r/usr" "$t/p"
export PHONE_FIXES_ROOT=$t/r PHONE_FIXES_PATCHES=$t/p; f=$t/r/usr/a; fix() { "$here/phone-fixes" "$@" || true; }
is() { [ "$1" = "$2" ] || { printf 'got:  %s\nwant: %s\n' "$1" "$2"; exit 1; }; }
printf '#!/bin/bash\none=1\ntwo=2\nthree=3\n' > "$f"; cp "$f" "$t/orig"
printf -- '--- a/usr/a\n+++ b/usr/a\n@@ -1,4 +1,4 @@\n #!/bin/bash\n one=1\n-two=2\n+two=22\n three=3\n' > "$t/p/10-good.patch"
is "$(fix status)" "good: not in"; is "$(fix apply)" "good: put in"; is "$(fix apply)" "good: in"; is "$(fix status)" "good: in"; grep -q two=22 "$f"
is "$(fix remove)" "good: taken out"; cmp "$f" "$t/orig"
sed -i 's/two=2/two=other/' "$f"; cp "$f" "$t/theirs"; is "$(fix apply | head -1)" "good: does not fit this version, left out"; cmp "$f" "$t/theirs"
cp "$t/orig" "$f"; sed -i 's/two=22/if two(/' "$t/p/10-good.patch"; is "$(fix apply | head -1)" "good: broke the file, taken out again"; cmp "$f" "$t/orig"
[ -z "$(find "$t/r" -name '*.rej' -o -name '*.orig')" ]; echo "ok - phone-fixes puts in, takes out, and leaves upstream's file alone when in doubt"
