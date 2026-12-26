# Changelog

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

Native Fedora and live provider verification are pending. See the [release report](docs/release-candidate.md).
