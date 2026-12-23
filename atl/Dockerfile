# ATL in its own Arch userland: its wolfssl-jni clashes with the host's wolfssl, which KiCad and QEMU need.
FROM archlinux:base-devel
RUN pacman -Syu --noconfirm git sudo mesa ttf-dejavu \
 && useradd -m -u 1000 b && echo 'b ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/b
USER b
WORKDIR /home/b
# Dependency order, one layer each so a failure keeps the earlier ones. Each recipe's commit is printed into the build log.
RUN git clone -q --depth 1 https://aur.archlinux.org/wolfssl-jni.git && cd wolfssl-jni && git log -1 --format='wolfssl-jni %h %ad' && makepkg -si --noconfirm --needed && rm -rf src pkg
RUN git clone -q --depth 1 https://aur.archlinux.org/libopensles-standalone.git && cd libopensles-standalone && git log -1 --format='libopensles-standalone %h %ad' && makepkg -si --noconfirm --needed && rm -rf src pkg
RUN git clone -q --depth 1 https://aur.archlinux.org/bionic_translation-git.git && cd bionic_translation-git && git log -1 --format='bionic_translation-git %h %ad' && makepkg -si --noconfirm --needed && rm -rf src pkg
RUN git clone -q --depth 1 https://aur.archlinux.org/bsd-compat-headers.git && cd bsd-compat-headers && git log -1 --format='bsd-compat-headers %h %ad' && makepkg -si --noconfirm --needed && rm -rf src pkg
RUN git clone -q --depth 1 https://aur.archlinux.org/art_standalone-git.git && cd art_standalone-git && git log -1 --format='art_standalone-git %h %ad' && makepkg -si --noconfirm --needed && rm -rf src pkg
RUN git clone -q --depth 1 https://aur.archlinux.org/android_translation_layer-git.git && cd android_translation_layer-git && git log -1 --format='android_translation_layer-git %h %ad' && makepkg -si --noconfirm --needed && rm -rf src pkg
USER root
RUN dbus-uuidgen > /etc/machine-id
USER b
