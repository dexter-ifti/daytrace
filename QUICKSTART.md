# DayTrace in five steps

1. Use GNOME Wayland with Shell 48–51. Check [compatibility](docs/compatibility.md). Save the [RC6 package and SHA256SUMS](https://github.com/dexter-ifti/daytrace/releases/tag/v0.2.0-rc.6) in an empty folder, open a terminal there and run `sha256sum --ignore-missing -c SHA256SUMS`. Require OK for the package.
2. Fedora 44 target — `sudo dnf install ./daytrace-0.2.0-0.6.rc6.fc44.noarch.rpm`. Ubuntu 26.04 target — `sudo apt install ./daytrace_0.2.0rc6-1_all.deb`. [Debian, RHEL, openSUSE and Arch](docs/USER_SETUP_GUIDE.md) have packages too. All include the extension.
3. Sign out and back in. Run `systemctl --user daemon-reload` and `daytrace service start`. Open DayTrace in Activities. Review Settings, exclusions and retention. Fresh installs start paused.
4. Run `gnome-extensions enable daytrace@daytrace.xyz`. When ready to record foreground IDs and idle periods, press Enable in DayTrace and keep "Start DayTrace when I log in" ticked. From a terminal run `daytrace resume`, then `systemctl --user enable daytrace.service`. Without login start, recording stops when you log out or restart.
5. Switch apps, wait 15 seconds, check `daytrace doctor` for a connected collector and refresh Timeline with Ctrl+R. Run `daytrace pause` to stop.

[Local install, updates, agents and removal](docs/USER_SETUP_GUIDE.md) · [Report results](docs/BETA_TESTING.md)
