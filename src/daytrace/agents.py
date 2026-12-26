"""Version 1 process and explicit marker adapters. No stream redirection."""

import os
import signal
import subprocess
import sys
import uuid
from pathlib import Path

from .core import Error, log
from .ipc import request
from .storage import Store, label, mono, require

MARKERS = (
    "submitted",
    "stopped",
    "waiting",
    "continued",
    "executing",
    "finished",
    "opened",
    "closed",
    "interrupted",
    "failure",
    "tool_start",
    "tool_end",
    "tool_failed",
)


def handle(s: Store, d: dict, at: int):
    cfg = s.settings()
    if not (cfg["enabled"] and cfg["agents"]):
        raise Error("Tracking paused or agent integration disabled")
    sid = label(d.pop("id"), 36)
    require(str(uuid.UUID(sid)) == sid)
    state = d.pop("state")
    if state == "start":
        agent = label(d.pop("agent"), 64)
        project = d.pop("project")
        source = "explicit" if project else None
        if "directory" in d:
            directory = Path(label(d.pop("directory"), 1024))
            require(directory.is_absolute() and project is None and ".." not in directory.parts)
            directory = directory.resolve()
            matches = [
                (len(path), name)
                for path, name in s.db.execute(
                    "SELECT directories.path,name FROM directories JOIN projects USING(name) WHERE archived=0 AND directories.path IS NOT NULL"
                )
                if directory.is_relative_to(path)
            ]
            if matches:
                project, source = max(matches)[1], "directory"
        require(not d)
        existing = s.db.execute(
            "SELECT agent,project,origin,status FROM sessions WHERE id=?", (sid,)
        ).fetchone()
        if existing:
            require(tuple(existing) == (agent, project, "local", "running"))
            return True
        if project is not None:
            label(project)
            s.db.execute("INSERT OR IGNORE INTO projects(name) VALUES(?)", (project,))
            require(s.scalar("SELECT count(*) FROM projects") <= 2000)
        s.db.execute(
            "INSERT INTO sessions VALUES(?,?,?,?,?,'running',NULL,?,?,'local')",
            (sid, cfg["device"], agent, at, at, project, source),
        )
    else:
        require(state in (*MARKERS, "beat", "end"))
        code = d.pop("code") if state == "end" else None
        require(not d and (state != "end" or type(code) is int and -127 <= code <= 255))
        row = s.db.execute(
            "SELECT end FROM sessions WHERE id=? AND status='running' AND origin='local'", (sid,)
        ).fetchone()
        if not row:
            if state == "end" and s.scalar(
                "SELECT count(*) FROM sessions WHERE id=? AND origin='local' AND code=?", sid, code
            ):
                return True
            raise Error("Session no longer tracked")
        last, tick = s.beats.get(sid, (at, mono()))
        if not 0 <= at - row[0] <= 30000 or abs(at - last - (mono() - tick)) >= 1500:
            s.beats.pop(sid, None)
            s.db.execute("UPDATE sessions SET status='interrupted' WHERE id=?", (sid,))
            return False
        status = "running" if code is None else "signaled" if code < 0 else "exited"
        s.db.execute(
            "UPDATE sessions SET end=?,code=?,status=? WHERE id=?", (at, code, status, sid)
        )
    if state == "end":
        s.beats.pop(sid, None)
    else:
        s.beats[sid] = (at, mono())
    if state != "beat":
        s.db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?)", (sid, at, state))
    return True


def marker(state):
    if sid := os.getenv("DAYTRACE_SESSION"):
        try:
            request("agent", id=sid, state=state)
        except Error as e:
            log("marker_unavailable", e)
    return 0


def wrap(agent, project, command, directory=False):
    if not command or command[0] != "--" or len(command) < 2:
        raise Error("Expected -- COMMAND [ARGS]")
    sid = str(uuid.uuid4())
    request(
        "agent",
        id=sid,
        state="start",
        agent=agent,
        project=project,
        **({"directory": os.getcwd()} if directory else {}),
    )
    tracking = True

    def send(state, **extra):
        nonlocal tracking
        if tracking:
            try:
                tracking = request("agent", id=sid, state=state, **extra)
            except Error as e:
                log("session_update_failed", e)
                tracking = state == "beat"

    group = not any(os.isatty(fd) for fd in (0, 1, 2))
    try:
        child = subprocess.Popen(
            command[1:], env={**os.environ, "DAYTRACE_SESSION": sid}, start_new_session=group
        )
    except OSError as exc:
        code = 127 if isinstance(exc, FileNotFoundError) else 126
        print("Could not launch agent", file=sys.stderr)
        send("end", code=code)
        return code

    def forward(sig, frame):
        try:
            os.kill(-child.pid if group else child.pid, sig)
        except ProcessLookupError:
            return

    handlers = {
        sig: signal.signal(sig, forward)
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT)
    }
    try:
        while True:
            try:
                code = child.wait(timeout=10)
                break
            except subprocess.TimeoutExpired:
                send("beat")
    finally:
        for sig, old in handlers.items():
            signal.signal(sig, old)
        if child.poll() is None:
            child.kill()
            child.wait()
    send("end", code=code)
    return code if code >= 0 else 128 - code
