# Phase 2 disposition

Review against the [independent backlog](engineering-audit.md). “Resolved” refers to the verified scope of the specific defect. Native platform gates are tracked independently.

| ID | Result | Evidence and limits |
|---|---|---|
| A1 | Resolved | Injected Python rollback and SQLite trigger abort both preserve the committed cursor. No physical power-loss testing. |
| A2 | Resolved | Shutdown disconnects, reconnect and wake reset continuity, agent checks use monotonic time. Missing time stays unknown. A lost final checkpoint can undercount. |
| A3 | Resolved | Transactional v1–5 migration, overlap rejection at open, generated disjoint replay and six states. Explicit pauses close on resume or stop. A crash can lose an unfinished pause. |
| A4 | Resolved | Timeout handling, duplicate field rejection for socket and files, matching lifecycle retries, validation and conflict tests. No exactly-once transport guarantee. |
| A5 | Partially resolved | Removed worker widget ownership and stale delivery. [Stress runs](gtk-stability.md) passed. Original native stack unavailable. |
| A6 | Resolved | Local inclusive ranges, crossing-row regression and streamed annual reports with 175,200 desktop records. Dense details require narrowing. |
| A7 | Resolved | Filters precede both displays after gap generation. Heap-based lane allocation, paged list, precise details, capped project examples and measured Cairo cost. |
| A8 | Resolved | Symlink alias, nesting, archive, rename and conflict tests. Explicit project paths only. Legacy paths are canonicalized on edit. |
| A9 | Partially resolved | Doctor, exact hook groups and simulated SFTP verified. Live provider delivery and remote interoperability still gated. Unreliable tool-duration pairing intentionally omitted. |
| A10 | Resolved | Bounded Shell responses, UID checks and private file tests. [Threat model](threat-model.md) retains same-account limitations. |
| A11 | Partially resolved | Onboarding, local manifests, validation, retention, restore, desktop metadata and RPM. AppStream warns about the missing homepage. Fedora upgrade unverified. |
| A12 | Resolved | Deterministic Hypothesis oracles, schema upgrade and rollback fixtures, branch instrumentation, simulated year, multi-size performance and short real-time soak. Overnight testing remains open. |
| A13 | Partially resolved | Calendar, distributions, thresholds and panel implemented. Browser shipping deferred pending [acceptance gates](browser.md). |
| A14 | Blocked | Ubuntu lacks a live Fedora GNOME Wayland session. No provider account or remote machine was used. See [native gates](fedora-acceptance.md). |

Remaining engineering debt includes a large GTK window class, synchronous long queries in the daemon, and no service-independent recovery for unreadable databases. A later refactor should separate page rendering behind existing view tests, and measure whether query isolation can preserve snapshot consistency and the single-writer boundary.
