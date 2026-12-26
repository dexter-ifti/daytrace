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
