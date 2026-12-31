#!/bin/bash
# Build packages in disposable containers. Install, smoke test and remove each one, and drive the
# extension in that distribution's own GNOME Shell on a headless display.
# Usage: scripts/packages.sh [fedora|el|opensuse|deb|arch]...   Packages land in dist/.
# CONTAINER_ENGINE selects docker or podman. ARCH_IMAGE replaces the x86_64-only Arch image.
set -euo pipefail
cd "$(dirname "$0")/.."
engine=${CONTAINER_ENGINE:-$(command -v docker || command -v podman)}
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct)}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
mkdir -p dist "$work/src"
git ls-files -z --cached --others --exclude-standard | tar --null -T - -cf - | tar xf - -C "$work/src"

run() { # image, commands
    echo "== $target on $1"
    "$engine" run --rm -e SOURCE_DATE_EPOCH -v "$work/src:/src:ro,z" -v "$work/$target:/out:z" \
        "$1" bash -euo pipefail -c "cp -r /src /work; cd /work; $2"
}

# Tests start from a clean image. Build tools can hide a dependency the package fails to declare.
# Shell 51 crashes at startup when no font is installed, so each target adds one.
shell='bash tests/shell/session.sh'
removed='test ! -e /usr/bin/daytrace; test ! -e /usr/share/daytrace'
dnf_build='dnf install -y -q rpm-build python3 tar gzip; bash scripts/rpm.sh; cp dist/*.noarch.rpm /out'
dnf_test="dnf install -y -q desktop-file-utils /out/*.rpm; bash scripts/package-smoke.sh
    dnf install -y -q gnome-shell dbus-daemon util-linux shadow-utils dejavu-sans-fonts; $shell
    dnf remove -y -q daytrace; $removed"
zypper_build='zypper -n -q install rpm-build python3 tar gzip; bash scripts/rpm.sh; cp dist/*.noarch.rpm /out'
# 107 means installed with a failed script. gnome-session on Leap does that in a container.
zypper_test="zypper -n -q install --allow-unsigned-rpm desktop-file-utils /out/*.rpm
    bash scripts/package-smoke.sh
    zypper -n -q install gnome-shell dbus-1-daemon glib2-tools util-linux shadow dejavu-fonts || [[ \$? == 107 ]]
    $shell
    zypper -n -q remove daytrace; $removed"
apt_test="export DEBIAN_FRONTEND=noninteractive; apt-get update -qq
    apt-get install -y -qq --no-install-recommends desktop-file-utils /out/*.deb
    bash scripts/package-smoke.sh
    apt-get install -y -qq --no-install-recommends gnome-shell dbus-daemon dbus-bin libglib2.0-bin fonts-dejavu-core; $shell
    apt-get remove -y -qq daytrace; $removed"

[[ $# -gt 0 ]] || set -- fedora el opensuse deb arch
for target; do
    mkdir "$work/$target"
    case $target in
        fedora)
            run docker.io/library/fedora:44 "$dnf_build"
            run docker.io/library/fedora:44 "$dnf_test"
            run docker.io/library/fedora:45 "$dnf_test"
            ;;
        el)
            run docker.io/library/almalinux:10 "$dnf_build"
            run docker.io/library/almalinux:10 "$dnf_test"
            ;;
        opensuse)
            run docker.io/opensuse/tumbleweed "$zypper_build"
            run docker.io/opensuse/tumbleweed "$zypper_test"
            run docker.io/opensuse/leap:16.0 "$zypper_test"
            ;;
        deb)
            run docker.io/library/ubuntu:26.04 "apt-get update -qq; apt-get install -y -qq python3
                bash scripts/deb.sh; cp dist/*.deb /out"
            run docker.io/library/ubuntu:26.04 "$apt_test"
            run docker.io/library/debian:13 "$apt_test"
            ;;
        arch)
            run "${ARCH_IMAGE:-docker.io/library/archlinux:latest}" "pacman -Syu --disable-sandbox --noconfirm --needed base-devel python desktop-file-utils
                useradd builder; chown -R builder /work; runuser -u builder -- bash scripts/arch.sh
                cp dist/*.pkg.tar.zst /out; pacman -U --disable-sandbox --noconfirm /out/*.pkg.tar.zst
                bash scripts/package-smoke.sh
                pacman -S --disable-sandbox --noconfirm gnome-shell ttf-dejavu; $shell
                pacman -R --noconfirm daytrace; $removed"
            ;;
        *) echo "Unknown target $target" >&2; exit 2 ;;
    esac
    cp "$work/$target"/* dist/
done
