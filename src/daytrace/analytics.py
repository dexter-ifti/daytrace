from collections import defaultdict
from datetime import date, datetime, time, timedelta

from .storage import Store, label, now, require


def midnight(day: date) -> int:
    return int(datetime.combine(day, time.min).timestamp()) * 1000


def bounds(first: str, last: str) -> tuple[int, int]:
    a, b = date.fromisoformat(label(first, 10)), date.fromisoformat(label(last, 10))
    require(1971 <= a.year <= b.year <= 9998 and 0 <= (b - a).days <= 365)
    return midnight(a), midnight(b + timedelta(days=1))


def union(rows):
    spans: list[list[int]] = []
    for r in rows:
        a, b = r["start"], r["end"]
        if spans and spans[-1][1] >= a:
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    return spans


def metrics(human, sessions):
    apps: dict = defaultdict(lambda: {"duration": 0, "runs": 0})
    cats: dict = defaultdict(int)
    states = dict(idle=0, locked=0, paused=0, excluded=0, unknown=0)
    active = switches = longest = run = overlap = idx = 0
    last = previous = None
    spans = union(sessions)
    for r in human:
        a, b, app = r["start"], r["end"], r["app"]
        if not app:
            states[r.get("state", "idle")] += b - a
            continue
        active += b - a
        cats[r["category"]] += b - a
        apps[app]["duration"] += b - a
        if last != a or app != previous:
            switches += int(last == a)
            apps[app]["runs"] += 1
            run = 0
        run += b - a
        longest = max(run, longest)
        last, previous = b, app
        while idx < len(spans) and spans[idx][1] <= a:
            idx += 1
        j = idx
        while j < len(spans) and spans[j][0] < b:
            overlap += min(b, spans[j][1]) - max(a, spans[j][0])
            j += 1
    return dict(
        active=active,
        **states,
        agents=sum(b - a for a, b in spans),
        overlap=overlap,
        switches=switches,
        rate=round(switches * 3600000 / active, 2) if active else None,
        longest=longest,
        apps=dict(sorted(apps.items(), key=lambda i: -i[1]["duration"])),
        categories=dict(sorted(cats.items(), key=lambda i: -i[1])),
    )


def clip(rows, a, b):
    return [
        r | {"start": max(a, r["start"]), "end": min(b, r["end"])}
        for r in rows
        if r["start"] < b and r["end"] > a and r["end"] > r["start"]
    ]


def waiting(events, a, b):
    start = total = None
    for e in events:
        if e["state"] == "waiting" and start is None:
            start = e["at"]
        if e["state"] == "continued" and start is not None:
            total = (total or 0) + max(0, min(b, e["at"]) - max(a, start))
            start = None
    return total


def activity(s, a, b, grouped=False):
    order = "project,start" if grouped else "start"
    for r in s.db.execute(
        f"""SELECT max(start,?) AS start,min(end,?) AS end,app,category,project,state
        FROM activity WHERE start<? AND end>? AND end>start ORDER BY {order}""",
        (a, b, b, a),
    ):
        yield dict(r)


def report(s: Store, first: str, last: str):
    a, b = bounds(first, last)
    day = date.fromisoformat(last)
    prev = midnight(
        date.fromisoformat(first) - (day - date.fromisoformat(first)) - timedelta(days=1)
    )
    week = [midnight(day - timedelta(days=i)) for i in range(6, -2, -1)]
    lower = min(prev, week[0])
    from itertools import groupby

    stamp = now()
    dense = s.scalar("SELECT count(*) FROM activity WHERE end>? AND start<?", a, b) > 8000
    h = (
        []
        if dense
        else clip(
            s.rows("SELECT * FROM activity WHERE end>? AND start<? ORDER BY start", a, b), a, b
        )
    )
    agents = s.rows(
        "SELECT * FROM sessions WHERE end>=? AND start<? ORDER BY start LIMIT 10001", lower, b
    )
    require(len(agents) <= 10000)
    g = clip(agents, a, b)
    g.extend(r for r in agents if a <= r["start"] == r["end"] < b)
    g.sort(key=lambda r: r["start"])
    budget = 20000
    for r in g:
        events = s.rows(
            "SELECT at,state FROM events WHERE session=? ORDER BY at,rowid LIMIT 10001", r["id"]
        )
        budget -= len(events)
        require(len(events) <= 10000 and budget >= 0)
        r["waiting"] = waiting(events, a, b)
        r["markers"] = [
            e for e in events if a <= e["at"] < b and e["state"] not in ("start", "end")
        ]
    projects = s.rows("SELECT * FROM projects ORDER BY name LIMIT 2001")
    require(len(projects) <= 2000)
    by_app: dict = defaultdict(list)
    by_agent: dict = defaultdict(list)
    for r in h:
        by_app[r["project"]].append(r)
    for r in g:
        by_agent[r["project"]].append(r)
    for p in projects:
        name = p["name"]
        p.update(metrics(by_app[name], by_agent[name]))
    if dense:
        lookup = {p["name"]: p for p in projects}
        for key, group in groupby(activity(s, a, b, True), lambda r: r["project"]):
            if key in lookup:
                lookup[key].update(metrics(group, by_agent[key]))
    rules = s.rows("SELECT * FROM apps ORDER BY app LIMIT 5001")
    categories = [
        r[0] for r in s.db.execute("SELECT name FROM categories ORDER BY rowid LIMIT 501")
    ]
    require(len(rules) <= 5000 and len(categories) <= 500)

    def period(x, y):
        rows = h if x == a and y == b and not dense else activity(s, x, y)
        result = metrics(rows, clip(agents, x, y))
        known = sum(
            result[k] for k in ("idle", "paused", "locked", "excluded", "unknown", "active")
        )
        result["unknown"] += max(0, min(stamp, y) - x - known)
        return result

    return dict(
        start=a,
        end=b,
        dense=dense,
        measured_until=min(stamp, b),
        human=h,
        sessions=g,
        projects=projects,
        summary=period(a, b),
        previous=period(prev, a),
        week=[period(x, y) for x, y in zip(week[:-1], week[1:], strict=True)],
        rules=rules,
        categories=categories,
        settings=s.settings(),
    )
