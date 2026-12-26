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
    win.navigate(0)
    win.inspect_app("Builder")
    assert win.page == 1 and win.filters == {"app": "Builder"}
    import datetime as dt

    win.select_range(win.day - dt.timedelta(days=27), win.day)
    wait()
    win.navigate(5)
    assert len(win.data["patterns"]["days"]) == 28
    win.select_range(win.day, win.day)
    wait()
    win.load("category", name="Custom")
    wait()
    assert "Custom" in win.data["categories"]
    win.shift(-20)
    wait()
    assert win.data["summary"]["active"] == 0
    win.close()


@pytest.mark.skipif(not os.getenv("DISPLAY"), reason="Run under Xvfb")
def test_production(service):
    from daytrace.ipc import request
    from daytrace.storage import mono
    from daytrace.ui.app import Adw, GLib, Window

    service()
    request("resume")
    # The service rejects observations at the same monotonic millisecond as resume.
    resumed = mono()
    while mono() <= resumed:
        time.sleep(0.001)
    request("observe", state="active", app="example", title=None, tick=mono())
    time.sleep(0.025)
    request("observe", state="none", app=None, title=None, tick=mono())
    app = Adw.Application(application_id="io.github.daytrace.LiveCheck")
    app.register()
    app.get_style_manager().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
    win = Window(app, False)
    win.present()
    end = time.monotonic() + 5
    while not win.pause.get_sensitive() and time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
    assert win.data["summary"]["apps"]["example"]["duration"] > 0
    win.navigate(1)
    win.event(win.data["human"][0])
    from daytrace.ui.widgets import Gtk

    dialog = next(
        w
        for w in Gtk.Window.get_toplevels()
        if isinstance(w, Adw.MessageDialog) and w.get_transient_for() == win
    )
    assert dialog.get_visible() and dialog.get_heading() == "example"
    dialog.response("yes")
    while not win.pause.get_sensitive() and time.monotonic() < end:
        GLib.MainContext.default().iteration(False)
    assert win.data["human"][0]["source"] == "manual"
    win.navigate(6)
    win.close()


@pytest.mark.skipif(not os.getenv("DISPLAY"), reason="Run under Xvfb")
def test_close_pending():
    import subprocess
    import sys

    subprocess.run(
        [sys.executable, "scripts/stress.py"],
        env=dict(os.environ, CYCLES="2"),
        check=True,
        timeout=30,
    )


@pytest.mark.skipif(not os.getenv("DISPLAY"), reason="Run under Xvfb")
def test_first_run(service):
    from daytrace.ipc import request
    from daytrace.ui.app import Adw, GLib, Gtk, Window

    service()
    app = Adw.Application(application_id="io.github.daytrace.Welcome")
    app.register()
    win = Window(app, False)
    win.present()
    deadline = time.monotonic() + 5
    while not win.welcomed:
        GLib.MainContext.default().iteration(False)
        assert time.monotonic() < deadline
    dialog = next(
        w
        for w in Gtk.Window.get_toplevels()
        if isinstance(w, Adw.MessageDialog) and w.get_transient_for() == win
    )
    dialog.response("yes")
    while not win.pause.get_sensitive():
        GLib.MainContext.default().iteration(False)
        assert time.monotonic() < deadline
    assert not request("status")["settings"]["enabled"]
    assert win.data["settings"]["onboarded"]
    win.close()
