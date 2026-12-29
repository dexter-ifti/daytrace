#!/bin/bash
# Build the Arch package. makepkg refuses to run as root.
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(PYTHONPATH=src python3 -B -c 'import daytrace; print(daytrace.__version__)')
grep -Fxq "pkgver=$version" packaging/arch/PKGBUILD
mkdir -p dist build/arch
export PKGDEST=$PWD/dist BUILDDIR=$PWD/build/arch PKGEXT=.pkg.tar.zst
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || stat -c %Y packaging/arch/PKGBUILD)}
cd packaging/arch
# Nothing is compiled, so runtime dependencies are left to pacman at install time.
makepkg --force --nodeps
