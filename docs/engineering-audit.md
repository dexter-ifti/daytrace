# Independent audit of e47d3d0

Reviewed the 14 commits from discovery through RC1, ledger, release claims, ADR, protocol, implementation, assets, CI, installation lifecycle and test fixtures. Re-ran make check under an isolated Ubuntu 24.04 ARM64 Xvfb session with GJS. All 20 cases passed. The session has no live Shell or user systemd manager. The earlier measurements are historical observations, including a failed X11 run. They establish neither sustained stability nor Fedora compatibility.

Preserve the single SQLite WAL owner, serialized bounded request handling, private per-user socket, UTC millisecond checkpoints, separate desktop and wrapper observations, and explicit consent. No new network service or process inspection is needed. The service dispatcher and GTK rendering method are already large. Extract new pure calculations and transport helpers rather than introducing another database layer.

## Prioritized backlog and acceptance criteria

Each row records the component, evidence, consequence and required check in priority order.

| ID | Severity | Evidence and impact | Remediation and gate |
|---|---|---|---|
| A1 | P0 | Store.advance mutates current, high and tick inside Service.client's SQL transaction. Injecting an exception after an idle transition left current=2 while max(id)=1. The next idle heartbeat updated zero rows. | Make checkpoint state transaction-safe. Inject rollback and verify subsequent observations. |
| A2 | P0 | Store.stop advances at shutdown and on unrelated preference edits without a sample. Shell reconnect sends none after failure, extending previous focus across short outages. Agent beats check wall delta only. | Stop at confirmed boundaries, break on reconnect and clock divergence, test crash, suspension and orderly restart. |
| A3 | P1 | Collector maps excluded to none. Storage drops lock and pause. Metrics assume every null app is idle. A single start index cannot reject interval overlap. | Migrate v1 safely, distinguish six states, bound union and overlap, reject conflicting rows, retain gaps and fresh pause privacy. |
| A4 | P1 | Service.client can leave TimeoutError unhandled. Duplicate agent starts hit a constraint, duplicate ends fail. Imported duplicate JSON keys silently win. | Exercise bad frames, idempotent retries, safe errors and partial inputs. |
| A5 | P1 | Window.load worker captures the window, schedules finish after close and mutates startup state. Demo connection lacks explicit cleanup. Benchmark recorded a GDK assertion. | Remove widget ownership from workers, invalidate stale results and stress repeated close, load and resize. Causation unproven. |
| A6 | P1 | Calendar only selects one day. Report materializes every row including titles before enforcing reply size. 365 × 480 rows exceeds the 100k cap. | Provide consistent local ranges and a bounded summary path for dense histories. Exercise DST, midnight and 365 days. |
| A7 | P2 | Timeline filters only the list, linearly scans lanes and labels multi-day events with time alone. Projects render every event per project. | Share filters, add zoom, precise inspection, bounded rendering and measure high density. |
| A8 | P2 | Projects store one lexical path, accept ambiguous components, and retain a stale live focus after edits. No clear provenance on import or agent reassignment. | Canonical directory and conflict tests, stable renames, explicit labels and editing. |
| A9 | P2 | Hook point events are not phase duration evidence. Wrapper disables updates permanently on first transient error. No device health, trusted pull or integration inventory. | Verify supported boundaries, conservative recovery, bounded transport, no payloads. |
| A10 | P2 | Shell read_line_async is unbounded. Store touches existing nodes and installer checks only leaf links. IPC trusts arbitrary response error strings. | Restrict files, reply size and error presentation. Test malformed inputs and private backups. |
| A11 | P2 | Hardcoded versions across build scripts and tests. Installer rejects all changes. No AppStream, guided setup, tested restore or retention preview. | Validate staged install/upgrade/removal, recovery and artifacts. |
| A12 | P2 | Only one fixed union example, no branch report, migration fixture or sustained lifecycle gate. | Add generated invariants and repeat measurements with concurrent processes. |
| A13 | P3 | No historical heatmaps, integrated status control or optional thresholds. No trustworthy domain source. | Add measured-only views and controls. Gate any browser prototype behind privacy tests and native validation. |
| A14 | P2 | GJS doubles bypass actual Shell APIs. Ubuntu RPM used --nodeps. Provider delivery and real Wayland remain untested. | Keep separate Fedora, SSH, provider and browser acceptance records. |

Order of execution follows the sprint stages. Land safety fixes first, then regression infrastructure and GTK ownership, range and analysis features, optional integrations, recovery, measurement, boundary review and packaging. Reconcile every row before candidate sign-off. A severity describes impact, not proof that a hypothesized native failure occurred.
