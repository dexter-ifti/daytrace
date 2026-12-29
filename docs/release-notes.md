# DayTrace 0.2.0 RC4 · public beta

DayTrace is a local Linux activity tracker for developers. This release adds packages for more distributions and desktop tracking on GNOME Shell 48.

## What changed

- **New packages** for RHEL 10 and its rebuilds, openSUSE Tumbleweed and Leap 16, and Arch. The DEB now also covers Debian 13.
- **GNOME Shell 48 is supported**, so desktop tracking works on Debian 13 and openSUSE Leap 16.
- **The extension is now tested in a real GNOME Shell** from 48 to 51 on every build, on a headless display.
- `daytrace doctor` names RHEL, CentOS, AlmaLinux, Rocky and openSUSE Leap.

What is recorded and how it is measured have not changed since RC3.

## Before you upgrade

From RC3 the history format is unchanged. From RC2 or older, history moves to schema 6. Existing records are kept, but the older version cannot open an upgraded database. Run `daytrace pause` and stop the service, then copy the data directory. Log out and back in after installing so GNOME loads the new extension. If you set up agent hooks in RC2, run the setup command again.

## Try it

Back up existing data first. Download SHA256SUMS and the package for your system into a clean folder. Require OK from `sha256sum --ignore-missing -c SHA256SUMS`. Packages are unsigned.

- Fedora 44 and 45 — `sudo dnf install ./daytrace-0.2.0-0.4.rc4.fc44.noarch.rpm`
- Ubuntu 26.04 and Debian 13 — `sudo apt install ./daytrace_0.2.0rc4-1_all.deb`
- RHEL 10, AlmaLinux, Rocky, CentOS Stream — `sudo dnf install ./daytrace-0.2.0-0.4.rc4.el10.noarch.rpm`
- openSUSE — `sudo zypper install --allow-unsigned-rpm ./daytrace-0.2.0-0.4.rc4.suse.noarch.rpm`
- Arch — `sudo pacman -U ./daytrace-0.2.0rc4-1-any.pkg.tar.zst`
- Local archive — use daytrace-0.2.0rc4.tar.gz with the [setup guide](https://github.com/dexter-ifti/daytrace/blob/main/docs/USER_SETUP_GUIDE.md).

Desktop installs include the extension. Log out and back in, run `daytrace service start` and open DayTrace. Review exclusions, enable DayTrace in Extensions and opt in with `daytrace resume`. Fresh profiles start paused. Old profiles keep consent. Switch applications, wait 15 seconds, run `daytrace doctor` and refresh Timeline. Pause with `daytrace pause`.

## Evidence and open gates

RC2 recorded foreground activity, idle and lock periods over several days on real GNOME Wayland hardware. In containers, each package installs, runs and is removed, and the extension records focus, idle, kept awake, lock and sleep in that distribution's own GNOME Shell. Those sessions use synthetic windows, a virtual monitor and simulated login services.

Not yet confirmed on a real desktop: Shell 48, Kept awake, Suspended, the corrected idle start, Codex hooks, and agents started from desktop applications. Notifications, long unattended runs and real SSH transfer also remain open. Targets require GNOME 48–51 on Wayland. Stock Ubuntu 24.04 has Shell 46, which is incompatible. KDE, Cinnamon and XFCE have no collector. Browser collection is unavailable. Agent time is process lifetime and includes waits. More than 8,000 desktop rows suppresses individual detail. Backups and exports survive erase and retention.

Please [test](https://github.com/dexter-ifti/daytrace/blob/main/docs/BETA_TESTING.md) and [report successes or failures](https://github.com/dexter-ifti/daytrace/issues/new/choose). Review `daytrace doctor --export diagnostics.json` before sharing. Never attach private histories or provider logs.
