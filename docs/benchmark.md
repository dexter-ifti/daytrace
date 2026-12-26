# Reliability and resource audit

Run under the development environment with PYTHONPATH=src. The harness creates disposable synthetic data.

```
IDLE_SECONDS=35 python scripts/benchmark.py
dbus-run-session -- xvfb-run -a python scripts/ui_benchmark.py
```

Ubuntu 24.04 ARM64, Linux 6.17 Oracle kernel, Python 3.12.3. SQLite WAL with 43,200 seeded one-minute intervals over 90 days used 4,108,288 bytes after checkpoint. Sampling /proc over 35 seconds with no collector showed zero CPU ticks and no bytes written (below resolution, not proof of zero cost). RSS was 23.23 MiB before and after 500 rapid switches, 26.61 MiB after 90 day queries. File descriptors stayed at 12. Burst writes totaled 10,743,808 bytes including SQLite overhead. IPC event p95 5.05 ms and daily report p95 43.22 ms on the hardening run. The initial short run measured 3.16 and 26.55 ms respectively. Host load varied. Idle targets under 1% CPU and 60 MiB RSS were met in this sample.

GTK 4.14 / Adwaita 1.5 on Xvfb with Cairo. An initial 89-date stress traversal hit a GDK X11 error-trap assertion. Removed cyclic widget references and cancelled superseded reads. Three consecutive reruns passed, p95 from date request through timeline layout 127.85, 96.92 and 124.77 ms. This measures the GTK demo using the service dispatcher in-process, excluding compositor presentation. Root cause of the initial failure is unconfirmed. Repeat on native hardware.

Reviewed socket-only runtime, same-user peer and directory checks, no HTTP, content-free logs, child cleanup, WAL restart, bounds and stale endpoints. Added independent database lock and duplicate JSON field rejection. Changed retention scans from every 30 seconds to hourly. No Shell overhead measurement, long-duration soak, power-cut test, exhaustive dependency audit or packet capture on Fedora yet.

## Phase 2 comparison

Same Ubuntu ARM64 environment, shared host with concurrent workloads. Run `DAYS=90 IDLE_SECONDS=35 SOAK_SECONDS=0 python scripts/benchmark.py` with PYTHONPATH=src. Each synthetic day has 480 switches and four overlapping agent sessions with a checked 63-minute union. Each run sends 500 rapid events, queries up to 90 recent dates individually and queries the full selected history once. Raw optimized runs are in [measurements](measurements/). Times in milliseconds. RSS in MiB.

| Days | Seed bytes | RSS initial → final | Burst CPU, one core | Burst physical MB/s | Event p95 | Daily p95 | Full query |
|---|---:|---:|---:|---:|---:|---:|---:|
| RC1 90 |4108288|23.23 → 26.61| — | — |5.05|43.22| — |
| 30 |1499136|22.98 → 23.48|23.5%|5.87|4.19|23.47|158|
| 90 |4431872|23.90 → 24.65|18.2%|6.30|3.23|26.05|453|
| 365 |18178048|23.67 → 26.18|20.1%|4.40|6.94|61.32|2778|

The burst is deliberately faster than a collector. Physical writes include WAL and kernel accounting. Main database growth after each burst was 28–32 KiB. The four-second optimized idle samples and earlier 35-second 90-day sample showed no CPU ticks or writes. The added state and session fixtures increased seed size. Daily p95 initially reached 171 ms on the expanded 90-day run. Restricting the lower index search to the immediate predecessor (verified non-overlap) and removing unused project scans reduced repeated work. The annual report still blocks the single dispatcher and can delay events. Long soaks run separately with the final results recorded in the release review.

Cairo/Xvfb, 89 date changes. With the RC1 busy-spin harness and the expanded UI, p95 was 253.52 and 301.71 ms under load, slower than the original 97–128 ms. Yielding 1 ms on empty main-loop iterations reduces worker contention in the harness. A subsequent run measured 122.80 ms and 142.85 MiB peak process RSS. The harness change and different load preclude claiming a native speedup. Offscreen Cairo p95 for 8,000 intervals in 960 pixels went from 66.12 to 16.84 ms after collapsing redundant subpixel draws. Raw events remain inspectable. No compositor, power or native Shell overhead measurement.

The [optimized soak](measurements/soak.json) ran 240.075 seconds after 35 seconds idle, the burst and the 365-day query workload. 2,323 more synthetic events, one daily report every 20 events. RSS was 26.13 MiB after queries and at the end, 12 final descriptors, 208,896 bytes main-file growth since seeding. Full range 1.826 seconds. The [earlier run](measurements/before-365.json) ran 180.03 seconds after querying all 365 individual dates. The optimized run sampled 90 recent dates. The two runs overlap other work and use different query counts. These short runs cannot establish overnight stability.
