# Phase 2 defensive review

Protect app IDs, timestamps, labels, titles, agent metadata, consent, settings and exports from other accounts and accidental disclosure. Trust the OS, account owner, installed extensions and chosen local binaries. An attacker controlling the account can forge observations or change settings. Files are not encrypted. Tools never interpret tracked commands or parse hook payloads.

| Boundary | Controls reviewed | Remaining risk |
|---|---|---|
| GNOME → service | Peer UID, passive focus and idle callbacks, exclusion before title, bounded async replies, config validation, cancel on disable | Settings may be stale for a heartbeat. Server rechecks exclusions. Same-user service impersonation remains possible. |
| GTK and CLI → daemon | Owner-only socket, peer UID, 32 handlers, line and reply limits, unique JSON keys, typed settings, fixed error text, parameter binding | Five-second client deadlines can expire during large synchronous work. Same-account clients can edit or erase data. |
| SQLite and files | Separate locks, no-follow regular private leaves and sidecars, checks for hard links, [trusted schema disabled](https://www.sqlite.org/pragma.html#pragma_trusted_schema), checked consent types, exclusive exports, schema and integrity checks before restore | Trusted XDG roots required. Checks do not protect against active same-user races. A structurally valid backup can still be dishonest or sensitive. Use only trusted snapshots. |
| Agent hooks | Explicit wrapper ID, closed stdin in commands, no vendor payload, bounded JSON, exact group merge, private temporary file and recheck | Close competing editors first. No global config lock. Hook commands depend on a trusted PATH. |
| Remote | Fixed SFTP command and filename, validated alias, no shell, strict existing host key, timeout and file cap, exact fields, IDs, dates and status, batch rollback | Trust SSH configuration, including proxies. Remote metadata is unverified. Imported labels may reveal information. Reimports can restore removed history. |
| Browser | [Prototype only](browser.md), absent from packages and daemon | Real browser sender binding, private windows and stale label expiry remain gates. |

Review included catalog exhaustion, directory traversal, backup naming, export formula prefixes, malformed input, tracebacks, installer link handling and reset behavior. Failures log exception categories only. Explicit user exports and diagnostics are sensitive. Restrict access to every copy. Automated tests use disposable roots. The service and headless client remain standard-library only. GTK, GJS, SQLite and OpenSSH are distribution dependencies. Hypothesis and coverage.py are developer-only. No claim of exhaustive dependency or native security certification.
