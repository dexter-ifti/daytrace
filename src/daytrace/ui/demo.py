"""Synthetic preview isolated from the real service and XDG data."""

from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from ..analytics import midnight
from ..daemon import Service
from ..storage import Store


class Demo:
    def __init__(self):
        self.temp = TemporaryDirectory()
        s = Store(Path(self.temp.name) / "demo.sqlite")
        self.api = Service(s)
        with s.db:
            s.set("enabled", True)
            s.db.execute("INSERT INTO projects(name,path) VALUES('DayTrace','/projects/daytrace')")
            for i in range(8):
                start = midnight(date.today() - timedelta(days=i))
                minute = 8 * 60 + 24 + i * 3
                for app, cat, duration in [
                    ("Builder", "Development", 74 - i * 4),
                    ("Firefox", "Research", 32),
                    ("Console", "Development", 48),
                    ("", "", 14),
                    ("Slack", "Communication", 24),
                    ("Builder", "Development", 57),
                    ("", "", 42),
                    ("Firefox", "Research", 44),
                    ("Console", "Development", 36),
                    ("Builder", "Development", 48 - i * 3),
                    ("Slack", "Communication", 18),
                    ("", "", 9),
                    ("Files", "System utilities", 12),
                    ("Builder", "Development", 38),
                ]:
                    if app:
                        s.db.execute(
                            "INSERT OR IGNORE INTO apps(app,category) VALUES(?,?)", (app, cat)
                        )
                    s.db.execute(
                        "INSERT INTO activity(start,end,app,category,project,source) VALUES(?,?,?,?,?,?)",
                        (
                            start + minute * 60000,
                            start + (minute + duration) * 60000,
                            app or None,
                            cat or None,
                            "DayTrace" if app else None,
                            "manual" if app else None,
                        ),
                    )
                    minute += duration
                for j, (name, m, length) in enumerate(
                    [("Codex", 536, 63), ("Claude Code", 568, 56), ("Codex", 785, 82)]
                ):
                    s.db.execute(
                        "INSERT INTO sessions VALUES(?,?,?,?,?,'exited',0,'DayTrace','explicit','local')",
                        (
                            f"sample-{i}-{j}",
                            "demo",
                            name,
                            start + m * 60000,
                            start + (m + length) * 60000,
                        ),
                    )

    def call(self, op, **d):
        with self.api.s.transaction():
            return self.api.dispatch(dict(v=1, op=op, **d))
