#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(PYTHONPATH=src python3 -c 'import daytrace; print(daytrace.__version__)')
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+rc[0-9]+$ ]]
asset="dist/daytrace_${version}-1_all.deb"
version=${version/rc/\~rc}
root=$(mktemp -d)
trap 'rm -rf "$root"' EXIT
mkdir -p dist "$root/DEBIAN" "$root/usr/share/doc/daytrace"
chmod 755 "$root"
python3 scripts/install.py --system-root "$root"
cp LICENSE "$root/usr/share/doc/daytrace/copyright"
cat >"$root/DEBIAN/control" <<CONTROL
Package: daytrace
Version: $version-1
Section: utils
Priority: optional
Architecture: all
Maintainer: DayTrace contributors <116361491+dexter-ifti@users.noreply.github.com>
Homepage: https://github.com/dexter-ifti/daytrace
Depends: python3 (>= 3.12), python3-gi, python3-gi-cairo, python3-cairo, gir1.2-gtk-4.0, gir1.2-adw-1 (>= 1.4), systemd, tzdata
Suggests: gnome-shell (>= 49), openssh-client
Description: Local GNOME activity and agent timelines
 Explore foreground intervals and explicitly wrapped coding sessions.
 Collection starts paused on new profiles.
CONTROL
dpkg-deb --root-owner-group --build "$root" "$asset"
