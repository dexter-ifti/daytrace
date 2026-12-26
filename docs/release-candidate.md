# DayTrace 0.1.0rc1 assessment

**Suitable for local evaluation. Production release blocked pending native verification.** No remote publication. The checkout includes a fresh-install path, user systemd unit and an opt-in extension. Tests used temporary roots, synthetic windows and processes. No live developer activity was collected.

## Implemented and verified here

- Ubuntu 24.04.4 ARM64, Python 3.12.3, SQLite 3.45.1. Ruff format and lint, mypy over the Python package and 20 pytest cases passed using `dbus-run-session -- xvfb-run -a make check` with GJS available.
- The installed workflow in tests/test_workflow.py installs into an empty HOME, launches the installed daemon, opts in, simulates desktop focus switches and idle, launches overlapping commands, checks the timeline and statistics, assigns a project, pauses, resumes, excludes an app, exports, deletes, restarts, checks persistence, resets and uninstalls. Separate GJS tests exercise the real transport and a simulated Shell enable/disable lifecycle, focus, lock, sleep and reconnect. No claim of live Shell execution.
- Tests cover SQLite restart, private IPC, bad inputs, concurrent clients, forced termination, PTY inheritance, exit and signal propagation, hook markers, project matching, explicit wait pairs, DST, midnight, duplicate import and content omission. The worked fixture measures 120 active minutes, 60 agent minutes and 45 overlapping minutes.
- GTK4 under Xvfb, all seven demo views, empty states, production daemon connection, editing an observation, light and dark rendering. [Overview](screenshots/overview.png), [timeline](screenshots/timeline.png) and [dark timeline](screenshots/timeline-dark.png) use synthetic data.
- Isolated user install and uninstall, transient systemd user run with socket restriction, desktop file validation and version reporting. The Ubuntu RPM database cannot see distribution Python. The local unsigned noarch RPM and SRPM used `bash scripts/rpm.sh --nodeps` after checking Python separately. Inspected requirements and extracted the binary payload. The wheel contains Python code only.
- [Measured resource usage](benchmark.md) met idle service targets in a short sample. Three GTK stress reruns passed after an initial X11 assertion. Root cause remains uncertain.

## Implemented, requiring native verification

Run on an expendable Fedora Workstation user profile with Wayland. For each listed Shell major (49, 50, 51), confirm package availability, perform the [installation](install.md), run `daytrace doctor` and verify initial pause. Test an actual RPM build without dependency bypass and a Fedora install and removal transaction. Check desktop launcher, login enable/disable across logout, and SELinux behavior. Use the following sequence with synthetic data.

```sh
gnome-shell --version
echo "$XDG_SESSION_TYPE"
gnome-extensions enable daytrace@daytrace.local
daytrace resume
daytrace doctor
daytrace ui &
daytrace run --agent sample --project demo -- sleep 45 &
daytrace run --agent second --project demo -- sleep 20
```

Switch between two windows, minimize and close them. Set timeout to 10 seconds, wait 15 seconds, then return. Lock and unlock, suspend and resume using system controls. Refresh the date. Check that two lanes overlap, agent coverage is bounded by elapsed time, and gaps exclude sleep and lock. Verify no title is exported by default. Test one deliberately non-sensitive title with permission on. Exercise the project, exclusion, pause, export and deletion controls and verify recovery after `systemctl --user restart daytrace.service`. Disable and enable the extension twice. Check `journalctl --user -u daytrace.service -b` and Shell diagnostics, then uninstall. Test keyboard and screen reader access, scaling, idle overhead, overnight memory stability and the date-navigation stress run. These are release gates.

Provider hook definitions use official documented events. Live Claude Code and Codex terminal/job control, hook delivery, and remote SSH collection require separate opt-in verification. No paid calls were made. Core process tests use synthetic children.

## Not implemented

No website attribution source, inference measurement, implicit project guessing, background agent discovery or automatic vendor waiting classification. Only explicitly paired wait events are counted. Imported summaries omit marker detail. Database migrations currently cover initialization at schema 1 and reject unknown versions.

## Deferred beyond MVP

Additional desktops, automatic synchronization, distribution signing, public release, long-term schema upgrades and a browser integration are deferred. DayTrace has no cloud account or network listener.

## Release blockers and limits

Native Fedora install, Shell correctness and lifecycle, real login and suspend behavior, sustained resource usage and repeat GTK stress on target hardware remain unverified. Avoid production claims pending these checks. Same-user software is trusted, storage is unencrypted, and outages can create gaps. Installed application rules retain identifiers for exclusions. For limits on large queries see the [architecture](architecture.md).
