"""Opt-in thresholds for completed observations."""

from datetime import date, timedelta

from .analytics import activity, metrics, midnight
from .storage import Store, label, require


def goals(s: Store, action="list", kind=None, minutes=None, target=None, notify=False, id=None):
    if action == "add":
        require(type(minutes) is int and 1 <= minutes <= 10080 and type(notify) is bool)
        require(kind in ("category", "limit", "project", "continuous"))
        if kind == "project":
            require(s.scalar("SELECT count(*) FROM projects WHERE name=?", label(target)))
        elif kind == "continuous":
            require(target is None)
        else:
            require(s.scalar("SELECT count(*) FROM categories WHERE name=?", label(target)))
        require(s.scalar("SELECT count(*) FROM goals") < 32)
        s.db.execute(
            "INSERT INTO goals(kind,minutes,target,notify) VALUES(?,?,?,?)",
            (kind, minutes, target, notify),
        )
    elif action == "remove":
        require(type(id) is int and s.db.execute("DELETE FROM goals WHERE id=?", (id,)).rowcount)
    else:
        require(action == "list")
    return progress(s, date.today())


def progress(s, day, claim=False):
    result = s.rows("SELECT * FROM goals ORDER BY id")
    if not result:
        return []
    monday = day - timedelta(days=day.weekday())
    end = midnight(day + timedelta(days=1))
    daily = metrics(activity(s, midnight(day), end), [])
    totals: dict = {}
    if any(r["kind"] == "project" for r in result):
        for row in activity(s, midnight(monday), end):
            if row["state"] == "active":
                project = row["project"]
                totals[project] = totals.get(project, 0) + row["end"] - row["start"]
    for r in result:
        kind = r["kind"]
        r["value"] = (
            daily["continuous"]
            if kind == "continuous"
            else (totals if kind == "project" else daily["categories"]).get(r["target"], 0)
        )
        period = str(monday if kind == "project" else day)
        reached = r["value"] >= r["minutes"] * 60000
        r["alert"] = bool(claim and reached and r["notify"] and (r["sent"] or "") < period)
        if r["alert"]:
            s.db.execute("UPDATE goals SET sent=? WHERE id=?", (period, r["id"]))
    return result
