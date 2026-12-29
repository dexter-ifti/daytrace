import datetime as dt
import os
import time

from daytrace.analytics import bounds, midnight, report, waiting
from daytrace.projects import assign, project


def test_overlap(store):
    d = dt.date(2025, 2, 1)
    t = midnight(d)
    m = 60000
    for _i, (a, b, app) in enumerate(
        [(-60, 30, "A"), (30, 60, "A"), (60, 120, "B"), (120, 130, None)]
    ):
        if app:
            store.db.execute("INSERT OR IGNORE INTO apps(app) VALUES(?)", (app,))
        store.db.execute(
            "INSERT INTO activity(start,end,app,category) VALUES(?,?,?,'Research')",
            (t + a * m, t + b * m, app),
        )
    for i, (a, b) in enumerate([(75, 135), (80, 100)]):
        store.db.execute(
            "INSERT INTO sessions(id,start,end,status) VALUES(?,?,?,'interrupted')",
            (str(i), t + a * m, t + b * m),
        )
    project(store, "test", "/work")
    assign(store, 1, "Research", "test")
    project(store, "renamed", None, "test")
    result = report(store, str(d), str(d))
    assert result["projects"][0]["active"] == 30 * m
    r = result["summary"]
    assert [r[k] // m for k in ("active", "idle", "agents", "overlap", "longest")] == [
        120,
        10,
        60,
        45,
        60,
    ]
    assert r["apps"]["A"] == {"runs": 1, "duration": 60 * m}
    assert r["categories"] == {"Research": 120 * m}
    assert r["switches"] == 1 and r["rate"] == 0.5
    assert result["previous"]["active"] == result["week"][-2]["active"] == 60 * m


def test_dates():
    old = os.environ.get("TZ")
    try:
        os.environ["TZ"] = "America/New_York"
        time.tzset()
        for day, hours in [("2025-03-09", 23), ("2025-11-02", 25)]:
            a, b = bounds(day, day)
            assert b - a == hours * 3600000
    finally:
        if old is None:
            del os.environ["TZ"]
        else:
            os.environ["TZ"] = old
        time.tzset()
    events = [dict(at=1, state="waiting"), dict(at=8, state="continued")]
    assert waiting(events, 3, 10) == 5
    assert waiting(events[:1], 0, 10) is None


def test_directory(store):
    import uuid

    from daytrace.agents import handle

    project(store, "base", "/work")
    project(store, "nested", "/work/x")
    for path, expected in [("/work/x/src", "nested"), ("/workers", None)]:
        sid = str(uuid.uuid4())
        handle(store, dict(state="start", id=sid, agent="cli", directory=path, project=None), 100)
        assert store.scalar("SELECT project FROM sessions WHERE id=?", sid) == expected


def test_dense_report(store):
    day = "2025-06-01"
    start, _ = bounds(day, day)
    store.db.execute("INSERT INTO apps(app) VALUES('editor')")
    store.db.executemany(
        "INSERT INTO activity(start,end,app,category) VALUES(?,?,'editor','Research')",
        [(start + i, start + i + 1) for i in range(8001)],
    )
    result = report(store, day, "2025-06-30")
    assert result["dense"] and not result["human"]
    assert result["summary"]["active"] == 8001
    assert result["summary"]["apps"]["editor"]["runs"] == 1


def test_patterns():
    from daytrace.analytics import patterns, trends

    d = dt.date(2025, 1, 31)
    t = midnight(d + dt.timedelta(days=1))
    p = patterns(
        [dict(start=t - 1200, end=t + 500, state="active", app="A")],
        [dict(start=t - 700, end=t + 50)],
        d,
        d + dt.timedelta(days=1),
        {"A"},
    )
    assert p["hours"][23] == 1200 and p["hours"][0] == 500
    assert sum(r["overlap"] for r in p["days"].values()) == 750
    assert list(trends(p["days"], "Month", "A").values()) == [1200, 500]
    assert sum(p["weekdays"]) == 1700


def test_project_aliases(store, tmp_path):
    import uuid

    import pytest

    from daytrace.agents import handle
    from daytrace.core import Error
    from daytrace.projects import assign_agent

    real = tmp_path / "real"
    real.mkdir()
    alias = tmp_path / "alias"
    alias.symlink_to(real)
    project(store, "P", str(alias), extra=["/other"])
    with pytest.raises(Error):
        project(store, "duplicate", str(real))
    sid = str(uuid.uuid4())
    handle(store, dict(id=sid, state="start", agent="demo", project=None, directory=str(real)), 1)
    project(store, "New", str(real), "P", archived=True)
    assert store.scalar("select project from sessions") == "New"
    assign_agent(store, sid, None)
    assert store.scalar("select source from sessions") == "manual"
    handle(
        store,
        dict(id=str(uuid.uuid4()), state="start", agent="demo", project=None, directory=str(real)),
        10,
    )
    assert store.scalar("select count(project) from sessions") == 0


def test_index_lower_bound_crossing(store):
    day = "2025-02-01"
    a, b = bounds(day, day)
    for x, y in [(a - 20, a - 15), (a - 10, a + 5), (a + 10, b + 50)]:
        store.db.execute("INSERT INTO activity(start,end) VALUES(?,?)", (x, y))
    d = report(store, day, day)
    assert d["summary"]["idle"] == b - a - 5
    assert d["summary"]["unknown"] == 5
    assert d["previous"]["idle"] == 15


def test_untracked_time_is_not_a_gap(store, monkeypatch):
    from daytrace.timeline import gaps

    day = "2025-02-01"
    a, b = bounds(day, day)
    monkeypatch.setattr("daytrace.analytics.now", lambda: b + 5)
    assert report(store, day, day)["summary"]["unknown"] == 0
    for x, y, state in [(100, 200, "idle"), (300, 400, "suspended")]:
        store.db.execute(
            "INSERT INTO activity(start,end,state) VALUES(?,?,?)", (a + x, a + y, state)
        )
    d = report(store, day, day)
    assert d["measured_from"] == a + 100
    assert d["summary"]["unknown"] == b - a - 300
    assert d["summary"]["suspended"] == 100
    assert next(gaps(d))["state"] == "idle"
    assert d["previous"]["unknown"] == 0


def test_rule_can_update_past_records(store):
    from daytrace.preferences import rule

    for i, app in enumerate(["a", "a", "b"]):
        store.db.execute("INSERT OR IGNORE INTO apps(app) VALUES(?)", (app,))
        store.db.execute(
            "INSERT INTO activity(start,end,app,category) VALUES(?,?,?,'Uncategorized')",
            (i, i + 1, app),
        )
    assign(store, 1, "Research", None)

    def categories():
        return [r[0] for r in store.db.execute("SELECT category FROM activity ORDER BY start")]

    rule(store, "a", "Development", None, False)
    assert categories() == ["Research", "Uncategorized", "Uncategorized"]
    rule(store, "a", "Development", None, False, True)
    assert categories() == ["Research", "Development", "Uncategorized"]
