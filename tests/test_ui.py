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


@pytest.mark.skipif(not os.getenv("DISPLAY"), reason="Run under Xvfb")
@pytest.mark.parametrize("login", [True, False])
def test_login_start(service, monkeypatch, login):
    from daytrace.ipc import request
    from daytrace.ui import app as ui

    changes = []

    def startup(enabled=None):
        if enabled is not None:
            changes.append(enabled)
        return "enabled" if changes else "disabled"

    monkeypatch.setattr(ui, "startup", startup)
    service()
    request("configure", key="onboarded", value=True)
    app = ui.Adw.Application(application_id=f"io.github.daytrace.Login{login}")
    app.register()
    win = ui.Window(app, False)
    win.present()
    deadline = time.monotonic() + 5

    def wait():
        while not win.pause.get_sensitive():
            ui.GLib.MainContext.default().iteration(False)
            assert time.monotonic() < deadline

    def walk(widget):
        yield widget
        child = widget.get_first_child()
        while child:
            yield from walk(child)
            child = child.get_next_sibling()

    def notice():
        return any(w.get_tooltip_text() == "Start at login" for w in walk(win.body))

    wait()
    assert not notice() and not changes
    win.toggle_tracking()
    dialog = next(
        w
        for w in ui.Gtk.Window.get_toplevels()
        if isinstance(w, ui.Adw.MessageDialog) and w.get_transient_for() == win
    )
    check = next(w for w in walk(dialog.get_extra_child()) if isinstance(w, ui.Gtk.CheckButton))
    assert check.get_active()
    check.set_active(login)
    dialog.response("yes")
    wait()
    assert request("status")["settings"]["enabled"]
    assert changes == ([True] if login else [])
    assert notice() is not login
    win.close()


@pytest.mark.skipif(not os.getenv("DISPLAY"), reason="Run under Xvfb")
def test_login_failure_keeps_paused(service, monkeypatch):
    from daytrace.core import Error
    from daytrace.ipc import request
    from daytrace.ui import app as ui

    def startup(enabled=None):
        if enabled:
            raise Error("Could not change startup. Check user service installation.")
        return "disabled"

    monkeypatch.setattr(ui, "startup", startup)
    service()
    with pytest.raises(Error):
        ui.Client(False).work("resume", {"login": True}, "2026-01-01", "2026-01-01")
    assert not request("status")["settings"]["enabled"]
