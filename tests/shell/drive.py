"""Exercise the installed package in a real headless GNOME Shell. Run through session.sh."""

import os
import re
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, "/usr/share/daytrace/python")
from daytrace.core import Paths  # noqa: E402
from daytrace.ipc import request  # noqa: E402

HERE = Path(__file__).parent
UUID = "daytrace@daytrace.local"
RUNTIME = Path(os.environ["XDG_RUNTIME_DIR"])
LOG = Path(os.environ["HOME"], "shell.log")
ENV = dict(os.environ, WAYLAND_DISPLAY="wayland-0", GDK_BACKEND="wayland", GSK_RENDERER="cairo")
ALPHA, BETA = "org.example.Alpha", "org.example.Beta"
failed = []


def output(*args):
    result = subprocess.run(args, capture_output=True, text=True, env=ENV)
    return result.stdout + result.stderr


def spawn(*args, **kwargs):
    return subprocess.Popen(args, env=ENV, **kwargs)


def check(name, ok, detail=""):
    print("PASS" if ok else "FAIL", name, "" if ok else detail, flush=True)
    if not ok:
        failed.append(name)


def until(test, seconds=25):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if test():
            return True
        time.sleep(0.3)
    return False


def rows():
    db = sqlite3.connect(f"file:{Paths.current().db}?mode=ro", uri=True)
    try:
        return db.execute("SELECT state,app,title FROM activity ORDER BY start").fetchall()
    finally:
        db.close()


def reaches(name, state, app=None):
    def current():
        last = (rows() or [(None, None, None)])[-1]
        return last[0] == state and (app is None or last[1] == app + ".desktop")

    check(name, until(current), rows()[-1:])


def enabled():
    info = output("gnome-extensions", "info", UUID)
    return bool(re.search(r"State: (ACTIVE|ENABLED)$", info, re.M))


def tell(text):
    services.stdin.write(text + "\n")
    services.stdin.flush()


entries = Path(os.environ["XDG_DATA_HOME"], "applications")
entries.mkdir(parents=True, exist_ok=True)
for name in (ALPHA, BETA):
    body = f"[Desktop Entry]\nType=Application\nName={name}\nExec=true\n"
    (entries / f"{name}.desktop").write_text(body)

version = output("gnome-shell", "--version").strip()
options = ["--wayland"] if "--wayland" in output("gnome-shell", "--help") else []
services = spawn(sys.executable, HERE / "services.py", stdin=subprocess.PIPE, text=True)
time.sleep(1)
daemon = spawn("daytrace-daemon")
with LOG.open("w") as log:
    shell = spawn(
        *("gnome-shell", "--headless", *options, "--virtual-monitor", "1280x720"),
        stdout=log,
        stderr=log,
    )
print(version, flush=True)
try:
    until(lambda: (RUNTIME / "wayland-0").exists() or shell.poll() is not None, 40)
    time.sleep(4)
    check("extension active", until(enabled), output("gnome-extensions", "info", UUID))
    time.sleep(4)
    check("nothing recorded before consent", not rows())
    request("resume")
    check("collector connected", until(lambda: request("status")["collector"] == "connected"))
    # Shell opens its overview at login, where no window has focus.
    output(
        *("gdbus", "call", "--session", "--dest", "org.gnome.Shell"),
        *("--object-path", "/org/gnome/Shell", "--method", "org.freedesktop.DBus.Properties.Set"),
        *("org.gnome.Shell", "OverviewActive", "<false>"),
    )
    alpha = spawn(sys.executable, HERE / "window.py", ALPHA)
    reaches("focus", "active", ALPHA)
    beta = spawn(sys.executable, HERE / "window.py", BETA)
    reaches("switch application", "active", BETA)
    beta.kill()
    reaches("focus returns", "active", ALPHA)
    request("configure", key="timeout", value=10)
    reaches("idle", "idle")
    tell("inhibit 8")
    reaches("kept awake", "passive", ALPHA)
    tell("inhibit 4")
    reaches("suspend inhibitor stays idle", "idle")
    tell("inhibit 0")
    tell("Lock")
    reaches("lock", "locked")
    check("extension stays active while locked", enabled())
    tell("Unlock")
    reaches("unlock", "idle")
    tell("sleep 1")
    reaches("sleep", "locked")
    tell("sleep 0")
    tell("Unlock")
    reaches("wake and unlock", "idle")
    daemon.terminate()
    daemon.wait()
    count = len(rows())
    daemon = spawn("daytrace-daemon")
    check("reconnect after service restart", until(lambda: len(rows()) > count))
    for _ in range(20):
        output("gnome-extensions", "disable", UUID)
        output("gnome-extensions", "enable", UUID)
    check("20 disable and enable cycles", until(enabled))
    request("pause")
    count = len(rows())
    time.sleep(12)
    check("pause stops recording", len(rows()) == count)
    check("titles never stored", not any(row[2] for row in rows()))
    check("Shell still running", shell.poll() is None)
finally:
    for process in (shell, daemon, services):
        process.terminate()
    shell.wait(10)
    lines = LOG.read_text(errors="replace").splitlines()
    ours = [line for line in lines if "daytrace" in line.lower()]
    check("no extension errors in the Shell log", not ours, "\n".join(ours[:20]))
    if failed:
        print("\n".join(line for line in lines if line.strip())[-6000:])
sys.exit(bool(failed))
