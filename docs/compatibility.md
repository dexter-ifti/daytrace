# Desktop compatibility

RC2 recorded foreground activity, idle and lock periods over several days on real GNOME Wayland hardware. No distribution has completed the full acceptance checklist yet, and the states added in RC3 have not been confirmed on a real desktop. Package-level checks only cover the operations named below. Check your installed Shell with `gnome-shell --version` and session with `echo "$XDG_SESSION_TYPE"`.

| Environment | Evidence | Desktop collection |
|---|---|---|
| Fedora Workstation 44 | Package-level verified in Fedora 44 x86_64 container | Wayland, Shell 50, checklist open |
| Fedora Workstation 45 | Expected, unverified | Wayland, Shell 51 |
| Ubuntu 26.04 LTS | Package-level verified in Ubuntu 26.04 amd64 container | Wayland, Shell 50, checklist open |
| Ubuntu 24.04 LTS arm64 | Package-level DEB build, synthetic tests | Unsupported on stock Shell 46 |
| Ubuntu 22.04 LTS | Unsupported | System Python below minimum |
| X11, other desktops, Shell outside 49–51 | Unsupported for desktop tracking | No fallback collector |

See [Fedora builds](https://packages.fedoraproject.org/pkgs/gnome-shell/gnome-shell/), [Ubuntu 26.04](https://packages.ubuntu.com/resolute/gnome-shell) and [24.04](https://packages.ubuntu.com/noble/gnome-shell). Shell 49 remains a declared target. Use a maintained distribution. Metadata alone cannot verify Shell APIs. Linux Python 3.12+, SQLite, time zone data and systemd user sessions are required for the normal installation. Desktop views require GTK4, Libadwaita 1.4+ and PyGObject with Cairo. SFTP is optional. A package manager can install the app on a machine without a usable collector.
