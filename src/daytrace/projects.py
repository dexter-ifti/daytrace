from pathlib import Path

from .storage import Store, label, require


def project(s: Store, name, path, old=None):
    label(name)
    if path is not None:
        require(Path(label(path, 1024)).is_absolute())
    if old is None:
        require(not s.scalar("SELECT count(*) FROM projects WHERE name=?", name))
        s.db.execute("INSERT INTO projects VALUES(?,?)", (name, path))
    else:
        label(old)
        s.db.execute("PRAGMA defer_foreign_keys=ON")
        require(
            s.db.execute(
                "UPDATE projects SET name=?,path=? WHERE name=?", (name, path, old)
            ).rowcount
        )
        for table in ("apps", "activity", "sessions"):
            s.db.execute(f"UPDATE {table} SET project=? WHERE project=?", (name, old))


def assign(s: Store, id, category, project):
    require(
        type(id) is int
        and s.scalar("SELECT count(*) FROM categories WHERE name=?", label(category))
    )
    if project is not None:
        require(s.scalar("SELECT count(*) FROM projects WHERE name=?", label(project)))
    require(
        s.db.execute(
            "UPDATE activity SET category=?,project=?,source='manual' WHERE id=? AND app IS NOT NULL",
            (category, project, id),
        ).rowcount
    )
