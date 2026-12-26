<img src="packaging/desktop/io.github.daytrace.DayTrace.svg" width="80" alt="">

# DayTrace

**Understand where your development time actually goes.**

DayTrace is a local-first Linux desktop tracker for developers. A GNOME Shell extension observes foreground app IDs and idle state. An explicit command wrapper records coding processes independently. GTK4 and Libadwaita present the two streams on a shared timeline.

**0.1.0 release candidate** · Fedora GNOME Wayland target · MIT. Native acceptance on Fedora is pending. See the [release report](docs/release-candidate.md).

![Overview with synthetic activity](docs/screenshots/overview.png)

## Try it

With Python 3.12+, GTK4, Libadwaita 1.4+ and PyGObject with Cairo installed, preview the interface from a checkout. This uses a temporary synthetic database.

```sh
PYTHONPATH=src python3 -m daytrace ui --demo
```

For a real installation read the [installation and removal guide](docs/install.md). A fresh service starts paused. The user installer needs no root access.

```sh
python3 scripts/install.py
export PATH="$HOME/.local/bin:$PATH"
systemctl --user daemon-reload
daytrace service start
daytrace doctor
daytrace ui
```

Review [privacy and consent](docs/privacy.md) before enabling. Install the extension with the installer, log out and back in, then enable it and opt into recording if desired.

```sh
gnome-extensions enable daytrace@daytrace.local
daytrace resume
daytrace run --agent codex --project resourcepilot -- codex
daytrace run --agent claude --project daytrace -- claude
daytrace pause
```

No account or AI service is required. Use `daytrace run --agent example -- sleep 15` for a synthetic command. The wrapper records process lifetime, which can include idle time. Two concurrent processes each lasting a minute can cover the same minute. With 120 active minutes, 60 agent minutes and 45 overlapping minutes, active time stays 120 minutes.

## Guides

- [Using all seven views](docs/user-guide.md) and [troubleshooting](docs/troubleshooting.md)
- [Agent integrations, optional hooks and manual remote transfer](docs/agents.md)
- [Architecture, compatibility and metric definitions](docs/architecture.md) and [design decisions](docs/adr/001-local-first.md)
- [Engineering ledger](DEVELOPMENT_PROGRESS.md), [resource measurements](docs/benchmark.md) and [release notes](CHANGELOG.md)
- [Contributing and running tests](CONTRIBUTING.md), [security](SECURITY.md) and [license](LICENSE)

Created in [T3 Code](https://t3.codes).
