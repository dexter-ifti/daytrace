#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(awk '/^Version:/ {print $2}' packaging/rpm/daytrace.spec)
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
grep -Fq "__version__ = \"${version}rc1\"" src/daytrace/__init__.py
top=$PWD/build/rpm
mkdir -p "$top"/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS} dist
export SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH:-$(git log -1 --format=%ct 2>/dev/null || stat -c %Y packaging/rpm/daytrace.spec)}
tar --sort=name --mtime="@$SOURCE_DATE_EPOCH" --owner=0 --group=0 --numeric-owner \
    --exclude=__pycache__ --transform="s,^,daytrace-$version/," -cf - \
    LICENSE src/daytrace extensions/gnome-shell packaging scripts/install.py |
    gzip -n > "$top/SOURCES/daytrace-$version.tar.gz"
rpmbuild "$@" --define "_topdir $top" --define "use_source_date_epoch_as_buildtime 1" --define "clamp_mtime_to_source_date_epoch 1" --define "_buildhost localhost" -ba packaging/rpm/daytrace.spec
cp "$top"/RPMS/noarch/daytrace-$version-*.rpm "$top"/SRPMS/daytrace-$version-*.rpm dist/
