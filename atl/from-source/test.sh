#!/bin/bash
# Turns the packages of build.sh into the test image atl-test-repro (nothing from any earlier ATL image) and runs the baseline on it.
#   test.sh PACKAGES RESULTS          packages: the OUT of build.sh. Baseline APKs: see ../baseline.sh
set -euo pipefail
here=$(cd -- "$(dirname -- "$0")" && pwd); . "$here/PINS"
pkgs=$(cd "$1" && pwd); results=$(realpath -m "$2")
docker build -q -t atl-repro-dev -f - "$pkgs" <<D
FROM $BASE_IMAGE
RUN echo 'Server=https://archive.archlinux.org/repos/$ARCH_SNAPSHOT/\$repo/os/\$arch' > /etc/pacman.d/mirrorlist && pacman -Syyuu --noconfirm && pacman -S --noconfirm --needed mesa ttf-dejavu && useradd -m -u 1000 b
COPY *.pkg.tar.zst /tmp/pkgs/
RUN rm -f /tmp/pkgs/*-debug-* && pacman -U --noconfirm /tmp/pkgs/* && rm -rf /tmp/pkgs && dbus-uuidgen > /etc/machine-id
USER b
WORKDIR /home/b
ENV HOME=/home/b
D
sed 's/^FROM atl-dev$/FROM atl-repro-dev/' "$here/../Dockerfile.test" | docker build -q -t atl-test-repro -f - "$here/../vmouse"
IMAGE=atl-test-repro "$here/../baseline.sh" "$results"
