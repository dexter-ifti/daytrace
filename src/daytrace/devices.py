"""Manual device registry and bounded OpenSSH file retrieval."""

import re
import resource
import subprocess
import tempfile
from pathlib import Path

from .core import Error
from .ipc import request
from .storage import Store, label, now, require
from .transfer import transfer


def host(value):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,126}", label(value)))
    return value


def devices(s: Store, action, name=None, ssh_host=None):
    if action == "add":
        label(name)
        require(s.scalar("SELECT count(*) FROM devices") < 500)
        if ssh_host is not None:
            host(ssh_host)
        require(not s.scalar("SELECT count(*) FROM devices WHERE name=?", name))
        s.db.execute("INSERT INTO devices(name,host) VALUES(?,?)", (name, ssh_host))
    elif action == "remove":
        require(s.db.execute("DELETE FROM devices WHERE name=?", (label(name),)).rowcount)
    elif action == "failed":
        s.db.execute("UPDATE devices SET health='incomplete' WHERE name=?", (label(name),))
    else:
        require(action == "list")
    return s.rows("SELECT * FROM devices ORDER BY name LIMIT 501")


def bind(s, alias, uid, final):
    label(alias)
    row = s.db.execute("SELECT uuid FROM devices WHERE name=?", (alias,)).fetchone()
    require(row and (not row[0] or row[0] == uid))
    require(not s.scalar("SELECT count(*) FROM devices WHERE uuid=? AND name!=?", uid, alias))
    s.db.execute(
        "UPDATE devices SET uuid=?,health=? WHERE name=?",
        (uid, "ok" if final else "partial", alias),
    )
    if final:
        s.db.execute("UPDATE devices SET imported=? WHERE name=?", (now(), alias))


def limit():
    resource.setrlimit(resource.RLIMIT_FSIZE, (16777216, 16777216))


def sync(alias):
    row = next((d for d in request("devices", action="list") if d["name"] == alias), None)
    if not row or not row["host"]:
        raise Error("Register this device with an SSH host first")
    target = host(row["host"])
    try:
        with tempfile.TemporaryDirectory() as root:
            subprocess.run(
                [
                    "sftp",
                    "-q",
                    "-b",
                    "-",
                    "-oBatchMode=yes",
                    "-oStrictHostKeyChecking=yes",
                    "-oConnectTimeout=8",
                    "--",
                    target,
                ],
                input=b"get daytrace-sessions.json events.json\n",
                cwd=root,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=40,
                check=True,
                preexec_fn=limit,
            )
            return transfer("import", str(Path(root) / "events.json"), alias)
    except (OSError, subprocess.SubprocessError, Error) as exc:
        request("devices", action="failed", name=alias)
        raise Error(
            "Sync incomplete. Check known host, export and device identity. Retry safely."
        ) from exc
