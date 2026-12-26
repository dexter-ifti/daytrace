import re
from pathlib import Path

from .storage import Store, label, require


def project(
    s: Store, name, path, old=None, extra=None, color="#3584e4", description="", archived=False
):
    label(name)
    require(type(archived) is bool and re.fullmatch(r"#[0-9a-fA-F]{6}", label(color)))
    if description != "":
        label(description, 512)
    if extra is None:
        extra = []
    require(isinstance(extra, list) and len(extra) <= 15)
    paths = []
    for value in ([path] if path is not None else []) + extra:
        item = Path(label(value, 1024))
        require(item.is_absolute() and ".." not in item.parts)
        canonical = label(str(item.resolve()), 1024)
        require(
            canonical not in paths
            and not s.scalar(
                "SELECT count(*) FROM directories WHERE path=? AND name IS NOT ?", canonical, old
            )
        )
        paths.append(canonical)
    path = paths[0] if paths else None
    require(not s.scalar("SELECT count(*) FROM projects WHERE name=? AND name IS NOT ?", name, old))
    s.disconnect()
    if old is None:
        require(s.scalar("SELECT count(*) FROM projects") < 2000)
        s.db.execute("INSERT INTO projects(name,path) VALUES(?,?)", (name, path))
    else:
        label(old)
        s.db.execute("PRAGMA defer_foreign_keys=ON")
        require(
            s.db.execute(
                "UPDATE projects SET name=?,path=? WHERE name=?", (name, path, old)
            ).rowcount
        )
        s.db.execute("UPDATE goals SET target=? WHERE kind='project' AND target=?", (name, old))
        for table in ("apps", "activity", "sessions"):
            s.db.execute(f"UPDATE {table} SET project=? WHERE project=?", (name, old))
        s.db.execute("DELETE FROM directories WHERE name=?", (name,))
    s.db.execute(
        "UPDATE projects SET color=?,description=?,archived=? WHERE name=?",
        (color, description, archived, name),
    )
    s.db.executemany("INSERT INTO directories VALUES(?,?)", [(p, name) for p in paths])


def assign_agent(s: Store, id, project):
    if project is not None:
        require(s.scalar("SELECT count(*) FROM projects WHERE name=?", label(project)))
    require(
        s.db.execute(
            "UPDATE sessions SET project=?,source='manual' WHERE id=? AND origin='local'",
            (project, label(id)),
        ).rowcount
    )


def assign(s: Store, id, category, project):
    require(
        type(id) is int
        and s.scalar("SELECT count(*) FROM categories WHERE name=?", label(category))
    )
    if project is not None:
        require(s.scalar("SELECT count(*) FROM projects WHERE name=?", label(project)))
    if id == s.current:
        s.disconnect()
    require(
        s.db.execute(
            "UPDATE activity SET category=?,project=?,source='manual' WHERE id=? AND app IS NOT NULL",
            (category, project, id),
        ).rowcount
    )
