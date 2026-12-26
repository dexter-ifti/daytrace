from datetime import date

from daytrace.analytics import midnight
from daytrace.goals import goals, progress


def test_thresholds(store):
    day = date(2025, 6, 11)
    t = midnight(day)
    store.db.execute("INSERT INTO apps(app) VALUES('A')")
    store.db.execute(
        "INSERT INTO activity(start,end,app,category) VALUES(?,?,'A','Research')", (t, t + 61000)
    )
    assert not progress(store, day)
    goals(store, "add", "limit", 1, "Research", True)
    goals(store, "add", "continuous", 1)
    assert [r["alert"] for r in progress(store, day, True)] == [True, False]
    assert not any(r["alert"] for r in progress(store, day, True))
    assert progress(store, day)[0]["value"] == 61000


def test_project_week_and_rename(store):
    from daytrace.projects import project

    project(store, "Original", None)
    goal = goals(store, "add", "project", 1, "Original", True)[0]
    monday = date(2025, 6, 9)
    t = midnight(monday)
    store.db.execute("INSERT INTO apps(app) VALUES('A')")
    store.db.execute(
        "INSERT INTO activity(start,end,app,category,project) VALUES(?,?,'A','Development','Original')",
        (t - 60000, t + 61000),
    )
    project(store, "New", None, "Original")
    result = progress(store, date(2025, 6, 11), True)[0]
    assert result["target"] == "New" and result["value"] == 61000 and result["alert"]
    assert not progress(store, date(2025, 6, 13), True)[0]["alert"]
    assert goals(store, "remove", id=goal["id"]) == []
