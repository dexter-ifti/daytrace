# RC2 installation evidence

Ubuntu 24.04 arm64, separate system libraries, Xvfb and session bus. Run `PYTHONPATH=src python3 scripts/upgrade-test.py` from a full checkout with the historical tag. The script installs the original snapshots in fresh homes with separate runtime and data roots. Only the respective daemon writes the synthetic records.

| Check | Result |
|---|---|
| 0.1 RC1 tag → current local install | Passed original removal, migration, paused consent and retained interval |
| bffa3e0 RC1 → current local install | Passed manifest upgrade, quick check and retained interval |
| Both histories after removal and reinstall | Passed daemon startup, pause and retained history |
| GTK launch, synthetic switching, GJS lifecycle | Passed Xvfb and injected doubles |
| Package-manager install, removal and reinstall | Passed Fedora 44 and Ubuntu 26.04 x86_64 containers with default pause and daemon health checks |
| Native systemd login, restart and Shell discovery | Pending |
| Native package upgrades from prior RPM | Pending, previous binaries lack verified build provenance |

On each target test a fresh account and a separately backed-up old profile. Confirm no new history before consent. Restart with `systemctl --user restart daytrace.service`. Confirm paused state or prior consent as appropriate, extension reconnect, no fabricated interval across the outage and unchanged earlier dates. Check panel enable/disable, launcher icons, lock, idle, suspend, optional hooks and removal. Record exact distro, architecture and Shell version separately. See [desktop gates](fedora-acceptance.md).

## RC4 distributions and real Shell sessions

Run on 29 December 2026 from an uncommitted tree based on 5173bfb, in arm64 containers. `make packages` built each package, resolved dependencies with the native package manager, ran the smoke test, drove the installed extension in that distribution's GNOME Shell and removed the package.

| Container | Package | Shell | Session test |
|---|---|---|---|
| Fedora 44 | fc44 RPM | 50.7 | Passed |
| Fedora 45 | fc44 RPM | 51.2 | Passed |
| Ubuntu 26.04 | DEB | 50.1 | Passed |
| Debian 13 | DEB | 48.7 | Passed |
| AlmaLinux 10 | el10 RPM | 49.5 | Passed |
| openSUSE Tumbleweed | suse RPM | 51.2 | Passed |
| openSUSE Leap 16.0 | suse RPM | 48.4 | Passed |
| Arch Linux ARM | pkg.tar.zst | 51.2 | Passed |

[The session test](../tests/shell/drive.py) checks that nothing is recorded before consent, then focus, switching, idle, kept awake, lock, sleep, service restart, 20 disable and enable cycles, pause, absent titles and a Shell log without extension errors. Windows, the monitor, logind, GDM and the session manager are synthetic. It does not cover hardware input, real suspend, the panel menu, a systemd login or an upgrade.

Shell 51 crashes at startup with or without DayTrace when no font is installed, so the containers add one.

The full Python suite was run separately on the unreleased RC3 packages with a virtual display. It passed 67 tests with Python 3.12 to 3.15, GTK 4.16 to 4.24 and Adwaita 1.6 to 1.10 on Fedora 45, AlmaLinux 10, Tumbleweed, Leap 16.0, Debian 13 and Arch Linux ARM. The browser prototype test was skipped because Node was absent. The official x86_64 Arch image and the workflow changes have not run yet.

## RC5 extension UUID change

Run on 30 December 2026 from an uncommitted tree based on 7681823, in arm64 containers, with the same package and session tests as RC4 and the new UUID daytrace@daytrace.xyz.

| Container | Package | Shell | Session test |
|---|---|---|---|
| Fedora 44 | fc44 RPM | 50.7 | Passed |
| Fedora 45 | fc44 RPM | 51.2 | Passed |
| AlmaLinux 10 | el10 RPM | 49.5 | Passed |
| openSUSE Tumbleweed | suse RPM | 51.2 | Passed |
| openSUSE Leap 16.0 | suse RPM | 48.4 | Passed |
| Ubuntu 26.04 | DEB | 50.1 | Passed |
| Debian 13 | DEB | 48.7 | Passed |
| Arch Linux ARM | pkg.tar.zst | 51.2 | Passed |

`make check` passed 69 tests on Ubuntu 24.04 with a virtual display. The upgrade script moved local installs of 0.1 RC1, bffa3e0 and the RC4 tag to RC5 with history and paused consent intact. Upgrading an installed RC4 package with a package manager, and enabling the new UUID on a real desktop, are pending.

## RC6 login start and clean test containers

Run on 31 December 2026 from an uncommitted tree based on be90356, in arm64 containers. Each package is now installed in a fresh image, separate from the one that built it. RC5 on Fedora 44 without GNOME Shell could not open the app because the cairo typelib was missing. The build tools had hidden this.

Fedora 44, Fedora 45, AlmaLinux 10, Ubuntu 26.04, Debian 13 and Arch Linux ARM passed the package and headless Shell session tests. The login checkbox label changed after these builds. openSUSE was not run because the Leap repository metadata failed its checksum that day.

`make check` passed 74 tests on Ubuntu 24.04 with a virtual display and no skips.

The DEB was also tested in an Ubuntu 26.04 container running systemd as init. With tracking enabled and login start off, the service was inactive after a container restart and a new login. With login start on, it was running and tracking was still enabled. No GNOME session was involved. A restart of a real desktop, including the extension reconnecting, is pending.
