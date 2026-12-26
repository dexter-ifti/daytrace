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


def benchmark(days=90):
    with tempfile.TemporaryDirectory() as root:
        os.environ.update(XDG_RUNTIME_DIR=root, XDG_DATA_HOME=root)
        p = Paths.current()
        s = Store(p.db)
        with s.db:
            s.set("enabled", True)
            s.set("retention", 0)
            s.db.executemany("insert into apps(app) values(?)", [(str(i),) for i in range(8)])
            for i in range(days):
                t = midnight(date.today() - timedelta(days=i + 1))
                for j in range(4):
                    s.db.execute(
                        "INSERT INTO sessions(id,start,end,agent,status,origin) VALUES(?,?,?,'demo','exited','local')",
                        (str(i * 4 + j), t + j * 60000, t + 3600000 + j * 60000),
                    )
                s.db.executemany(
                    "insert into activity(start,end,app,category) values(?,?,?,'Research')",
                    [(t + j * 60000, t + (j + 1) * 60000, str(j % 8)) for j in range(480)],
                )
        s.db.close()
        seeded = p.db.stat().st_size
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
            burst = time.monotonic()
            for i in range(500):
                time.sleep(0.001)
                t = time.perf_counter()
                request("observe", state="active", app=str(i % 8), title=None, tick=mono())
                events.append((time.perf_counter() - t) * 1000)
            after = stats()
            active_elapsed = time.monotonic() - burst
            reports = []
            for i in range(min(days, int(os.getenv("QUERIES", "90")))):
                d = str(date.today() - timedelta(days=i + 1))
                t = time.perf_counter()
                request("report", first=d, last=d)
                reports.append((time.perf_counter() - t) * 1000)
            t = time.perf_counter()
            full = request(
                "report",
                first=str(date.today() - timedelta(days=days)),
                last=str(date.today() - timedelta(days=1)),
            )
            full_ms = (time.perf_counter() - t) * 1000
            assert full["summary"]["active"] == days * 480 * 60000
            assert full["summary"]["agents"] == days * 63 * 60000
            final = stats()
            soak_start = time.monotonic()
            seconds = float(os.getenv("SOAK_SECONDS", "0"))
            n = 0
            while time.monotonic() - soak_start < seconds:
                request("observe", state="active", app=str(n % 8), title=None, tick=mono())
                if n % 20 == 0:
                    request("report", first=d, last=d)
                n += 1
                time.sleep(0.1)
            soaked = stats()
            print(
                json.dumps(
                    dict(
                        host=platform.platform(),
                        python=platform.python_version(),
                        days=days,
                        seeded_bytes=seeded,
                        full_ms=full_ms,
                        active_cpu_pct=100 * (after[0] - idle[0]) / active_elapsed,
                        write_bytes_per_second=(after[3] - idle[3]) / active_elapsed,
                        burst_seconds=active_elapsed,
                        soak_seconds=time.monotonic() - soak_start,
                        soak_events=n,
                        soak_rss=soaked[1],
                        soak_fds=soaked[2],
                        soak_growth=p.db.stat().st_size - seeded,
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
    benchmark(int(os.getenv("DAYS", "90")))
