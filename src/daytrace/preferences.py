from .core import DEFAULTS
from .storage import Store, label, require


def configure(s: Store, key, value):
    require(key in DEFAULTS and key != "enabled" and type(value) is type(DEFAULTS[key]))
    if key == "timeout":
        require(10 <= value <= 3600)
    if key == "retention":
        require(0 <= value <= 3650)
    s.disconnect()
    s.set(key, value)
    if key == "agents" and not value:
        s.db.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")


def rule(s: Store, app, category, project, excluded, past=False):
    label(app, 256)
    label(category)
    require(
        type(excluded) is bool
        and type(past) is bool
        and s.scalar("SELECT count(*) FROM categories WHERE name=?", category)
    )
    if project is not None:
        require(s.scalar("SELECT count(*) FROM projects WHERE name=?", label(project)))
    require(
        s.scalar("SELECT count(*) FROM apps") < 5000
        or s.scalar("SELECT count(*) FROM apps WHERE app=?", app)
    )
    s.disconnect()
    s.db.execute(
        """INSERT INTO apps VALUES(?,?,?,?) ON CONFLICT(app) DO UPDATE SET
        category=excluded.category,project=excluded.project,excluded=excluded.excluded""",
        (app, category, project, excluded),
    )
    if past:
        s.db.execute(
            "UPDATE activity SET category=? WHERE app=? AND source IS NOT 'manual'", (category, app)
        )


def category(s: Store, name):
    label(name, 64)
    require(not s.scalar("SELECT count(*) FROM categories WHERE name=?", name))
    require(s.scalar("SELECT count(*) FROM categories") < 500)
    s.db.execute("INSERT INTO categories VALUES(?)", (name,))
