# Changelog

## 0.2.0rc6

- Offer to start DayTrace at login when you enable tracking. Before this, recording stopped at the next logout or restart unless you found the setting.
- Warn in Overview, diagnostics and `daytrace resume` when login start is off.
- Require gobject-introspection in the Fedora and RHEL packages so the app opens without GNOME Shell installed.
- Test each package in a clean container, separate from the one that built it.

## 0.2.0rc5

- Change the GNOME extension UUID from daytrace@daytrace.local to daytrace@daytrace.xyz. Enable the extension again after upgrading.
- Remove unmodified extension files under the old UUID during a local upgrade.
- Add the project link, the app requirement and the lock screen explanation required by extensions.gnome.org.

## 0.2.0rc4

- Record desktop activity on GNOME Shell 48, the version in Debian 13 and openSUSE Leap 16.
- Add packages for RHEL 10 and its rebuilds, openSUSE and Arch. Install the existing DEB on Debian 13.
- Build every package in containers with one command and exercise the extension in a real headless GNOME Shell 48 to 51.
- Name RHEL, CentOS, AlmaLinux, Rocky and openSUSE Leap in diagnostics.

## 0.2.0rc3

- Start idle at the last input instead of counting the threshold as active.
- Add a kept awake state for calls and videos, and a suspended state for confirmed sleep. Migrate to schema 6 without changing existing records.
- Stop counting time before the first observation as unknown. Label unknown time as no data and explain it.
- Record Claude Code and Codex sessions from hooks without the wrapper. Run integrations setup again to replace the old commands.
- Run wrapped commands when tracking is unavailable, and continue in a new session after sleep, pause or restart.
- Optionally apply a category rule to past records.

## 0.2.0rc2

- Add Ubuntu DEB, standalone GNOME ZIP and package transaction checks.
- Fix local data directory permissions and provide redacted diagnostics.
- Document consent, upgrades, testing and native acceptance limits.

## 0.2.0rc1

- Migrate existing history through schema 5. Preserve unknown gaps, explicit privacy states and transaction-safe checkpoints.
- Add shared date ranges, timeline zoom, filters, historical distributions, comparisons, project directories and optional thresholds.
- Add agent hook management, device registration, explicit SFTP pulls, local backups and a GNOME panel menu.
- Harden GTK shutdown, socket and filesystem checks, installation manifests and first-run guidance.
- Keep the browser experiment outside installable packages. See the [candidate review](docs/phase-2-release.md) for native gates and limits.

## 0.1.0rc1

- Added an opt-in user service, GNOME collector, private local storage and seven native desktop views.
- Added process wrappers, optional lifecycle markers, explicit project attribution and remote metadata transfer.
- Added interval analytics, title controls, exclusions, history export and deletion.
- Added user installation, an RPM recipe, automated tests and resource benchmarks.

Native Fedora and live provider verification were pending at that release. See the [release report](docs/release-candidate.md).
