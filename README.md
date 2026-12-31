![DayTrace. Your day, in parallel.](docs/brand/banner.png)

# DayTrace

**Your day, in parallel.** No account. No cloud. Starts paused.

![Public beta](https://img.shields.io/badge/status-public%20beta-orange) [![MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

DayTrace is a privacy-first Linux activity tracker that helps developers understand desktop activity, project time and AI coding agent sessions.

**Public testing candidate · v0.2.0-rc.5** — RC2 recorded several days of activity on a real GNOME Wayland desktop. Every package is tested in containers with a headless GNOME Shell. No distribution has finished the full desktop checklist yet, so [reports help](docs/BETA_TESTING.md). Back up existing data before upgrading.

[Website](https://daytrace.xyz) · [Download from GitHub Releases](https://github.com/dexter-ifti/daytrace/releases/tag/v0.2.0-rc.5) · [Quick start](QUICKSTART.md) · [Setup and removal](docs/USER_SETUP_GUIDE.md) · [Report compatibility](docs/BETA_TESTING.md)

![Overview with synthetic data](docs/screenshots/overview.png)

These screenshots use synthetic demonstration data.

| Activity timeline | AI Agents |
|---|---|
| ![Timeline](docs/screenshots/timeline-dark.png) | ![Agents](docs/screenshots/agents.png) |
| **Historical insights** | **Project dashboard** |
| ![Insights](docs/screenshots/insights.png) | ![Projects](docs/screenshots/projects-dark.png) |

## What you can measure

- Inspect foreground intervals, idle time, calls that keep the screen awake and suspended time. Missing data is shown, never guessed. Correct categories and assign projects.
- Compare days and date ranges. See where coding agent processes overlap with desktop activity. Process lifetime can include waits. DayTrace makes no inference about attention or model activity.
- Pause, exclude apps, set retention and export or erase local records.
- Experimental integrations include provider hooks, manual SFTP imports, panel controls and notifications. Browser collection is unavailable.

## Installation

Download one package and SHA256SUMS from the release into an empty directory. Run `sha256sum --ignore-missing -c SHA256SUMS` there. Continue only if your package reports OK. Packages are unsigned.

### Fedora Workstation

```sh
sudo dnf install ./daytrace-0.2.0-0.5.rc5.fc44.noarch.rpm
```

### Ubuntu and Debian 13

```sh
sudo apt install ./daytrace_0.2.0rc5-1_all.deb
```

### RHEL 10 family, openSUSE and Arch

```sh
sudo dnf install ./daytrace-0.2.0-0.5.rc5.el10.noarch.rpm
sudo zypper install --allow-unsigned-rpm ./daytrace-0.2.0-0.5.rc5.suse.noarch.rpm
sudo pacman -U ./daytrace-0.2.0rc5-1-any.pkg.tar.zst
```

For a user-local archive, upgrades or removal see [installation](docs/install.md).

## Quick start

1. Save work, sign out and back in. Run `daytrace service start` and open DayTrace from Activities.
2. Review Settings and exclusions. The extension is bundled. Enable DayTrace in GNOME Extensions.
3. Press Enable in DayTrace or run `daytrace resume`. Then run `systemctl --user enable daytrace.service` so it starts at login. From RC6 the Enable dialog offers this. Without login start, recording stops when you log out or restart. Switch apps, wait 15 seconds and run `daytrace doctor`. Look for a connected collector and refresh Timeline with Ctrl+R.
4. Optionally run `daytrace integrations setup claude` or `daytrace integrations setup codex` once to [record agent sessions](docs/agents.md). Pause with `daytrace pause`.

## Privacy

New profiles start paused. Existing consent survives updates. Records stay in an unencrypted SQLite file under `$XDG_DATA_HOME/daytrace` (normally `~/.local/share/daytrace`). Titles default off. No screenshots, keystrokes, prompts or command output. Exclusions apply going forward. Settings can erase history. Backups and exports survive erasure. [Privacy and storage](docs/privacy.md)

## Compatibility

| Platform | Status for this candidate |
|---|---|
| Fedora 44/45, Ubuntu 26.04, Debian 13, RHEL 10 family, openSUSE Tumbleweed and Leap 16, Arch | Package and extension verified in containers with a headless GNOME Shell, desktop checklist open |
| Ubuntu 24.04 arm64 | Package build and synthetic tests only, stock Shell 46 unsupported |
| Ubuntu 22.04, X11 or Shell outside 48–51 | Unsupported for desktop tracking |

KDE, Cinnamon, XFCE and other desktops have no collector. Agent sessions still work there. See the [compatibility matrix](docs/compatibility.md) and [verification record](docs/phase-3-progress.md).

## Support

Read [troubleshooting](docs/troubleshooting.md) or [open an issue](https://github.com/dexter-ifti/daytrace/issues/new/choose). Review `daytrace doctor --export diagnostics.json` before attaching the file. Keep private data out of reports. [Security reports](SECURITY.md)

DayTrace is made by [dexter-ifti](https://github.com/dexter-ifti). If it helps you, [sponsor the work](https://github.com/sponsors/dexter-ifti).

## Development

Use distribution Python 3.12+ with GTK4, Adwaita 1.4+ and PyGObject Cairo. Follow [Contributing](CONTRIBUTING.md) for test dependencies and pull requests.

```sh
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
dbus-run-session -- xvfb-run -a make check
python -m daytrace ui --demo
```

## Project status

This early candidate needs real-world Linux compatibility reports, including successful installs. [Native acceptance](docs/fedora-acceptance.md), [architecture](docs/architecture.md) and [Phase 2 limitations](docs/phase-2-release.md) explain what remains open.
