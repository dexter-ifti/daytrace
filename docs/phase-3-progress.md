# Public beta release checklist and evidence

Each stage requires make check before commit. Package transactions, synthetic tests and native desktop observations are separate evidence.

- [x] 0. Establish provenance and identify release risks
- [x] 1. Map dependencies and stage native packages
- [x] 2. Validate extension ZIP and lifecycle
- [x] 3. Provide install and removal paths
- [x] 4. Verify safe diagnostics and onboarding
- [x] 5. Review public landing page
- [x] 6. Check guide commands against CLI
- [x] 7. Establish feedback and security channels
- [x] 8. Validate CI and artifact assembly
- [x] 9. Record upgrade, migration and desktop test boundaries
- [x] 10. Audit history, contents, version and checksums
- [x] 11. Confirm owner, visibility, clean HEAD, successful builds and tests before push. Verify public prerelease, downloads and hashes
- [x] 12. Prepare tester handoff

## 0. Baseline

Clean main bffa3e0 matched private dexter-ifti/daytrace on GitHub. Authenticated owner has admin access. MIT and history retained. Local v0.1.0-rc.1 tag predates 0.2.0rc1. RC1 wheel is Python only. Source, noarch and source RPMs exist locally. Previous RPM build skipped dependency checks and cannot qualify. No DEB. Python 3.12+, PyGObject, Cairo, GTK4, Adwaita 1.4+, systemd and Shell 49–51 declared. Local installer supports manifests, upgrade and removal. Remove pre-manifest versions with matching installer. Consent defaults off and persists across updates. Titles require separate permission. Removal retains history.

See [Phase 2](phase-2-release.md) and [native gates](fedora-acceptance.md). Developer reports a Fedora installation. No independent native sign-off. GTK assertion, long runs, provider delivery, SSH, panel, notifications and browser experiment remain open. Ubuntu 24.04 arm64 build host lacks live GNOME and direct Docker permission.

## 1

Shared staged installer for RPM and DEB. Checked Ubuntu control version, launcher, icons, unit and extension. Removed RPM flag forwarding. Native transactions pending. See compatibility.md.

## 2

ZIP CRC and root allowlist passed. Existing GJS lifecycle doubles cover cleanup. No schema or CSS required. Live Shell still pending.

## 3

Preflight passed with isolated GTK dependencies. Fixed private directory creation on the default local path. Added regression test and package-specific removal.

## 4

Doctor now selects fixed health fields and reports extension state separately from recent daemon contact. Tested injected private values, permissions and overwrite refusal. No protocol or metric changes.

## 5

Reused five existing synthetic GTK captures in light and dark variants. No authentic panel capture available. Release links staged for publication.

## 6

Checked setup commands against parser and existing installation paths. Added synthetic Settings and Timeline views. Standard README links and standalone guide use RC2 filenames.

## 7

Added three issue forms, PR checklist, triage guidance and conduct and security policies. Compatibility label to be installed during repository setup.

## 8

Parsed workflow and checked smoke script syntax. Fixed RC1 CI test race where a sample could share the resume tick. Checks build only, publication requires explicit reviewed CLI action.

## 9

Historical daemon upgrade script passed both source installations with retained synthetic activity after reinstallation. See distribution-tests.md for remaining native gates.

## 10

RC2 wheel, sdist, ZIP, guide and DEB built. Checked SHA256SUMS, desktop validation, staged and local launchers, ZIP equality and both historical upgrades. Gitleaks 8.30.1 found no leaks in all local refs or extracted files. No suspicious paths in history. Fedora build deferred to isolated CI before publication.

## 11. Prepublication checks

[Private staging run](https://github.com/dexter-ifti/daytrace/actions/runs/52007669968) used Fedora 44 and Ubuntu 26.04 x86_64 containers. Both native package managers resolved dependencies, installed, removed and reinstalled RC2. Both passed staged desktop validation, paused default and direct daemon checks. No systemd login or real Shell observed. Local coverage with branches was 86% with 54 tests. Created the compatibility label. Rechecked guide destinations before tagging.

Staging bundle hashes, RPM digests, extracted Python trees and Shell files matched. Gitleaks reported no findings for the extracted bundle. Used versioned release filenames with simple punctuation for stable download links. Debian control metadata retains the prerelease tilde and Shell metadata retains the original UUID.

[Tagged build](https://github.com/dexter-ifti/daytrace/actions/runs/52007936271) passed at 6a9edbe. Published [RC2](https://github.com/dexter-ifti/daytrace/releases/tag/v0.2.0-rc.2) on the existing public repository. Confirmed anonymous page access, prerelease status, all eight attachments byte-for-byte, seven checksum entries and README contents. Enabled private vulnerability reporting. Follow-up CI pins replace deprecated Node 20 action versions for future builds. The tagged artifacts are unchanged.

## 12. Tester handoff

Expanded the [test checklist](BETA_TESTING.md) for successful, failed and skipped cases. Prepared an [announcement](announcement.md) for community sharing. No external announcements sent. Native desktop, long-duration, provider and live remote tests remain open.
