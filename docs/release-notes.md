# DayTrace 0.2.0 RC6 · public beta

**Your day, in parallel.**

DayTrace is a local Linux activity tracker for developers. This release keeps recording after you restart your computer.

## What changed

- **Enabling tracking now offers to start DayTrace at login.** Before, the service stopped at your next logout or restart and nothing was recorded until you started it again.
- Overview, `daytrace doctor` and `daytrace resume` tell you when login start is off.
- The Fedora and RHEL packages now install a library the app needs on systems without GNOME Shell.

What is recorded and how it is measured have not changed since RC3.

## Before you upgrade

**If you already enabled tracking, open DayTrace after upgrading and choose Start at login**, or run `systemctl --user enable daytrace.service`. An upgrade does not change this for you.

From RC3 or newer the history format is unchanged. From RC2 or older, history moves to schema 6. Existing records are kept, but the older version cannot open an upgraded database. Run `daytrace pause` and stop the service, then copy the data directory. Log out and back in after installing.

From RC4 or older the extension has a new UUID, so run `gnome-extensions enable daytrace@daytrace.xyz`. Nothing from the desktop is recorded until you do. If you installed the extension ZIP separately, first run `gnome-extensions uninstall daytrace@daytrace.local`. Otherwise two copies can report at once. If you set up agent hooks in RC2, run the setup command again.

## Try it

Back up existing data first. Download SHA256SUMS and the package for your system into a clean folder. Require OK from `sha256sum --ignore-missing -c SHA256SUMS`. Packages are unsigned.

- Fedora 44 and 45 — `sudo dnf install ./daytrace-0.2.0-0.6.rc6.fc44.noarch.rpm`
- Ubuntu 26.04 and Debian 13 — `sudo apt install ./daytrace_0.2.0rc6-1_all.deb`
- RHEL 10, AlmaLinux, Rocky, CentOS Stream — `sudo dnf install ./daytrace-0.2.0-0.6.rc6.el10.noarch.rpm`
- openSUSE — `sudo zypper install --allow-unsigned-rpm ./daytrace-0.2.0-0.6.rc6.suse.noarch.rpm`
- Arch — `sudo pacman -U ./daytrace-0.2.0rc6-1-any.pkg.tar.zst`
- Local archive — use daytrace-0.2.0rc6.tar.gz with the [setup guide](https://github.com/dexter-ifti/daytrace/blob/main/docs/USER_SETUP_GUIDE.md).

Desktop installs include the extension. Log out and back in, run `daytrace service start` and open DayTrace. Review exclusions, enable DayTrace in Extensions, then press Enable in the app and keep the login option ticked. Fresh profiles start paused. Old profiles keep consent. Switch applications, wait 15 seconds, run `daytrace doctor` and refresh Timeline. Pause with `daytrace pause`.

## Evidence and open gates

RC2 recorded foreground activity, idle and lock periods over several days on real GNOME Wayland hardware. In containers, each package installs, runs and is removed, and the extension records focus, idle, kept awake, lock and sleep in that distribution's own GNOME Shell. Those sessions use synthetic windows, a virtual monitor and simulated login services.

Not yet confirmed on a real desktop: Shell 48, Kept awake, Suspended, the corrected idle start, Codex hooks, and agents started from desktop applications. Notifications, long unattended runs and real SSH transfer also remain open. Targets require GNOME 48–51 on Wayland. Stock Ubuntu 24.04 has Shell 46, which is incompatible. KDE, Cinnamon and XFCE have no collector. Browser collection is unavailable. Agent time is process lifetime and includes waits. More than 8,000 desktop rows suppresses individual detail. Backups and exports survive erase and retention.

Please [test](https://github.com/dexter-ifti/daytrace/blob/main/docs/BETA_TESTING.md) and [report successes or failures](https://github.com/dexter-ifti/daytrace/issues/new/choose). Review `daytrace doctor --export diagnostics.json` before sharing. Never attach private histories or provider logs.
