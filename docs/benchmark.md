# Reliability and resource audit

Run under the development environment with PYTHONPATH=src. The harness creates disposable synthetic data.

```
IDLE_SECONDS=35 python scripts/benchmark.py
dbus-run-session -- xvfb-run -a python scripts/ui_benchmark.py
```

Ubuntu 24.04 ARM64, Linux 6.17 Oracle kernel, Python 3.12.3. SQLite WAL with 43,200 seeded one-minute intervals over 90 days used 4,108,288 bytes after checkpoint. Sampling /proc over 35 seconds with no collector showed zero CPU ticks and no bytes written (below resolution, not proof of zero cost). RSS was 23.23 MiB before and after 500 rapid switches, 26.61 MiB after 90 day queries. File descriptors stayed at 12. Burst writes totaled 10,743,808 bytes including SQLite overhead. IPC event p95 5.05 ms and daily report p95 43.22 ms on the hardening run. The initial short run measured 3.16 and 26.55 ms respectively. Host load varied. Idle targets under 1% CPU and 60 MiB RSS were met in this sample.

GTK 4.14 / Adwaita 1.5 on Xvfb with Cairo. An initial 89-date stress traversal hit a GDK X11 error-trap assertion. Removed cyclic widget references and cancelled superseded reads. Three consecutive reruns passed, p95 from date request through timeline layout 127.85, 96.92 and 124.77 ms. This measures the GTK demo using the service dispatcher in-process, excluding compositor presentation. Root cause of the initial failure is unconfirmed. Repeat on native hardware.

Reviewed socket-only runtime, same-user peer and directory checks, no HTTP, content-free logs, child cleanup, WAL restart, bounds and stale endpoints. Added independent database lock and duplicate JSON field rejection. Changed retention scans from every 30 seconds to hourly. No Shell overhead measurement, long-duration soak, power-cut test, exhaustive dependency audit or packet capture on Fedora yet.
