"""Portable session summaries. No desktop records, paths, arguments or hooks."""

import json
import sys
from itertools import batched
from uuid import UUID

from .core import Error
from .ipc import request
from .privacy import write_file
from .storage import Store, label, now, require

FIELDS = {"id", "device", "agent", "start", "end", "status", "code", "project"}


def portable(s: Store, after: int):
    require(type(after) is int and after >= 0)
    return s.rows(
        """SELECT id,device,agent,start,end,status,code,project,rowid AS cursor FROM sessions
        WHERE origin='local' AND status!='running' AND rowid>? ORDER BY rowid LIMIT 50""",
        after,
    )


def receive(s: Store, records, alias=None, final=False):
    require(type(final) is bool)
    require(isinstance(records, list) and len(records) <= 50)
    own = s.settings()["device"]
    count = 0
    for r in records:
        require(isinstance(r, dict) and set(r) == FIELDS)
        for field in ("id", "device"):
            require(str(UUID(label(r[field], 36))) == r[field])
        require(r["device"] != own)
        label(r["agent"], 64)
        a, b = r["start"], r["end"]
        require(type(a) is type(b) is int and 0 < a <= b <= now() + 300000)
        status, code = r["status"], r["code"]
        require(
            (status in ("interrupted", "ended") and code is None)
            or (
                type(code) is int
                and (
                    (status == "exited" and 0 <= code <= 255)
                    or (status == "signaled" and -127 <= code < 0)
                )
            )
        )
        project = r["project"]
        if project is not None:
            label(project)
        old = s.rows("SELECT * FROM sessions WHERE id=?", r["id"])
        if old:
            if any(old[0][k] != r[k] for k in FIELDS):
                raise Error("Conflicting session identifier")
            continue
        if project:
            s.db.execute("INSERT OR IGNORE INTO projects(name) VALUES(?)", (project,))
            require(s.scalar("SELECT count(*) FROM projects") <= 2000)
        s.db.execute(
            """INSERT INTO sessions VALUES(:id,:device,:agent,:start,:end,:status,:code,:project,'import','remote')""",
            r,
        )
        count += 1
    if alias is not None:
        from .devices import bind

        require(records and all(r["device"] == records[0]["device"] for r in records))
        bind(s, alias, records[0]["device"], final)
    return count


def transfer(action, path, alias=None):
    if action == "export":
        after = 0
        output = []
        while batch := request("portable", after=after):
            for row in batch:
                after = row.pop("cursor")
                output.append(row)
            if len(output) > 20000:
                raise Error("Portable export exceeds 20000 sessions")
        payload = {"version": 1, "sessions": output}
        if path == "-":
            print(json.dumps(payload))
        else:
            write_file(path, payload, "json")
    else:
        if path == "-":
            raw = sys.stdin.buffer.read(16777217)
        else:
            import os
            import stat

            with os.fdopen(
                os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
            ) as stream:
                require(stat.S_ISREG(os.fstat(stream.fileno()).st_mode))
                raw = stream.read(16777217)
        require(len(raw) <= 16777216)
        try:
            from .core import unique

            payload = json.loads(raw, object_pairs_hook=unique)
        except (ValueError, RecursionError) as e:
            raise Error("Invalid JSON") from e
        require(
            isinstance(payload, dict)
            and set(payload) == {"version", "sessions"}
            and type(payload["version"]) is int
            and payload["version"] == 1
        )
        rows = payload["sessions"]
        require(isinstance(rows, list) and len(rows) <= 20000)
        if alias:
            require(
                rows
                and all(
                    isinstance(row, dict) and row.get("device") == rows[0].get("device")
                    for row in rows
                )
            )
        batches = list(batched(rows, 20))
        total = sum(
            request("receive", records=list(batch), alias=alias, final=i == len(batches) - 1)
            for i, batch in enumerate(batches)
        )
        print(f"Imported {total} new sessions")
    return 0
