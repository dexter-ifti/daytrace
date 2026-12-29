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


STATES = ("idle", "passive", "locked", "suspended", "paused", "excluded", "unknown")


def metrics(human, sessions):
    apps: dict = defaultdict(lambda: {"duration": 0, "runs": 0})
    cats: dict = defaultdict(int)
    states = dict.fromkeys(STATES, 0)
    active = switches = longest = run = overlap = idx = 0
    continuous = streak = 0
    last = previous = None
    spans = union(sessions)
    for r in human:
        a, b, app = r["start"], r["end"], r["app"]
        state = r.get("state", "active" if app else "idle")
        if state != "active":
            states[state] += b - a
            continue
        streak = (streak if last == a else 0) + b - a
        continuous = max(continuous, streak)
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
        continuous=continuous,
        mean_run=active // sum(x["runs"] for x in apps.values()) if active else None,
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
    return phases(events, a, b)["waiting"]


def phases(events, a, b):
    totals: dict = {"waiting": None, "executing": None}
    current = None
    start = 0
    for e in events:
        state = e["state"]
        if state in totals:
            if current is not None and current != state:
                current = None
                continue
            if current is None:
                current, start = state, e["at"]
        elif state in ("continued", "finished"):
            if current and (current == "waiting") == (state == "continued"):
                totals[current] = (totals[current] or 0) + max(0, min(b, e["at"]) - max(a, start))
            current = None
        elif state in ("interrupted", "failure", "closed"):
            current = None
    totals["unknown"] = b - a - sum(x or 0 for x in totals.values())
    return totals


def activity(s, a, b, grouped=False):
    order = "project,activity.start" if grouped else "activity.start"
    for r in s.db.execute(
        f"""SELECT max(start,?) AS start,min(end,?) AS end,app,category,project,state
        FROM activity WHERE start<? AND end>? AND end>start AND start>=coalesce((SELECT max(start) FROM activity WHERE start<=?),?) ORDER BY {order}""",
        (a, b, b, a, a, a),
    ):
        yield dict(r)


def patterns(rows, sessions, first, last, top):
    days: dict = {}
    hours = [0] * 24
    weekdays = [0] * 7
    day = first
    while day <= last:
        days[str(day)] = dict(active=0, overlap=0, apps={}, observed=0)
        day += timedelta(days=1)
    spans = union(sessions)
    idx = 0
    for r in rows:
        t = r["start"]
        while t < r["end"]:
            local = datetime.fromtimestamp(t / 1000)
            end = min(r["end"], t + 3600000 - (local.minute * 60 + local.second) * 1000 - t % 1000)
            day = local.date()
            slot = days[str(day)]
            n = end - t
            if r["state"] in ("idle", "passive", "active"):
                slot["observed"] += n
            if r["state"] == "active":
                slot["active"] += n
                if r["app"] in top:
                    apps = slot["apps"]
                    apps[r["app"]] = apps.get(r["app"], 0) + n
                hours[local.hour] += n
                weekdays[day.weekday()] += n
                while idx < len(spans) and spans[idx][1] <= t:
                    idx += 1
                j = idx
                while j < len(spans) and spans[j][0] < end:
                    slot["overlap"] += min(end, spans[j][1]) - max(t, spans[j][0])
                    j += 1
            t = end
    return dict(days=days, hours=hours, weekdays=weekdays)


def trends(days, period, app=None):
    groups: dict = defaultdict(int)
    for key, row in days.items():
        d = date.fromisoformat(key)
        bucket = {"Day": key, "Week": str(d - timedelta(days=d.weekday())), "Month": key[:7]}[
            period
        ]
        groups[bucket] += row["apps"].get(app, 0) if app else row["active"]
    return groups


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
    # Time before the first retained observation was never tracked, so it is not a gap.
    since = s.scalar("SELECT coalesce(min(start),?) FROM activity", stamp)
    # Only the immediate predecessor can cross the lower bound.
    lo = s.scalar("SELECT coalesce(max(start),?) FROM activity WHERE start<=?", a, a)
    dense = (
        s.scalar(
            "SELECT count(*) FROM (SELECT 1 FROM activity WHERE start>=? AND start<? AND end>? LIMIT 8001)",
            lo,
            b,
            a,
        )
        > 8000
    )
    h = (
        []
        if dense
        else clip(
            s.rows(
                "SELECT * FROM activity WHERE start>=? AND start<? AND end>? ORDER BY start",
                lo,
                b,
                a,
            ),
            a,
            b,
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
        r.update(phases(events, r["start"], r["end"]))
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
    directories: dict = defaultdict(list)
    for path, name in s.db.execute("SELECT path,name FROM directories ORDER BY rowid"):
        directories[name].append(path)
    weekly: dict = defaultdict(int)
    for r in activity(s, week[0], b) if projects else ():
        if r["state"] == "active":
            weekly[r["project"]] += r["end"] - r["start"]
    for p in projects:
        name = p["name"]
        p["directories"] = directories[name]
        p["weekly"] = weekly[name]
        p.update(metrics(by_app[name], by_agent[name]))
    if dense and projects:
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
        known = result["active"] + sum(result[k] for k in STATES)
        result["unknown"] += max(0, min(stamp, y) - max(since, x) - known)
        return result

    from .goals import progress

    summary = period(a, b)
    patterns_data = patterns(
        activity(s, a, b) if dense else h,
        g,
        date.fromisoformat(first),
        day,
        set(list(summary["apps"])[:12]),
    )
    return dict(
        goals=progress(s, day),
        patterns=patterns_data,
        last_marker=s.scalar("SELECT max(at) FROM events WHERE state NOT IN ('start','end')"),
        start=a,
        end=b,
        dense=dense,
        measured_from=max(a, min(since, stamp, b)),
        measured_until=min(stamp, b),
        human=h,
        sessions=g,
        projects=projects,
        summary=summary,
        previous=period(prev, a),
        week=[period(x, y) for x, y in zip(week[:-1], week[1:], strict=True)],
        rules=rules,
        categories=categories,
        settings=s.settings(),
    )
