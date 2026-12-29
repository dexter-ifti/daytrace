import csv
import json
import os
import subprocess
import uuid

from .analytics import bounds
from .core import Error
from .storage import Store, require


def delete(s: Store, confirm, first=None, last=None):
    if first is None and last is None:
        require(confirm == "DELETE ALL")
        s.disconnect()
        for table in (
            "goals",
            "devices",
            "events",
            "sessions",
            "activity",
            "apps",
            "projects",
            "categories",
            "settings",
            "sqlite_sequence",
        ):
            s.db.execute(f"DELETE FROM {table}")
        s.defaults()
        s.high = 0
        s.paused = None
        s.beats.clear()
        s.attached.clear()
        return
    a, b = bounds(first, last)
    require(confirm == "DELETE RANGE")
    s.disconnect()
    s.paused = None
    # Keep independent fragments. A truncated process has no observed exit.
    s.db.execute(
        """INSERT INTO activity(start,end,app,title,category,project,source,state)
        SELECT ?,end,app,title,category,project,source,state FROM activity WHERE start<? AND end>?""",
        (b, a, b),
    )
    for r in s.rows("SELECT id FROM sessions WHERE start<? AND end>?", a, b):
        sid = str(uuid.uuid4())
        s.db.execute(
            """INSERT INTO sessions SELECT ?,device,agent,?,end,status,code,project,source,origin
            FROM sessions WHERE id=?""",
            (sid, b, r["id"]),
        )
        s.db.execute("UPDATE events SET session=? WHERE session=? AND at>=?", (sid, r["id"], b))
    s.db.execute("DELETE FROM events WHERE at>=? AND at<?", (a, b))
    s.db.execute(
        "UPDATE sessions SET status='interrupted',code=NULL WHERE start<? AND end>?", (a, a)
    )
    for table in ("sessions", "activity"):
        s.db.execute(f"DELETE FROM {table} WHERE start>=? AND start<? AND end<=?", (a, b, b))
        s.db.execute(f"UPDATE {table} SET start=? WHERE start>=? AND start<?", (b, a, b))
        s.db.execute(f"UPDATE {table} SET end=? WHERE start<? AND end>?", (a, a, a))
    s.high = s.scalar("SELECT coalesce(max(end),0) FROM activity")


def history(s: Store, first, last):
    a, b = bounds(first, last)
    out = []
    for table in ("activity", "sessions"):
        rows = s.rows(
            f"SELECT * FROM {table} WHERE start<? AND end>=? ORDER BY start LIMIT 20001", b, a
        )
        if len(rows) > 20000:
            raise Error("Select a shorter period")
        for r in rows:
            if r["end"] == a and r["start"] < a:
                continue
            r["kind"] = table
            r["start"] = max(a, r["start"])
            r["end"] = min(b, r["end"])
            if r["start"] < r["end"] or a <= r["start"] < b:
                out.append(r)
    events = s.rows("SELECT * FROM events WHERE at>=? AND at<? LIMIT 20001", a, b)
    require(len(events) <= 20000)
    return out + [r | {"kind": "event"} for r in events]


def write_file(path, rows, fmt):
    require(fmt in ("csv", "json"))
    try:
        fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_EXCL, 0o600)
    except OSError as e:
        raise Error("Choose a new file in a writable directory.") from e
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        if fmt == "json":
            json.dump(rows, f, indent=2)
        else:
            writer = csv.DictWriter(f, fieldnames=sorted({"kind"}.union(*(r.keys() for r in rows))))
            writer.writeheader()
            for row in rows:
                writer.writerow(
                    {
                        k: "'" + v
                        if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                        else v
                        for k, v in row.items()
                    }
                )


def startup(enabled=None):
    verb = "is-enabled" if enabled is None else "enable" if enabled else "disable"
    cmd = ["systemctl", "--user", verb, "daytrace.service"]
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=4)
    except (OSError, subprocess.TimeoutExpired) as exc:
        if enabled is None:
            return "Unavailable"
        raise Error("User service manager unavailable") from exc
    if enabled is not None and p.returncode:
        raise Error("Could not change startup. Check user service installation.")
    return p.stdout.decode().strip() or "Unavailable"
