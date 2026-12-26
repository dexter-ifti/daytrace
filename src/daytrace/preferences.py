from .core import DEFAULTS
from .storage import Store, label, mono, now, require


def configure(s: Store, key, value):
    require(key in DEFAULTS and key != "enabled" and type(value) is type(DEFAULTS[key]))
    if key == "timeout":
        require(10 <= value <= 3600)
    if key == "retention":
        require(0 <= value <= 3650)
    s.stop(now(), mono())
    s.set(key, value)
    if key == "agents" and not value:
        s.db.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")


def rule(s: Store, app, category, project, excluded):
    label(app, 256)
    label(category)
    require(
        type(excluded) is bool
        and s.scalar("SELECT count(*) FROM categories WHERE name=?", category)
    )
    if project is not None:
        require(s.scalar("SELECT count(*) FROM projects WHERE name=?", label(project)))
    s.stop(now(), mono())
    s.db.execute(
        """INSERT INTO apps VALUES(?,?,?,?) ON CONFLICT(app) DO UPDATE SET
        category=excluded.category,project=excluded.project,excluded=excluded.excluded""",
        (app, category, project, excluded),
    )


def category(s: Store, name):
    label(name, 64)
    require(not s.scalar("SELECT count(*) FROM categories WHERE name=?", name))
    s.db.execute("INSERT INTO categories VALUES(?)", (name,))
