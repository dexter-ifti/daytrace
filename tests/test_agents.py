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


def test_hook_session_follows_process(store, monkeypatch):
    from daytrace import agents

    clock = [100000]
    monkeypatch.setattr(agents, "mono", lambda: clock[0])
    child = subprocess.Popen(["sleep", "30"])
    try:

        def mark(state, pid=child.pid):
            return agents.handle(store, dict(pid=pid, agent="claude", state=state), clock[0])

        assert mark("opened") and mark("submitted")
        for _ in range(3):
            clock[0] += 10000
            agents.poll(store, clock[0])
        assert store.rows("SELECT agent,start,end,status FROM sessions") == [
            dict(agent="claude", start=100000, end=130000, status="running")
        ]
        # A sleep moves only the wall clock. The process continues as a new session.
        agents.poll(store, clock[0] + 3600000)
        assert store.rows("SELECT start,end,status FROM sessions ORDER BY start") == [
            dict(start=100000, end=130000, status="interrupted"),
            dict(start=3730000, end=3730000, status="running"),
        ]
        clock[0] += 3600000
        store.beats = {k: (clock[0], clock[0]) for k in store.beats}
        child.kill()
        child.wait()
        agents.poll(store, clock[0] + 5000)
        assert store.scalar("SELECT count(*) FROM sessions WHERE status='running'") == 0
        assert not store.attached and not store.beats
        import pytest

        for pid in (child.pid, 1, True, "2"):
            with pytest.raises(agents.Error):
                mark("submitted", pid)
    finally:
        child.kill()
        child.wait()


def test_hook_ignored_while_paused(store):
    import pytest

    from daytrace.agents import Error, handle, poll

    event = dict(pid=os.getpid(), agent="codex", state="opened")
    handle(store, event.copy(), 100)
    store.db.execute("UPDATE sessions SET status='interrupted'")
    store.set("enabled", False)
    poll(store, 200)
    assert not store.attached
    with pytest.raises(Error):
        handle(store, event.copy(), 300)
    assert store.scalar("SELECT count(*) FROM sessions") == 1


def test_hook_command_finds_its_agent(service, tmp_path):
    """The shell between the provider and the hook is skipped and arguments stay private."""
    service()
    request("resume")
    env = {k: v for k, v in os.environ.items() if k != "DAYTRACE_SESSION"}
    script = (
        "import subprocess,sys,time\n"
        "for s in ('opened','submitted'):\n"
        "  subprocess.check_call(['sh','-c',f'{sys.executable} -m daytrace mark {s} --agent claude </dev/null; true'])\n"
        "print('ready',flush=True);sys.stdin.read()"
    )
    p = subprocess.Popen(
        [sys.executable, "-c", script, "private-input"],
        env=env,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
    )
    assert p.stdout.readline() == b"ready\n"
    con = sqlite3.connect(Paths.current().db)
    assert list(con.execute("SELECT agent,status,origin FROM sessions")) == [
        ("claude", "running", "local")
    ]
    assert {r[0] for r in con.execute("SELECT state FROM events")} == {"opened", "submitted"}
    assert "private-input" not in str(list(con.iterdump()))
    con.close()
    p.communicate(b"")


def test_wrapper_runs_without_tracking(service, capfd):
    from daytrace.agents import wrap

    assert wrap("demo", None, ["--", "sh", "-c", "exit 5"]) == 5
    service()
    assert wrap("demo", None, ["--", "sh", "-c", "exit 6"]) == 6
    assert "not recording" in capfd.readouterr().err
    assert request("database", action="stats")["counts"]["sessions"] == 0
