import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from .core import DEFAULTS, Error, State, private, private_file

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


def slept() -> int:
    """Milliseconds this boot has spent suspended. The monotonic clock stops, boottime does not."""
    return (time.clock_gettime_ns(time.CLOCK_BOOTTIME) - time.monotonic_ns()) // 1_000_000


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


def checked_settings(db):
    values = DEFAULTS | {k: json.loads(v) for k, v in db.execute("SELECT * FROM settings")}
    require(all(type(values[k]) is type(v) for k, v in DEFAULTS.items()))
    require(0 <= values["retention"] <= 3650 and 10 <= values["timeout"] <= 3600)
    require(type(values.get("last_backup", 0)) is int)
    return values


class Store:
    def __init__(self, path: Path):
        private(path.parent)
        for suffix in ("", "-wal", "-shm", "-journal"):
            file = Path(str(path) + suffix)
            if not suffix or file.exists() or file.is_symlink():
                private_file(file)
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        version = self.scalar("PRAGMA user_version")
        require(version in (0, 1, 2, 3, 4, 5, 6))
        with self.db:
            if version:
                self.db.execute("BEGIN")
            if not version:
                self.db.executescript(SCHEMA)
                self.defaults()
            if version < 2:
                self.db.execute(
                    "ALTER TABLE activity ADD COLUMN state TEXT DEFAULT 'idle' CHECK(state IN ('active','idle','locked','paused','excluded','unknown'))"
                )
                self.db.execute("UPDATE activity SET state='active' WHERE app IS NOT NULL")
                self.db.execute("""CREATE TRIGGER app_state AFTER INSERT ON activity WHEN new.app IS NOT NULL AND new.state!='active'
                    BEGIN UPDATE activity SET state='active' WHERE id=new.id; END""")
                self.db.execute("PRAGMA user_version=2")
            if version < 3:
                self.db.execute("ALTER TABLE projects ADD COLUMN color TEXT DEFAULT '#3584e4'")
                self.db.execute("ALTER TABLE projects ADD COLUMN description TEXT DEFAULT ''")
                self.db.execute("ALTER TABLE projects ADD COLUMN archived INTEGER DEFAULT 0")
                self.db.execute(
                    "CREATE TABLE directories(path TEXT PRIMARY KEY,name TEXT REFERENCES projects(name) ON UPDATE CASCADE ON DELETE CASCADE)"
                )
                self.db.execute(
                    "INSERT INTO directories SELECT path,name FROM projects WHERE path IS NOT NULL"
                )
                self.db.execute("PRAGMA user_version=3")
            if version < 4:
                self.db.execute(
                    "CREATE TABLE devices(name TEXT PRIMARY KEY,host TEXT,uuid TEXT UNIQUE,imported INTEGER,health TEXT DEFAULT 'new')"
                )
                self.db.execute("PRAGMA user_version=4")
            if version < 5:
                self.db.execute(
                    "CREATE TABLE goals(id INTEGER PRIMARY KEY,kind TEXT,minutes INTEGER,target TEXT,notify INTEGER,sent TEXT)"
                )
                self.db.execute("PRAGMA user_version=5")
            if version < 6:
                # SQLite cannot widen a CHECK in place. Dropping the table drops its trigger and indexes.
                columns = "id,start,end,app,title,category,project,source,state"
                for statement in (
                    """CREATE TABLE activity_6(id INTEGER PRIMARY KEY AUTOINCREMENT,start INTEGER,end INTEGER CHECK(end>=start),app TEXT REFERENCES apps(app),title TEXT,category TEXT,project TEXT,source TEXT,
                    state TEXT DEFAULT 'idle' CHECK(state IN ('active','idle','passive','locked','suspended','paused','excluded','unknown')))""",
                    f"INSERT INTO activity_6({columns}) SELECT {columns} FROM activity",
                    "DROP TABLE activity",
                    "ALTER TABLE activity_6 RENAME TO activity",
                    "CREATE UNIQUE INDEX chronological ON activity(start)",
                    "CREATE INDEX activity_end ON activity(end)",
                    """CREATE TRIGGER app_state AFTER INSERT ON activity WHEN new.app IS NOT NULL AND new.state NOT IN ('active','passive')
                    BEGIN UPDATE activity SET state='active' WHERE id=new.id; END""",
                    "PRAGMA user_version=6",
                ):
                    self.db.execute(statement)
            self.db.execute("DELETE FROM activity WHERE start=end")
            require(
                not self.scalar("""SELECT EXISTS(SELECT 1 FROM
                (SELECT start,lag(end) OVER (ORDER BY start) AS prior FROM activity)
                WHERE prior>start)""")
            )
            self.db.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")
        self.current: int | None = None
        self.focus: tuple | None = None
        self.last = 0
        self.tick = -1
        self.slept = slept()
        self.high = self.scalar("SELECT coalesce(max(end),0) FROM activity")

        self.beats: dict[str, tuple[int, int]] = {}
        # Sessions opened by provider hooks: id -> (pid, kernel start time)
        self.attached: dict[str, tuple[int, int]] = {}
        self.paused: tuple[int, int] | None = None

    @contextmanager
    def transaction(self):
        saved = (
            self.current,
            self.focus,
            self.last,
            self.tick,
            self.high,
            self.paused,
            self.beats.copy(),
            self.attached.copy(),
            self.slept,
        )
        try:
            with self.db:
                yield
        except BaseException:
            (
                self.current,
                self.focus,
                self.last,
                self.tick,
                self.high,
                self.paused,
                self.beats,
                self.attached,
                self.slept,
            ) = saved
            raise

    def disconnect(self):
        if self.current is not None:
            self.db.execute("DELETE FROM activity WHERE id=? AND start=end", (self.current,))
        self.current = self.focus = None

    def checkpoint_pause(self, at, tick):
        if self.paused:
            start, t = self.paused
            if at > start >= self.high and abs(at - start - (tick - t)) < 1500:
                self.db.execute(
                    "INSERT INTO activity(start,end,state) VALUES(?,?,'paused')", (start, at)
                )
                self.high = at
            self.paused = None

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
        return checked_settings(self.db)

    def advance(self, at: int, tick: int):
        if self.current is not None:
            elapsed = tick - self.tick
            if 0 <= elapsed <= 30000 and abs(at - self.last - elapsed) < 1500 and at >= self.last:
                self.db.execute("UPDATE activity SET end=? WHERE id=?", (at, self.current))
                self.high = at
            else:
                self.disconnect()
        self.last, self.tick = at, tick

    def wake(self, at: int, tick: int, total: int):
        """Record a suspend the kernel clocks confirm. Anything else stays an unknown gap."""
        asleep, self.slept = total - self.slept, total
        if self.current is None or asleep < 1500:
            return
        awake = tick - self.tick
        if not 0 <= awake <= 30000 or abs(at - self.last - awake - asleep) >= 1500:
            return
        self.disconnect()
        end = min(at, self.high + asleep)
        self.db.execute(
            "INSERT INTO activity(start,end,state) VALUES(?,?,'suspended')", (self.high, end)
        )
        self.high = end

    def backdate(self, at: int, idle: int, app: str | None) -> int:
        """Trim touching foreground time after the last input and return where it now ends."""
        floor = at - idle
        states = "'active'" if app else "'active','unknown','excluded'"
        while at > floor:
            row = self.db.execute(
                f"""SELECT id,start FROM activity WHERE end=? AND start<end AND state IN ({states})
                AND (? IS NULL OR app=?)""",
                (at, app, app),
            ).fetchone()
            if not row:
                break
            at = max(floor, row["start"])
            if at == row["start"]:
                self.db.execute("DELETE FROM activity WHERE id=?", (row["id"],))
            else:
                self.db.execute("UPDATE activity SET end=? WHERE id=?", (at, row["id"]))
        return at

    def stop(self, at: int, tick: int):
        self.advance(at, tick)
        if self.current is not None:
            self.db.execute("DELETE FROM activity WHERE id=? AND start=end", (self.current,))
        self.current = self.focus = None

    def observe(
        self, state: str, app: str | None, title: str | None, at: int, tick: int, idle: int = 0
    ):
        require(state in State and state not in (State.PAUSED, State.SUSPENDED))
        require(type(idle) is int and idle >= 0)
        foreground = state in (State.ACTIVE, State.PASSIVE)
        if foreground:
            label(app, 256)
        else:
            require(app is None and title is None)
        if title is not None:
            label(title, 512)
        if tick <= self.tick:
            return
        cfg = self.settings()
        focus: tuple | None = None
        if state == State.NONE:
            state = State.UNKNOWN
        if cfg["enabled"] and cfg["desktop"]:
            if foreground:
                if self.db.execute("INSERT OR IGNORE INTO apps(app) VALUES(?)", (app,)).rowcount:
                    require(self.scalar("SELECT count(*) FROM apps") <= 5000)
                category, project, excluded = self.db.execute(
                    "SELECT category,CASE WHEN archived=0 THEN project END,excluded FROM apps LEFT JOIN projects ON project=name WHERE app=?",
                    (app,),
                ).fetchone()
                if excluded:
                    state = State.EXCLUDED
                else:
                    focus = (
                        app,
                        title if cfg["titles"] else None,
                        category,
                        project,
                        "rule" if project else None,
                    )
            focus = (*(focus or (None,) * 5), str(state))
        self.advance(at, tick)
        if focus == self.focus and self.current is not None:
            return
        if self.current is not None:
            self.db.execute("DELETE FROM activity WHERE id=? AND end=start", (self.current,))
        self.current = None
        self.focus = focus
        if focus and at >= self.high:
            start = at
            if state in (State.IDLE, State.PASSIVE):
                start = self.backdate(at, idle, focus[0])
            self.db.execute("DELETE FROM activity WHERE start=? AND start=end", (start,))
            self.current = self.db.execute(
                "INSERT INTO activity(start,end,app,title,category,project,source,state) VALUES(?,?,?,?,?,?,?,?)",
                (start, at, *focus),
            ).lastrowid
            self.high = at

    def prune(self, before: int):
        self.db.execute("DELETE FROM activity WHERE end<=?", (before,))
        self.db.execute("UPDATE activity SET start=? WHERE start<?", (before, before))
        self.db.execute("DELETE FROM sessions WHERE end<=?", (before,))
        self.db.execute("UPDATE sessions SET start=? WHERE start<?", (before, before))
        self.db.execute("DELETE FROM events WHERE at<?", (before,))
