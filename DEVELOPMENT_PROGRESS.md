# Engineering ledger

In order, implement discovery, foundation, persistence, service, desktop, wrappers, metrics, UI, privacy, transfer, audit, packaging and release checks. Each row records the acceptance check and implementation outcome. Commit IDs are recorded in the next update. Native gates remain open until explicitly verified.

| Stage | Outcome and gate | Commit |
|---|---|---|
|0|Discovery complete. Reviewed staged files, host capabilities, references, threat model and metrics. Native Wayland unavailable.|d4ef339|
|1|Foundation passes make check (1 test), offline doctor, private XDG and opt-in defaults. Live health follows in stage 3. Dev tools MIT or permissive, GTK stack LGPL runtime.|08318b6|
|2|SQLite migration 1, WAL and checkpoint processor pass 4 tests including clock reversal, duplicates, gaps, pruning and reopen. Calendar clipping gated on stage 6.|1c67485|
|3|5 tests pass. Private peer-checked socket, concurrent clients, bad frames, crash/reconnect, health and graceful exit verified. User unit install gated on packaging.|adfd0a7|
|4|6 tests pass including GJS simulated focus, null window, lock, idle, exclusions and live IPC. Shell 49 lifecycle, sleep and Wayland pending native run.|7d43311|
|5|7 tests pass. Concurrent children, PTY, exit 7, SIGTERM, marker and content omission. Official hook configuration reviewed, provider delivery pending.|bfee0cd|
|6|10 tests pass. Verified 120 active / 60 agent / 45 overlap, concurrent union, switching, midnight, DST, project edits and approved directory match.|69edba8|
|7|11 checks pass in Xvfb including async loading, 7 views, category creation and empty dates. Captured demo screenshots. Native theme and accessibility QA remains.|0aefc92|
|8|13 tests pass. Exclusions, no titles, invalid settings, private exports, no clobber, exact date splits and complete reset. Login control depends on installed user unit.|9d9c80a|
|9|14 tests pass. Remote origin, duplicate and conflict handling, field validation, duration preservation and no re-export verified. Manual SSH transport only.|48e07c5|
|10|16 tests pass. Measured server and GTK against 90 days. Three GTK stress reruns pass after one Xvfb assertion. See benchmark report for residual risks and native soak gate.|fbf7c67|
|11|17 tests pass. Installed and removed in isolated HOME, systemd transient run, desktop validation, wheel and RPM extraction check. RPM built on Ubuntu with --nodeps. Shell 50/51 sources inspected. Fedora transaction remains open.|b4c2722|
|12|RC evaluation passes 20 automated tests, lint, types, package digest and source equality checks. Local candidate only. Fedora desktop acceptance, provider delivery, native RPM transaction and sustained load remain open.|cfd14c2 (v0.1.0-rc.1)|

## Acceptance decision

The available automated gates pass. The [release report](docs/release-candidate.md) separates synthetic coverage, implementation limits and the outstanding native release blockers. [Benchmark results](docs/benchmark.md) include the earlier GTK stress failure. No production sign-off or publication.

Phase 2 is recorded in the [authoritative sprint ledger](docs/phase-2-progress.md). The earlier table describes the original 0.1 candidate only.
