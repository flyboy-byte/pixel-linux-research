#!/bin/bash
# Builds ATL with our changes from pinned sources, inside a throwaway Arch system (build.sh makes one; on the phone, a fresh nspawn root).
# Reads atl/ at /atl, keeps downloads in /cache, leaves packages in /out.
set -euo pipefail
atl=${ATL_DIR:-/atl} out=${OUT_DIR:-/out} cache=${CACHE_DIR:-/cache}
. "$atl/from-source/PINS"
arch=$(uname -m); jobs=${JOBS:-6}
if [ "$arch" = x86_64 ]; then
  echo "Server=https://archive.archlinux.org/repos/$ARCH_SNAPSHOT/\$repo/os/\$arch" > /etc/pacman.d/mirrorlist
  pacman -Syyuu --noconfirm >/dev/null
else pacman -Syu --noconfirm >/dev/null; fi
pacman -S --noconfirm --needed git sudo mesa ttf-dejavu rsync >/dev/null
id b >/dev/null 2>&1 || useradd -m -u 1000 b; echo 'b ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/b
[ -s /etc/machine-id ] || dbus-uuidgen > /etc/machine-id
rm -rf /home/b/w /home/b/licsrc   # a root used before keeps nothing from the last build
mkdir -p "$out" "$cache/src" "$cache/jars" /home/b/w; chown -R b "$out" "$cache" /home/b/w
while read -r sum path; do
  [[ $sum == \#* ]] && continue; f=$cache/jars/${path##*/}
  [ -f "$f" ] || curl -sSfL -o "$f" "https://repo1.maven.org/maven2/$path"
  echo "$sum  $f" | sha256sum -c --quiet
done < "$atl/from-source/JARS"
prepare_recipe() {  # in the recipe's folder: pin the source, add our changes
  local pkg=$1 src=$2
  [ "$src" = - ] || sed -i -E "s@\"git\+(.*url\}\.git)/?\"@\"git+\1#commit=$src\"@" PKGBUILD
  case $pkg in
    art_standalone-git) cat >> PKGBUILD <<P
prepare() { cd "\$srcdir/art_standalone"; git -c user.name=build -c user.email=build@invalid am -q $atl/patches/series/art/*.patch; }
P
      ;;
    android_translation_layer-git) cat >> PKGBUILD <<P
prepare() { cd "\$srcdir/android_translation_layer"; git -c user.name=build -c user.email=build@invalid am -q $atl/patches/series/atl/*.patch; }
P
      sed -i "s@-Ddownload_tool_deps=true@-Dasm_jar_path=$cache/jars/asm-9.11.1.jar -Dasm_tree_jar_path=$cache/jars/asm-tree-9.11.1.jar -Dgetopt_jar_path=$cache/jars/java-getopt-1.0.13.jar@" PKGBUILD
      sed -i '/^  maven$/d' PKGBUILD ;;
    bionic_translation-git) cat >> PKGBUILD <<P
prepare() { cd "\$srcdir/bionic_translation"; git apply $atl/patches/bionic-stdio.patch; }
P
      ;;
  esac
}
build_one() {  # package, recipe commit, source commit
  if compgen -G "$out/$1-[0-9r]*.pkg.tar.*" >/dev/null; then echo "== $1 already built"; pacman -U --noconfirm --needed "$out/$1"-[0-9r]*.pkg.tar.* >/dev/null; return; fi
  echo "== $(date +%T) $1"
  git clone -q "https://aur.archlinux.org/$1.git" "/home/b/w/$1"; chown -R b "/home/b/w/$1"
  ( cd "/home/b/w/$1"; git config --global --add safe.directory "*"; git checkout -q "$2"; prepare_recipe "$1" "$3" )
  sudo -u b -H env MAKEFLAGS="-j$jobs" _JAVA_OPTIONS=-Xmx2048M SRCDEST="$cache/src" PKGDEST="$out" bash -c "cd /home/b/w/$1 && makepkg -s --noconfirm --needed --nocheck" > "$out/$1.log" 2>&1 || { tail -30 "$out/$1.log"; exit 1; }
  pacman -U --noconfirm "$out/$1"-[0-9r]*.pkg.tar.* >/dev/null
  mkdir -p /home/b/licsrc; for d in /home/b/w/"$1"/src/{android_translation_layer,art_standalone,bionic_translation}; do [ ! -d "$d" ] || mv "$d" /home/b/licsrc/; done   # for their licence texts
  rm -rf "/home/b/w/$1"
}
if [ "$arch" = aarch64 ]; then   # ART needs vixl on ARM only, and it has no AUR recipe: ours
  cp -r "$atl/phone/vixl" /home/b/w/vixl; chown -R b /home/b/w/vixl
  sudo -u b -H env SRCDEST="$cache/src" PKGDEST="$out" bash -c 'cd /home/b/w/vixl && makepkg -si --noconfirm --needed'
fi
while read -r pkg recipe src; do [ -z "$pkg" ] || build_one "$pkg" "$recipe" "$src"; done <<<"$RECIPES"
if [ "$arch" = aarch64 ]; then   # the one package the phone installs
  echo "== $(date +%T) atl-runtime-local"; rm -rf /home/b/files /home/b/pkg
  bash "$atl/package/collect-runtime.sh" /home/b/files / "" >/dev/null
  bash "$atl/package/runtime/licenses.sh" /home/b/licsrc /home/b/files/usr/share/licenses/atl-runtime-local
  cp -r "$atl/package/runtime" /home/b/pkg; chown -R b /home/b/pkg /home/b/files
  sudo -u b -H env ATL_FILES=/home/b/files PKGDEST="$out" bash -c 'cd /home/b/pkg && makepkg -df --noconfirm' > "$out/atl-runtime-local.log" 2>&1 || { tail -20 "$out/atl-runtime-local.log"; exit 1; }
fi
pacman -Q | awk '{print $1, $2}' > "$out/BUILD-ENVIRONMENT"
echo ALL-BUILT
