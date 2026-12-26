import os
import pty
import signal
import sqlite3
import subprocess
import sys

from daytrace.core import Paths
from daytrace.ipc import request


def test_children(service):
    service()
    request("resume")
    cmd = [
        sys.executable,
        "-m",
        "daytrace",
        "run",
        "--agent",
        "codex",
        "--project",
        "tool",
        "--",
        sys.executable,
        "-c",
    ]
    p = subprocess.Popen(
        [*cmd, 'import time; print("ready",flush=True);time.sleep(30)'], stdout=subprocess.PIPE
    )
    assert p.stdout.readline() == b"ready\n"
    master, slave = pty.openpty()
    script = 'import subprocess,sys,os;assert os.isatty(0);subprocess.check_call([sys.executable,"-m","daytrace","mark","submitted"]);sys.exit(7)'
    assert subprocess.call([*cmd, script, "private-input"], stdin=slave) == 7
    os.close(slave)
    os.close(master)
    p.send_signal(signal.SIGTERM)
    assert p.wait(3) == 143
    con = sqlite3.connect(Paths.current().db)
    assert sorted(con.execute("select status,code,project from sessions")) == [
        ("exited", 7, "tool"),
        ("signaled", -15, "tool"),
    ]
    assert ("submitted",) in list(con.execute("select state from events"))
    assert "private-input" not in str(list(con.iterdump()))
    con.close()
