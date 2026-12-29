# DayTrace in five steps

1. Use GNOME Wayland with Shell 48–51. Check [compatibility](docs/compatibility.md). Save the [RC4 package and SHA256SUMS](https://github.com/dexter-ifti/daytrace/releases/tag/v0.2.0-rc.4) in an empty folder, open a terminal there and run `sha256sum --ignore-missing -c SHA256SUMS`. Require OK for the package.
2. Fedora 44 target — `sudo dnf install ./daytrace-0.2.0-0.4.rc4.fc44.noarch.rpm`. Ubuntu 26.04 target — `sudo apt install ./daytrace_0.2.0rc4-1_all.deb`. [Debian, RHEL, openSUSE and Arch](docs/USER_SETUP_GUIDE.md) have packages too. All include the extension.
3. Sign out and back in. Run `systemctl --user daemon-reload` and `daytrace service start`. Open DayTrace in Activities. Review Settings, exclusions and retention. Fresh installs start paused.
4. Run `gnome-extensions enable daytrace@daytrace.local`. When ready to record foreground IDs and idle periods, run `daytrace resume`.
5. Switch apps, wait 15 seconds, check `daytrace doctor` for a connected collector and refresh Timeline with Ctrl+R. Run `daytrace pause` to stop.

[Local install, updates, agents and removal](docs/USER_SETUP_GUIDE.md) · [Report results](docs/BETA_TESTING.md)
