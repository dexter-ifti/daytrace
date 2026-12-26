"""Run in a temporary XDG tree. Linux /proc counters, no production activity."""

import json
import os
import platform
import statistics
import subprocess
import sys
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

from daytrace.analytics import midnight
from daytrace.core import Error, Paths
from daytrace.ipc import request
from daytrace.storage import Store, mono


def benchmark():
    with tempfile.TemporaryDirectory() as root:
        os.environ.update(XDG_RUNTIME_DIR=root, XDG_DATA_HOME=root)
        p = Paths.current()
        s = Store(p.db)
        with s.db:
            s.set("enabled", True)
            s.set("retention", 0)
            s.db.executemany("insert into apps(app) values(?)", [(str(i),) for i in range(8)])
            for i in range(90):
                t = midnight(date.today() - timedelta(days=i))
                s.db.executemany(
                    "insert into activity(start,end,app,category) values(?,?,?,'Research')",
                    [(t + j * 60000, t + (j + 1) * 60000, str(j % 8)) for j in range(480)],
                )
        s.db.close()
        proc = subprocess.Popen([sys.executable, "-m", "daytrace.daemon"])
        path = Path("/proc") / str(proc.pid)

        def stats():
            stat = (path / "stat").read_text().split()
            cpu = sum(map(int, stat[13:15])) / os.sysconf("SC_CLK_TCK")
            rss = int(stat[23]) * os.sysconf("SC_PAGE_SIZE") / 2**20
            io = dict(x.split(": ") for x in (path / "io").read_text().splitlines())
            return cpu, rss, len(list((path / "fd").iterdir())), int(io["write_bytes"])

        try:
            for _ in range(100):
                try:
                    request("status")
                    break
                except Error:
                    time.sleep(0.02)
            before = stats()
            start = time.monotonic()
            time.sleep(float(os.getenv("IDLE_SECONDS", "12")))
            idle = stats()
            elapsed = time.monotonic() - start
            events = []
            for i in range(500):
                time.sleep(0.001)
                t = time.perf_counter()
                request("observe", state="active", app=str(i % 8), title=None, tick=mono())
                events.append((time.perf_counter() - t) * 1000)
            after = stats()
            reports = []
            for i in range(90):
                d = str(date.today() - timedelta(days=i))
                t = time.perf_counter()
                request("report", first=d, last=d)
                reports.append((time.perf_counter() - t) * 1000)
            final = stats()
            print(
                json.dumps(
                    dict(
                        host=platform.platform(),
                        python=platform.python_version(),
                        seeded_bytes=p.db.stat().st_size,
                        idle_seconds=elapsed,
                        idle_cpu_pct=100 * (idle[0] - before[0]) / elapsed,
                        idle_write_bytes=idle[3] - before[3],
                        event_write_bytes=after[3] - idle[3],
                        rss_mib=[before[1], after[1], final[1]],
                        fds=[before[2], final[2]],
                        event_p95_ms=statistics.quantiles(events, n=100)[94],
                        report_p95_ms=statistics.quantiles(reports, n=100)[94],
                    ),
                    indent=2,
                )
            )
        finally:
            proc.terminate()
            proc.wait(5)


if __name__ == "__main__":
    benchmark()
