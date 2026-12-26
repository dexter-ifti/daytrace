import json
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any

from .core import DEFAULTS, Error, State, private

CATEGORIES = (
    "Uncategorized",
    "Development",
    "Research",
    "Communication",
    "Meetings",
    "Entertainment",
    "System utilities",
)
SCHEMA = """
BEGIN;
CREATE TABLE settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE categories(name TEXT PRIMARY KEY);
CREATE TABLE projects(name TEXT PRIMARY KEY,path TEXT UNIQUE);
CREATE TABLE apps(app TEXT PRIMARY KEY,category TEXT DEFAULT 'Uncategorized' REFERENCES categories(name),project TEXT REFERENCES projects(name),excluded INTEGER DEFAULT 0);
CREATE TABLE activity(id INTEGER PRIMARY KEY AUTOINCREMENT,start INTEGER,end INTEGER CHECK(end>=start),app TEXT REFERENCES apps(app),title TEXT,category TEXT,project TEXT,source TEXT);
CREATE UNIQUE INDEX chronological ON activity(start);
CREATE INDEX activity_end ON activity(end);
CREATE TABLE sessions(id TEXT PRIMARY KEY,device TEXT,agent TEXT,start INTEGER,end INTEGER CHECK(end>=start),status TEXT,code INTEGER,project TEXT,source TEXT,origin TEXT);
CREATE INDEX session_end ON sessions(end);
CREATE TABLE events(session TEXT REFERENCES sessions(id) ON DELETE CASCADE,at INTEGER,state TEXT,PRIMARY KEY(session,at,state));
PRAGMA user_version=1;
"""


def now() -> int:
    return time.time_ns() // 1_000_000


def mono() -> int:
    return time.monotonic_ns() // 1_000_000


def require(ok: object):
    if not ok:
        raise Error("Invalid request or value")


def label(value: Any, size: int = 128) -> str:
    require(
        isinstance(value, str)
        and 0 < len(value) <= size
        and value.isprintable()
        and value.strip() == value
    )
    return value


class Store:
    def __init__(self, path: Path):
        private(path.parent)
        require(not path.is_symlink())
        path.touch(mode=0o600, exist_ok=True)
        path.chmod(0o600)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        version = self.scalar("PRAGMA user_version")
        require(version in (0, 1))
        with self.db:
            if not version:
                self.db.executescript(SCHEMA)
                self.defaults()
            self.db.execute("DELETE FROM activity WHERE start=end")
            self.db.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")
        self.current: int | None = None
        self.focus: tuple | None = None
        self.last = 0
        self.tick = -1
        self.high = self.scalar("SELECT coalesce(max(end),0) FROM activity")

    def defaults(self):
        self.db.executemany("INSERT INTO categories VALUES(?)", [(c,) for c in CATEGORIES])
        self.set("device", str(uuid.uuid4()))

    def scalar(self, q: str, *args):
        return self.db.execute(q, args).fetchone()[0]

    def rows(self, q: str, *args) -> list[dict]:
        return [dict(r) for r in self.db.execute(q, args)]

    def set(self, key: str, value: Any):
        self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, json.dumps(value)))

    def settings(self) -> dict:
        return DEFAULTS | {k: json.loads(v) for k, v in self.db.execute("SELECT * FROM settings")}

    def advance(self, at: int, tick: int):
        if self.current is not None:
            elapsed = tick - self.tick
            if 0 <= elapsed <= 30000 and abs(at - self.last - elapsed) < 1500 and at >= self.last:
                self.db.execute("UPDATE activity SET end=? WHERE id=?", (at, self.current))
                self.high = at
            else:
                self.current = None
        self.last, self.tick = at, tick

    def stop(self, at: int, tick: int):
        self.advance(at, tick)
        if self.current is not None:
            self.db.execute("DELETE FROM activity WHERE id=? AND start=end", (self.current,))
        self.current = self.focus = None

    def observe(self, state: str, app: str | None, title: str | None, at: int, tick: int):
        require(state in State)
        if state == State.ACTIVE:
            label(app, 256)
        else:
            require(app is None and title is None)
        if title is not None:
            label(title, 512)
        if tick <= self.tick:
            return
        cfg = self.settings()
        focus = None
        if cfg["enabled"] and cfg["desktop"]:
            if state == State.ACTIVE:
                self.db.execute("INSERT OR IGNORE INTO apps(app) VALUES(?)", (app,))
                category, project, excluded = self.db.execute(
                    "SELECT category,project,excluded FROM apps WHERE app=?", (app,)
                ).fetchone()
                if not excluded:
                    focus = (
                        app,
                        title if cfg["titles"] else None,
                        category,
                        project,
                        "rule" if project else None,
                    )
            if state == State.IDLE:
                focus = (None,) * 5
        self.advance(at, tick)
        if focus == self.focus and self.current is not None:
            return
        if self.current is not None:
            self.db.execute("DELETE FROM activity WHERE id=? AND end=start", (self.current,))
        self.current = None
        self.focus = focus
        if focus and at >= self.high:
            self.db.execute("DELETE FROM activity WHERE start=? AND start=end", (at,))
            self.current = self.db.execute(
                "INSERT INTO activity(start,end,app,title,category,project,source) VALUES(?,?,?,?,?,?,?)",
                (at, at, *focus),
            ).lastrowid
            self.high = at

    def prune(self, before: int):
        self.db.execute("DELETE FROM activity WHERE end<=?", (before,))
        self.db.execute("UPDATE activity SET start=? WHERE start<?", (before, before))
        self.db.execute("DELETE FROM sessions WHERE end<=?", (before,))
        self.db.execute("UPDATE sessions SET start=? WHERE start<?", (before, before))
        self.db.execute("DELETE FROM events WHERE at<?", (before,))
