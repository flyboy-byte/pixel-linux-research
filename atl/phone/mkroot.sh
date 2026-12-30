#!/bin/bash
# on the phone: a separate Arch Linux ARM system in /home/atl-root for building and running ATL; the real system isn't changed
set -e; R=${R:-/home/atl-root}; mkdir -p $R/var/lib/pacman $R/var/cache/pacman/pkg $R/etc/pacman.d
printf '[options]\nArchitecture = aarch64\nParallelDownloads = 5\nSigLevel = Required DatabaseOptional\nLocalFileSigLevel = Optional\n[core]\nInclude = /etc/pacman.d/mirrorlist\n[extra]\nInclude = /etc/pacman.d/mirrorlist\n[alarm]\nInclude = /etc/pacman.d/mirrorlist\n' > /run/atl-pacman.conf
pacman -Sy --noconfirm --needed --root $R --dbpath $R/var/lib/pacman --cachedir $R/var/cache/pacman/pkg --gpgdir /etc/pacman.d/gnupg --config /run/atl-pacman.conf base-devel git sudo mesa ttf-dejavu archlinuxarm-keyring
cp /run/atl-pacman.conf $R/etc/pacman.conf; cp /etc/pacman.d/mirrorlist $R/etc/pacman.d/; cp -a /etc/pacman.d/gnupg $R/etc/pacman.d/ 2>/dev/null || true
echo OK-ROOT; du -sh $R
