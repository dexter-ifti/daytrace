Name: daytrace
Version: 0.2.0
Release: 0.2.rc2%{?dist}
Summary: Local desktop activity and agent session tracker
License: MIT
URL: https://github.com/dexter-ifti/daytrace
Source0: daytrace-%{version}.tar.gz
BuildArch: noarch
BuildRequires: python3 >= 3.12
Requires: python3 >= 3.12
Requires: python3-gobject
Requires: python3-cairo
Requires: gtk4
Requires: libadwaita >= 1.4
Requires: systemd
Requires: tzdata
Suggests: gnome-shell >= 49
Suggests: openssh-clients

%description
Private foreground and wrapped agent activity timelines for GNOME.
Tracking is initially disabled.

%prep
%setup -q

%build

%install
/usr/bin/python3 scripts/install.py --system-root "%{buildroot}"

%files
%license LICENSE
%{_bindir}/daytrace
%{_bindir}/daytrace-daemon
%{_prefix}/lib/systemd/user/daytrace.service
%{_datadir}/daytrace
%{_datadir}/gnome-shell/extensions/daytrace@daytrace.local
%{_datadir}/applications/io.github.daytrace.DayTrace.desktop
%{_datadir}/icons/hicolor/scalable/apps/io.github.daytrace.DayTrace.svg
%{_datadir}/icons/hicolor/symbolic/apps/io.github.daytrace.DayTrace-symbolic.svg
%{_datadir}/metainfo/io.github.daytrace.DayTrace.metainfo.xml
