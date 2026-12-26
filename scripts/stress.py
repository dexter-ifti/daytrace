"""Synthetic GTK stress under Xvfb or an isolated native test session."""

import os
import time

from daytrace.ui.app import Adw, GLib, Window


def spin(until):
    end = time.monotonic() + 8
    while not until():
        GLib.MainContext.default().iteration(False)
        time.sleep(0.001)
        assert time.monotonic() < end


def run():
    app = Adw.Application(application_id="io.github.daytrace.Stress")
    app.register()
    for i in range(int(os.getenv("CYCLES", "12"))):
        w = Window(app, True)
        w.present()
        if i % 4:
            spin(w.pause.get_sensitive)
            for j in range(14):
                w.navigate(j % 7)
                w.set_default_size(720 if j % 2 else 1100, 720)
                w.shift(1 if j % 2 else -1)
                w.load()
                if j % 3 == 0:
                    spin(w.pause.get_sensitive)
                GLib.MainContext.default().iteration(False)
        w.close()
        w.pool.shutdown(wait=True)
        assert w.closed and w.client.preview is None
        while GLib.MainContext.default().pending():
            GLib.MainContext.default().iteration(False)


if __name__ == "__main__":
    run()
