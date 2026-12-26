# Phase 2 engineering ledger

Each row names its local commit. The acceptance baseline for every commit is Ruff formatting and lint, mypy and pytest via make check under isolated XDG roots, Xvfb and GJS. Native checks are separate. See [audit](engineering-audit.md) for the initial gates.

| Stage | Gate and result | Commit |
|---|---|---|
| 0 | Verified 20 baseline tests and reproduced A1. Prioritized A1–A14. | `docs: complete independent engineering audit and improvement backlog` |
