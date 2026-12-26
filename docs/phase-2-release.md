# DayTrace 0.2.0 RC1

**Ready for controlled Fedora evaluation. Production sign-off remains blocked.** The minor version reflects new range analytics, schema migrations, project management, optional adapters, private administration and packaging changes. Local unsigned artifacts only. No publication, remote push, provider calls or activation of real collection.

## Evidence

- [Stage ledger](phase-2-progress.md) and [audit disposition](final-engineering-audit.md)
- [Test report](test-report.md), [coverage](coverage.md) and [benchmark comparison](benchmark.md)
- [Architecture](architecture.md), [privacy](privacy.md), [threat model](threat-model.md) and [installation](install.md)
- [Native acceptance checklist](fedora-acceptance.md) and [browser experiment](browser.md)

## Candidate artifacts

The checkout's dist directory contains the wheel, Python source distribution, noarch RPM and source RPM with a separate SHA256SUMS-0.2.0rc1 file. Verify from dist with `sha256sum -c SHA256SUMS-0.2.0rc1`. The wheel contains Python code only. The source distribution includes the browser laboratory for tests. Neither installer ships a browser host or enables any integration.

Built on Ubuntu with isolated RPM tools and --nodeps. Both RPM digests validated. Extracted Python and extension files matched source, the desktop validator passed and the extracted launcher reported 0.2.0rc1. Two builds with the same epoch produced identical RPM checksums on this host. Fedora transactions and native reproducibility remain unverified. Offline AppStream validation flags the missing homepage. This local repository has no verified public project URL.

## Limitations

The service does synchronous reports. A large range may delay ingestion or exceed IPC limits. More than 8,000 desktop rows returns totals without individual desktop records. Partial periods and outages limit comparison. Pauses close at resume or clean stop. A restart interrupts wrappers. Explicit markers are observations, not inference. Provider delivery, real SSH, GNOME panel and desktop notification behavior remain unverified. Sync needs a pre-exported file. No automatic network sync. Browser support is a non-shipping prototype. Restoring requires a readable paused service and a trusted same-schema snapshot. Copies persist across erase and pruning. The earlier GDK assertion lacks a confirmed cause. Short stress runs cannot establish sustained reliability.

## Synthetic interface review

| View | Light | Dark |
|---|---|---|
| Overview | [Light](screenshots/overview.png) | [Dark](screenshots/overview-dark.png) |
| Timeline | [Light](screenshots/timeline.png) | [Dark](screenshots/timeline-dark.png) |
| Applications | [Light](screenshots/applications.png) | [Dark](screenshots/applications-dark.png) |
| Agents | [Light](screenshots/agents.png) | [Dark](screenshots/agents-dark.png) |
| Projects | [Light](screenshots/projects.png) | [Dark](screenshots/projects-dark.png) |
| Insights | [Light](screenshots/insights.png) | [Dark](screenshots/insights-dark.png) |
| Settings | [Light](screenshots/settings.png) | [Dark](screenshots/settings-dark.png) |
