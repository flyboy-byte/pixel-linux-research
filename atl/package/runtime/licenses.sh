#!/bin/bash
# The licence texts of everything in atl-runtime-local, from the sources it is built from.   licenses.sh ATL_SRC OUT
# ATL_SRC = the folder with android_translation_layer, art_standalone and bionic_translation. One folder per part in OUT.
set -euo pipefail
src=$1 out=$2; [ ! -e "$out" ] || { echo "$out exists already" >&2; exit 1; }
put() { install -Dm644 "$src/$2" "$out/$1/$(basename "$2")"; }
put android_translation_layer android_translation_layer/LICENSE.txt                         # GPL-3.0
a=art_standalone
for p in art libcore libnativehelper libbase libandroidfw dalvik system/core system/core/liblog system/core/libcutils libcore/ojluni \
         external/{apache-http,apache-xml,bouncycastle,fdlibm,hamcrest,icu,junit,libunwind,safe-iop}; do
  put "art_standalone/${p//\//-}" "$a/$p/NOTICE"
done
put art_standalone/libcore $a/libcore/LICENSE                                               # GPL-2.0 with the Classpath exception
put art_standalone/external-hamcrest $a/external/hamcrest/LICENSE.txt
put art_standalone/external-okhttp $a/external/okhttp/LICENSE.txt
put bionic_translation/linker bionic_translation/linker/NOTICE
cat > "$out/README" <<'R'
ATL (GPL-3.0) with our changes, and the parts it needs:

art_standalone         Android's runtime and Java libraries: Apache-2.0 for the most part; libcore's OpenJDK part is
                       GPL-2.0 with the Classpath exception; the others as in their folders
bionic_translation     MIT and Apache-2.0. The project has no licence file yet. Its maintainer says so in
                       https://gitlab.com/android_translation_layer/bionic_translation/-/issues/2
libopensles-standalone Apache-2.0 (the text is in art_standalone/art)
wolfSSL, wolfssljni    GPL-3.0 (wolfssljni: GPL-2.0 or later), https://www.wolfssl.com/license/
vixl                   BSD, in /usr/share/licenses/vixl

Sources: https://gitlab.com/android_translation_layer and https://github.com/flyboy-byte/pixel-linux-research (branch
atl/probe, folder atl/patches) for our changes.
R
