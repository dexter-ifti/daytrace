import os
import time

import pytest


@pytest.mark.skipif(not os.getenv("DISPLAY"), reason="Run under Xvfb")
def test_pages():
    from daytrace.ui.app import PAGES, Adw, GLib, Window

    app = Adw.Application(application_id="io.github.daytrace.Check")
    app.register()
    win = Window(app, True)
    win.present()

    def wait():
        end = time.monotonic() + 4
        while not win.pause.get_sensitive() and time.monotonic() < end:
            GLib.MainContext.default().iteration(False)
        assert win.data and win.pause.get_sensitive()

    wait()
    assert win.data["summary"]["overlap"] > 0
    for i, title in enumerate(PAGES):
        win.navigate(i)
        assert win.body.get_first_child().get_label() == title
    win.load("category", name="Custom")
    wait()
    assert "Custom" in win.data["categories"]
    win.shift(-20)
    wait()
    assert win.data["summary"]["active"] == 0
    win.close()
