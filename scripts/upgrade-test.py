"""Offline upgrade exercise against two trusted commits in a full checkout."""

import datetime as dt
import os
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from daytrace.core import Error
from daytrace.ipc import request
from daytrace.storage import mono


@contextmanager
def running():
    p = subprocess.Popen([Path.home() / ".local/bin/daytrace-daemon"])
    try:
        for _ in range(150):
            assert p.poll() is None
            try:
                status = request("status")
                break
            except Error:
                time.sleep(0.02)
        else:
            raise AssertionError("Service did not start")
        yield status
    finally:
        p.terminate()
        p.wait(5)


def install(tree, *args):
    subprocess.run([sys.executable, tree / "scripts/install.py", *args], check=True)


def exercise(root, commit):
    old = root / "old"
    old.mkdir()
    for key in ("HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR", "XDG_CONFIG_HOME"):
        folder = root / key
        folder.mkdir(mode=0o700)
        os.environ[key] = str(folder)
    archive = subprocess.check_output(["git", "archive", commit])
    subprocess.run(["tar", "-x", "-C", old], input=archive, check=True)
    install(old)
    with running() as status:
        assert not status["settings"]["enabled"]
        request("resume")
        for state, app in [("active", "synthetic"), ("none", None)]:
            time.sleep(0.025)
            request("observe", state=state, app=app, title=None, tick=mono())
        request("pause")
    if commit.startswith("v0.1"):
        install(old, "--uninstall")
        install(Path.cwd())
    else:
        install(Path.cwd(), "--upgrade")
    for cycle in range(2):
        with running() as status:
            assert not status["settings"]["enabled"]
            assert request("doctor")["database"] == "ok"
            day = dt.date.today().isoformat()
            assert (
                request("report", first=day, last=day)["summary"]["apps"]["synthetic"]["duration"]
                > 0
            )
        install(Path.cwd(), "--uninstall")
        if not cycle:
            install(Path.cwd())
    print(commit, "passed")


for ref in ("v0.1.0-rc.1", "bffa3e0", "v0.2.0-rc.4"):
    with tempfile.TemporaryDirectory() as tmp:
        exercise(Path(tmp), ref)
