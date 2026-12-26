"""Measure GTK layout and data refresh using synthetic history under a display."""

import datetime as dt
import resource
import statistics
import time

from daytrace.analytics import midnight
from daytrace.ui.app import Adw, GLib, Window

app = Adw.Application(application_id="io.github.daytrace.Perf")
app.register()
w = Window(app, True)
w.present()


def spin():
    end = time.monotonic() + 5
    while not w.pause.get_sensitive() and time.monotonic() < end:
        if not GLib.MainContext.default().iteration(False):
            time.sleep(0.001)
    assert w.pause.get_sensitive()
    w.body.measure(1, 890)


spin()


def seed():
    s = w.client.preview.api.s
    with s.db:
        for i in range(8, 90):
            t = midnight(dt.date.today() - dt.timedelta(days=i))
            s.db.executemany(
                "INSERT INTO activity(start,end,app,category) VALUES(?,?,'Builder','Development')",
                [(t + j * 60000, t + (j + 1) * 60000) for j in range(480)],
            )


w.pool.submit(seed).result()
times = []
w.navigate(1)
for _ in range(89):
    start = time.perf_counter()
    w.shift(-1)
    spin()
    times.append((time.perf_counter() - start) * 1000)
print("GTK timeline p95 ms", round(statistics.quantiles(times, n=100)[94], 2))
print("GTK peak MiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
w.close()

import cairo  # noqa: E402

from daytrace.ui.widgets import Gdk, draw_lane  # noqa: E402

color = Gdk.RGBA()
color.parse("#3584e4")
cr = cairo.Context(cairo.ImageSurface(cairo.FORMAT_ARGB32, 960, 24))
lane = [dict(start=i, end=i + 1, state="active", category="Development") for i in range(8000)]
samples = []
for _ in range(50):
    start = time.perf_counter()
    draw_lane(cr, 960, 24, lane, {("active", "Development"): color}, 0, len(lane))
    samples.append((time.perf_counter() - start) * 1000)
print("Cairo 8000 intervals p95 ms", round(statistics.quantiles(samples, n=100)[94], 2))
