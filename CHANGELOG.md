# Changelog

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
