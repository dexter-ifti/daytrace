import pytest

from daytrace.storage import Error, Store


def test_reconcile(store):
    for i, a in [(1, "a"), (2, "a"), (2, "b"), (1, "c"), (4, "b"), (6, None), (9, "a")]:
        store.observe("active" if a else "idle", a, None, i, i)
    store.stop(10, 10)
    assert [tuple(r) for r in store.db.execute("select start,end,app from activity")] == [
        (1, 4, "a"),
        (4, 6, "b"),
        (6, 9, None),
        (9, 10, "a"),
    ]
    store.prune(5)
    assert store.scalar("select min(start) from activity") == 5


def test_gap_restart(store, tmp_path):
    for t, m in [(100, 1), (110, 11), (99999, 20), (80, 30), (90, 40)]:
        store.observe("active", "a", "secret", t, m)
    store.db.commit()
    s = Store(tmp_path / "test.sqlite")
    s.observe("active", "a", None, 110000, 1)
    assert s.scalar("select sum(end-start) from activity") == 10
    assert not s.scalar("select count(title) from activity")
    s.db.close()


def test_invalid(store):
    with pytest.raises(Error):
        store.observe("active", "bad\n", None, 1, 1)
    with pytest.raises(Error):
        store.observe("invalid", None, None, 1, 1)


def test_same_millisecond_pause(store):
    store.observe("active", "a", None, 10, 10)
    store.stop(10, 10)
    store.observe("active", "b", None, 10, 11)
    store.stop(15, 16)
    assert store.scalar("select sum(end-start) from activity") == 5


def test_rollback_checkpoint(store):
    with store.transaction():
        store.observe("active", "A", None, 100, 100)
    with pytest.raises(RuntimeError), store.transaction():
        store.observe("idle", None, None, 110, 110)
        raise RuntimeError()
    store.observe("active", "A", None, 120, 120)
    assert store.scalar("select sum(end-start) from activity") == 20


def test_states(store):
    from daytrace.analytics import metrics

    for i, state in enumerate(["idle", "excluded", "locked", "none", "idle"]):
        store.observe(state, None, None, i * 10, i * 10)
    store.disconnect()
    r = metrics(store.rows("select * from activity order by start"), [])
    assert [r[k] for k in ("idle", "excluded", "locked", "unknown")] == [10] * 4


def test_reconnect_breaks_focus(store, monkeypatch):
    from daytrace.daemon import Service

    api = Service(store)
    for t, reset in [(100, False), (200, False), (1200, True), (1300, False)]:
        monkeypatch.setattr("daytrace.daemon.mono", lambda t=t: t)
        monkeypatch.setattr("daytrace.daemon.now", lambda t=t: t)
        api.dispatch(
            dict(v=1, op="observe", app="A", title=None, state="active", tick=t, reset=reset)
        )
    assert store.scalar("SELECT sum(end-start) FROM activity") == 200


def test_sql_failure_preserves_cursor(store):
    import sqlite3

    with store.transaction():
        store.observe("active", "a", None, 100, 1)
        store.db.execute("""CREATE TEMP TRIGGER refuse BEFORE INSERT ON activity
            BEGIN SELECT raise(ABORT,'synthetic failure'); END""")
    with pytest.raises(sqlite3.IntegrityError), store.transaction():
        store.observe("idle", None, None, 110, 11)
    store.observe("active", "a", None, 120, 21)
    assert store.scalar("SELECT sum(end-start) FROM activity") == 20


def spans(store):
    return [
        tuple(r)
        for r in store.db.execute("SELECT start,end,state,app FROM activity ORDER BY start")
    ]


def feed(store, *events):
    for t, state, app, idle in events:
        store.observe(state, app, None, t, t, idle)


def test_idle_starts_at_last_input(store):
    feed(store, (0, "active", "a", 0), (200, "active", "b", 0), (210, "none", None, 0))
    feed(store, (220, "active", "a", 0), (500, "idle", None, 300), (510, "idle", None, 310))
    feed(store, (520, "locked", None, 0), (530, "locked", None, 0))
    assert spans(store) == [
        (0, 200, "active", "a"),
        (200, 510 + 10, "idle", None),
        (520, 530, "locked", None),
    ]


def test_idle_never_rewrites_other_states_or_gaps(store):
    feed(store, (0, "active", "a", 0), (10, "locked", None, 0), (20, "active", "a", 0))
    feed(store, (30, "idle", None, 9000))
    assert spans(store)[:3] == [
        (0, 10, "active", "a"),
        (10, 20, "locked", None),
        (20, 30, "idle", None),
    ]
    feed(store, (90000, "active", "a", 0), (90010, "idle", None, 90000))
    assert spans(store)[-1] == (90000, 90010, "idle", None)
    assert spans(store)[2] == (20, 30, "idle", None)


def test_kept_awake_keeps_the_application(store):
    from daytrace.analytics import metrics

    feed(store, (0, "active", "b", 0), (100, "active", "meet", 0), (500, "passive", "meet", 300))
    feed(store, (600, "passive", "meet", 400), (700, "idle", None, 500), (800, "idle", None, 600))
    assert spans(store) == [
        (0, 100, "active", "b"),
        (100, 200, "active", "meet"),
        (200, 700, "passive", "meet"),
        (700, 800, "idle", None),
    ]
    r = metrics(store.rows("SELECT * FROM activity ORDER BY start"), [])
    assert (r["active"], r["passive"], r["idle"]) == (200, 500, 100)
    # Attribution is never moved to an application that was not in front.
    feed(store, (900, "active", "b", 0), (910, "active", "meet", 0), (950, "passive", "meet", 45))
    assert spans(store)[-2] == (900, 910, "active", "b")
    with pytest.raises(Error):
        store.observe("passive", None, None, 960, 960)


def test_kept_awake_respects_exclusion(store):
    store.db.execute("INSERT INTO apps(app,excluded) VALUES('hidden',1)")
    feed(
        store, (0, "active", "a", 0), (100, "passive", "hidden", 50), (200, "passive", "hidden", 1)
    )
    assert spans(store) == [(0, 100, "active", "a"), (100, 200, "excluded", None)]


def test_suspend_needs_clock_evidence(store):
    hour = 3600000
    store.slept = 0
    feed(store, (0, "active", "a", 0), (100, "locked", None, 0))
    store.wake(hour + 300, 300, hour)
    store.observe("locked", None, None, hour + 300, 300)
    store.observe("active", "a", None, hour + 400, 400)
    assert spans(store)[:3] == [
        (0, 100, "active", "a"),
        (100, 100 + hour, "suspended", None),
        (hour + 300, hour + 400, "locked", None),
    ]
    before = spans(store)
    store.wake(9 * hour, 500, 2 * hour)  # the wall clock moved further than the sleep explains
    store.disconnect()
    store.wake(12 * hour, 600, 4 * hour)  # nothing was being recorded beforehand
    assert [r for r in spans(store) if r[2] == "suspended"] == before[1:2]


def test_suspend_through_service(store, monkeypatch):
    from daytrace.daemon import Service

    api = Service(store)
    store.slept = 0
    for wall, tick, total, reset in [(1000, 1000, 0, False), (61500, 1500, 60000, True)]:
        monkeypatch.setattr("daytrace.daemon.mono", lambda t=tick: t)
        monkeypatch.setattr("daytrace.daemon.now", lambda t=wall: t)
        monkeypatch.setattr("daytrace.daemon.slept", lambda t=total: t)
        api.dispatch(
            dict(v=1, op="observe", app=None, title=None, state="locked", tick=tick, reset=reset)
        )
    assert spans(store)[0] == (1000, 61000, "suspended", None)
    for bad in (dict(idle=-1), dict(idle=True), dict(idle="1")):
        with pytest.raises(Error):
            api.dispatch(
                dict(v=1, op="observe", app=None, title=None, state="idle", tick=1500) | bad
            )
    for state in ("paused", "suspended"):
        with pytest.raises(Error):
            store.observe(state, None, None, 70000, 2000)


def test_upgrade_v5(tmp_path):
    import sqlite3

    path = tmp_path / "old.sqlite"
    s = Store(path)
    fresh = s.rows("SELECT type,name,sql FROM sqlite_master ORDER BY type,name")
    s.db.execute("INSERT INTO apps(app) VALUES('a')")
    s.db.commit()
    s.db.close()
    db = sqlite3.connect(path)
    db.executescript("""DROP TABLE activity;
    CREATE TABLE activity(id INTEGER PRIMARY KEY AUTOINCREMENT,start INTEGER,end INTEGER CHECK(end>=start),app TEXT REFERENCES apps(app),title TEXT,category TEXT,project TEXT,source TEXT);
    CREATE UNIQUE INDEX chronological ON activity(start);
    CREATE INDEX activity_end ON activity(end);
    ALTER TABLE activity ADD COLUMN state TEXT DEFAULT 'idle' CHECK(state IN ('active','idle','locked','paused','excluded','unknown'));
    INSERT INTO activity VALUES(7,1,5,'a','t','C','P','manual','active'),(9,5,8,NULL,NULL,NULL,NULL,NULL,'locked');
    PRAGMA user_version=5;""")
    db.close()
    s = Store(path)
    assert [tuple(r) for r in s.db.execute("SELECT * FROM activity")] == [
        (7, 1, 5, "a", "t", "C", "P", "manual", "active"),
        (9, 5, 8, None, None, None, None, None, "locked"),
    ]
    s.db.execute("INSERT INTO activity(start,end,state) VALUES(8,9,'suspended')")
    assert s.scalar("SELECT max(id) FROM activity") == 10
    assert s.rows("SELECT type,name,sql FROM sqlite_master ORDER BY type,name") == fresh
    s.db.close()
