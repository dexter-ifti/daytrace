# Contributing

Read AGENTS.md and the architecture notes. Use distribution Python 3.12+ with GTK, PyGObject and Cairo installed. Install GJS, Xvfb, xauth, dbus-run-session and developer tooling. Use a disposable environment.

```sh
python3 -m venv --system-site-packages .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
make fmt
dbus-run-session -- xvfb-run -a make check
dbus-run-session -- xvfb-run -a make benchmark
```

The two GTK tests require DISPLAY. The two GJS checks require gjs. Verify skips explicitly. Use temporary XDG roots and synthetic data. Always run tests, Ruff and mypy. Include a focused regression test, document schema and metric changes and use conventional commits. Keep UI rendering on the GTK main thread. Never add event payloads to logs. Recheck Shell API sources and perform native acceptance before claiming support for another version.

Python and SQLite ship with the distribution. Python uses the PSF license and SQLite is public domain. GTK, PyGObject and Libadwaita are dynamically loaded LGPL components. GJS and GNOME Shell are system components. No third-party source is vendored. Development-only pytest, Ruff, mypy, setuptools and build use permissive licenses. Check licenses and packaging impact before adding dependencies.

Run `dbus-run-session -- xvfb-run -a make coverage` for line and branch data including subprocesses. The suite uses a schema-1 upgrade fixture, synthetic year, deterministic Hypothesis set oracle, rollback and lifecycle regressions alongside the installed CLI, GJS and GTK checks. A synthetic year compresses time and does not test real uptime.

## Feedback and review

Use the [issue chooser](https://github.com/dexter-ifti/daytrace/issues/new/choose). Report successful and failed installs with the [beta checklist](docs/BETA_TESTING.md). Use bug, compatibility or enhancement for triage. Follow the [conduct guidelines](CODE_OF_CONDUCT.md) and [security policy](SECURITY.md). Fork main, create a focused branch, run make check before committing and submit a pull request describing the user impact, test environment and remaining gaps. Use synthetic fixtures only.
