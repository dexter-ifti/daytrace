# Desktop compatibility

RC2 recorded foreground activity, idle and lock periods over several days on real GNOME Wayland hardware. No distribution has completed the full acceptance checklist yet, and the states added in RC3 have been confirmed only in a headless Shell with simulated sleep, lock and inhibitors. Package-level checks only cover the operations named below. Check your installed Shell with `gnome-shell --version` and session with `echo "$XDG_SESSION_TYPE"`.

| Environment | Evidence | Desktop collection |
|---|---|---|
| Fedora Workstation 44 | Package and headless Shell verified in container | Wayland, Shell 50, checklist open |
| Fedora Workstation 45 | Package and headless Shell verified in container | Wayland, Shell 51, checklist open |
| Ubuntu 26.04 LTS | Package and headless Shell verified in container | Wayland, Shell 50, checklist open |
| Debian 13 | Package and headless Shell verified in container | Wayland, Shell 48, checklist open |
| RHEL 10 family | Package and headless Shell verified in AlmaLinux 10 container | Wayland, Shell 49, checklist open |
| openSUSE Tumbleweed | Package and headless Shell verified in container | Wayland, Shell 51, checklist open |
| openSUSE Leap 16.0 | Package and headless Shell verified in container | Wayland, Shell 48, checklist open |
| Arch Linux | Package and headless Shell verified in Arch Linux ARM container | Wayland, Shell 51, checklist open |
| Ubuntu 24.04 LTS arm64 | Package-level DEB build, synthetic tests | Unsupported on stock Shell 46 |
| Ubuntu 22.04 LTS | Unsupported | System Python below minimum |
| X11, other desktops, Shell outside 48–51 | Unsupported for desktop tracking | No fallback collector |

See [Fedora builds](https://packages.fedoraproject.org/pkgs/gnome-shell/gnome-shell/), [Ubuntu 26.04](https://packages.ubuntu.com/resolute/gnome-shell) and [24.04](https://packages.ubuntu.com/noble/gnome-shell). Use a maintained distribution. Metadata alone cannot verify Shell APIs. Linux Python 3.12+, SQLite, time zone data and systemd user sessions are required for the normal installation. Desktop views require GTK4, Libadwaita 1.4+ and PyGObject with Cairo. SFTP is optional. Where collection is unsupported the app, agent sessions and remote imports still install and run, but no foreground activity is recorded. A package manager can install the app on a machine without a usable collector.
