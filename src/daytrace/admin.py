"""Private, daemon-owned snapshots and deliberately gated restore."""

import os
import sqlite3
import uuid
from contextlib import closing
from pathlib import Path

from .core import Error, private
from .storage import Store, checked_settings, now, require

VERSION = 6


def location(s):
    return Path(s.scalar("SELECT file FROM pragma_database_list WHERE name='main'"))


def backup(s, prefix="manual"):
    directory = location(s).parent / "backups"
    private(directory)
    name = f"{prefix}-{now()}-{uuid.uuid4().hex}.sqlite"
    target = directory / name
    require(not s.db.in_transaction)
    target.touch(mode=0o600, exist_ok=False)
    try:
        with closing(sqlite3.connect(target)) as copy:
            s.db.backup(copy)
            require(copy.execute("PRAGMA quick_check").fetchone()[0] == "ok")
    except Exception:
        target.unlink(missing_ok=True)
        raise
    return name


def restore(s, name, confirm):
    import re

    require(
        confirm == "RESTORE"
        and isinstance(name, str)
        and re.fullmatch(r"(manual|daily|before)-[0-9]+-[a-f0-9]{32}\.sqlite", name)
    )
    directory = location(s).parent / "backups"
    private(directory)
    source = directory / name
    info = source.lstat()
    require(
        source.is_file()
        and not source.is_symlink()
        and info.st_uid == os.getuid()
        and info.st_nlink == 1
        and not info.st_mode & 0o077
    )
    require(not s.settings()["enabled"] and not s.db.in_transaction)
    with closing(sqlite3.connect(source.as_uri() + "?immutable=1", uri=True)) as src:
        src.execute("PRAGMA trusted_schema=OFF")
        require(src.execute("PRAGMA user_version").fetchone()[0] == VERSION)
        schema = "SELECT type,name,sql FROM sqlite_master ORDER BY type,name"
        require(list(src.execute(schema)) == list(map(tuple, s.db.execute(schema))))
        require(src.execute("PRAGMA integrity_check").fetchone()[0] == "ok")
        require(not src.execute("PRAGMA foreign_key_check").fetchone())
        require(
            not src.execute(
                "SELECT 1 FROM (SELECT start,lag(end) OVER (ORDER BY start) AS prior FROM activity) WHERE start<prior"
            ).fetchone()
        )
        checked_settings(src)
        safety = backup(s, "before")
        # Prepare the entire paused image before the atomic SQLite copy.
        import tempfile

        with tempfile.TemporaryDirectory(dir=directory) as root:
            with closing(sqlite3.connect(Path(root) / "restore")) as staged:
                src.backup(staged)
                staged.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")
                staged.executemany(
                    "INSERT OR REPLACE INTO settings VALUES(?,'false')",
                    [(k,) for k in ("enabled", "automatic_backups")],
                )
                staged.commit()
                staged.backup(s.db)
    s.beats.clear()
    s.attached.clear()
    s.paused = s.current = s.focus = None
    s.high = s.scalar("SELECT coalesce(max(end),0) FROM activity")
    return dict(recovery=safety, paused=True)


def administer(s: Store, action, name=None, confirm=None):
    if action == "backup":
        return dict(backup=backup(s))
    if action == "restore":
        return restore(s, name, confirm)
    if action == "validate":
        return dict(
            integrity=s.scalar("PRAGMA integrity_check") == "ok",
            references=not s.db.execute("PRAGMA foreign_key_check").fetchone(),
        )
    if action in ("auto-on", "auto-off"):
        s.set("automatic_backups", action == "auto-on")
        return dict(automatic=action == "auto-on")
    if action == "backups":
        folder = location(s).parent / "backups"
        private(folder)
        return sorted(p.name for p in folder.glob("*.sqlite") if not p.is_symlink())[:500]
    if action == "retention":
        days = s.settings()["retention"]
        cutoff = now() - days * 86400000 if days else 0
        return {
            t: dict(
                remove=s.scalar(f"SELECT count(*) FROM {t} WHERE end<=?", cutoff),
                trim=s.scalar(f"SELECT count(*) FROM {t} WHERE start<? AND end>?", cutoff, cutoff),
            )
            for t in ("activity", "sessions")
        }
    if action == "stats":
        path = location(s)
        return dict(
            schema=s.scalar("PRAGMA user_version"),
            latest=VERSION,
            bytes=sum(
                p.stat().st_size
                for p in (path, Path(str(path) + "-wal"), Path(str(path) + "-shm"))
                if p.exists()
            ),
            counts={
                t: s.scalar(f"SELECT count(*) FROM {t}")
                for t in ("activity", "sessions", "events", "projects")
            },
        )
    raise Error("Unknown administration action")
