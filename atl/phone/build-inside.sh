#!/bin/bash
# Runs inside the phone's separate Arch Linux ARM system: builds ATL and what it needs, at the versions that pass on the laptop.
# A package that is already built is skipped, so a failed run can simply be started again.
set -eo pipefail
if [ "$(id -u)" = 0 ]; then
  id b >/dev/null 2>&1 || useradd -m -u 1000 b; echo 'b ALL=(ALL) NOPASSWD: ALL' >/etc/sudoers.d/b
  [ -s /etc/machine-id ] || dbus-uuidgen >/etc/machine-id
  echo "MAKEFLAGS=-j${JOBS:-6}" >/etc/makepkg.conf.d/jobs.conf
  exec sudo -u b -H "$(realpath "$0")"
fi
# The runtime's build caps Java at 1 GB, and turning the core library into dex needs more on ARM: it spent 85% of its time
# collecting garbage. This wins over the -Xmx on the command line.
export _JAVA_OPTIONS=-Xmx2048M
build() { # package, AUR recipe commit, source commit
  if pacman -Q "$1" >/dev/null 2>&1; then echo "== $1 already there"; return; fi
  echo "== $(date +%T) $1"; cd ~; [ -d "$1" ] || git clone -q "https://aur.archlinux.org/$1.git"; cd "$1"; [ -z "$2" ] || git checkout -q -f "$2"
  [ -z "${3:-}" ] || sed -i -E "s@\"git\+(.*)\.git/?\"@\"git+\1.git#commit=$3\"@" PKGBUILD
  grep -n "#commit" PKGBUILD || true
  makepkg -si --noconfirm --needed 2>&1; rm -rf src pkg; echo "== $(date +%T) $1 done"
}
build wolfssl-jni a5bdb8be2cadb16553e7f0fc3aa624a04a52b7c9
build libopensles-standalone b364d7979daa005bd113c0be7117a4aec0861131
build bionic_translation-git 5c25a99af4303ffb8df056e9c3306a9089249e9a 764bd6c
build bsd-compat-headers cb51c2ef3769d0ad86368a2baaba500c0c8749f8
build vixl ""   # our own recipe, copied to ~/vixl; ARM only
build art_standalone-git 8a28d20f30a153c035ac9c49a7f23667bc0140e1 381138f5
build android_translation_layer-git 5338233dee1379a53267d2a9f8455ea1ee0b51da 2db81583
echo ALL-BUILT; pacman -Q | grep -E "wolfssl|opensles|bionic|art_stand|android_tr"
