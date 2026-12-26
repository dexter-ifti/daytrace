# Phase 2 engineering ledger

Each row names its local commit. The acceptance baseline for every commit is Ruff formatting and lint, mypy and pytest via make check under isolated XDG roots, Xvfb and GJS. Native checks are separate. See [audit](engineering-audit.md) for the initial gates.

| Stage | Gate and result | Commit |
|---|---|---|
| 0 | Verified 20 baseline tests and reproduced A1. Prioritized A1–A14. | `docs: complete independent engineering audit and improvement backlog` |
| 1 | A1–A4 checkpoint safety, controls, migration and retry fixes pass 22 checks. GTK, dense reports and transfer validation continue in dedicated stages. | `fix: resolve critical tracking and event processing defects` |
| 2 | 28 checks including generated replay, overlap oracle, v1 migration and synthetic year passed. Initial combined coverage 82%, storage 98%, analytics 100%. | `test: expand regression integration and property-based coverage` |
| 3 | 29 tests and 48 Xvfb window cycles passed. A5 hazards addressed. Original X11 assertion cause remains open. | `fix: harden GTK lifecycle and asynchronous rendering` |
| 4 | 30 checks including 8,001-row report. Reviewed seven light and seven dark demo screenshots with Xvfb. Native scaling and accessibility pending. | `feat: refine native interface and unified date navigation` |
| 5 | 31 checks including 10,000 synthetic sessions, pre-filter gaps and short events. Shared chart and list filters, paging and zoom. | `feat: implement interactive multi-stream activity timeline` |
| 6 | 32 checks including month boundary, hourly allocation, overlap and range summaries. Trend selector limited to 12 leading apps. | `feat: add historical reports heatmaps and activity pattern analytics` |
| 7 | 33 checks including canonical aliases, conflicts, nested paths, renames, archived matching and manual agent assignment. | `feat: improve project management and transparent activity attribution` |
| 8 | 36 checks including safe JSON merge and removal, paired phases and diagnostic status. Live provider trust and delivery unverified. | `feat: improve coding agent lifecycle integrations and diagnostics` |
| 9 | 37 checks with live private IPC and GJS panel doubles. Menu queries only on demand. Native Shell compatibility remains gated. | `feat: add lightweight GNOME Shell status indicator` |
| 10 | 38 checks. Browser prototype tested with Node for privacy boundaries and interval conservation. Native host and installation deliberately gated. | `feat: add optional privacy-preserving browser activity attribution` |
| 11 | 39 checks. Registry and pinned UUID import verified with synthetic SFTP. Live remote access untested. Sync pulls an explicitly staged export. | `feat: improve remote device management and SSH event synchronization` |
| 12 | 40 checks. Category, limit, project and continuous thresholds, default-off alerts and deduplication tested. Desktop delivery pending. | `feat: add optional personal activity goals and notifications` |
| 13 | 41 checks including private snapshot, invalid confirmation, paused restore, recovery copy, corrupt snapshot and retention preview. | `feat: improve backup recovery and local data administration` |
| 14 | 42 checks and three workload sizes. Measured query and Cairo improvements. Longer soak still running for final review. | `perf: benchmark and optimize expanded DayTrace workloads` |
| 15 | 46 checks. Reviewed boundaries and hardened files, consent, reply handling, duplicate fields and catalog growth. Same-account trust documented. | `security: harden integration boundaries and privacy controls` |
| 16 | 47 checks. First-run consent and upgrade conflict tests passed. Ubuntu RPM --nodeps build and desktop entry passed. AppStream flags absent homepage. Fedora pending. | `build: improve onboarding packaging and upgrade lifecycle` |
| 17 | 52 tests, 85% combined coverage, 30 further GTK cycles, 240.075-second soak and verified local artifacts. Native sign-off withheld. | `release: prepare next DayTrace release candidate` |
