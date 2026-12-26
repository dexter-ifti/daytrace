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
