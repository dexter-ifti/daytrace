import sqlite3
import uuid
from datetime import date

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from daytrace.agents import handle
from daytrace.analytics import clip, metrics
from daytrace.core import Error
from daytrace.ipc import request
from daytrace.storage import SCHEMA, Store


@settings(derandomize=True)
@given(
    st.lists(st.sampled_from(["A", "B", None]), max_size=100),
    st.lists(st.tuples(st.integers(-20, 100), st.integers(0, 100)), max_size=50),
)
def test_coverage_oracle(apps, windows):
    human = [dict(start=i, end=i + 1, app=x, category="C") for i, x in enumerate(apps)]
    agents = clip([dict(start=a, end=a + n) for a, n in sorted(windows)], 0, len(apps))
    covered = {t for r in agents for t in range(r["start"], r["end"])}
    r = metrics(human, agents)
    assert r["agents"] == len(covered)
    assert r["overlap"] == sum(bool(apps[t]) for t in covered)
    assert r["overlap"] <= r["active"] <= len(apps)
    assert r["active"] + r["idle"] == len(apps)


@settings(max_examples=40, derandomize=True)
@given(
    st.lists(
        st.tuples(st.integers(1, 50000), st.sampled_from(["A", "B", "hidden"])),
        min_size=1,
        max_size=100,
    )
)
def test_replay(samples):
    from pathlib import Path
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as root:
        s = Store(Path(root) / "data")
        s.set("enabled", True)
        s.set("titles", True)
        s.db.execute("INSERT INTO apps(app,excluded) VALUES('hidden',1)")
        t = 0
        for delta, app in samples:
            t += delta
            for tick in (t, t, t - 1):
                s.observe("active", app, "secret" if app == "hidden" else None, t, tick)
        rows = s.rows("SELECT * FROM activity ORDER BY start")
        assert all(x["end"] <= y["start"] for x, y in zip(rows, rows[1:], strict=False))
        assert all(r["app"] != "hidden" and not r["title"] for r in rows)
        assert sum(r["end"] - r["start"] for r in rows) <= t
        s.db.close()


def test_upgrade_v1(tmp_path):
    path = tmp_path / "legacy"
    db = sqlite3.connect(path)
    db.executescript(SCHEMA)
    db.executescript("""INSERT INTO settings VALUES('enabled','true');
    INSERT INTO categories VALUES('Development');
    INSERT INTO apps(app,category) VALUES('A','Development');
    INSERT INTO activity(start,end,app,title) VALUES(1,5,'A','saved'),(5,10,NULL,NULL);
    INSERT INTO sessions(id,status) VALUES('s','running');""")
    db.close()
    for _ in range(2):
        s = Store(path)
        assert s.settings()["enabled"]
        assert list(
            map(tuple, s.db.execute("SELECT state,title FROM activity ORDER BY start"))
        ) == [("active", "saved"), ("idle", None)]
        assert s.scalar("SELECT status FROM sessions") == "interrupted"
        s.db.close()
    db = sqlite3.connect(path)
    db.execute("PRAGMA user_version=999")
    db.close()
    with pytest.raises(Error):
        Store(path)


def test_agent_clock_and_duplicates(store, monkeypatch):
    sid = str(uuid.uuid4())
    start = dict(id=sid, state="start", agent="demo", project=None)
    monkeypatch.setattr("daytrace.agents.mono", lambda: 1)
    for _ in range(2):
        assert handle(store, start.copy(), 100)
    assert not handle(store, dict(id=sid, state="beat"), 10000)
    assert store.scalar("SELECT end FROM sessions") == 100
    assert store.scalar("SELECT count(*) FROM events") == 1


def test_control_pause_and_clean_restart(service):
    import time

    p = service()
    request("resume")
    request("pause")
    time.sleep(0.01)
    request("resume")
    p.terminate()
    assert p.wait(5) == 0
    service()
    d = str(date.today())
    summary = request("report", first=d, last=d)["summary"]
    assert summary["paused"] > 0 and not summary["idle"] and not summary["active"]


def test_simulated_year(store):
    for i in range(366):
        t = (i + 1) * 86400000
        for n in range(60):
            store.observe("active", "editor", None, t + 10000 * n, t + 10000 * n)
        store.disconnect()
    assert store.scalar("select sum(end-start) from activity") == 366 * 590000
    assert store.scalar("pragma integrity_check") == "ok"
