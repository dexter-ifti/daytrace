import csv
import json

import pytest

from daytrace.analytics import bounds
from daytrace.core import Error
from daytrace.preferences import configure, rule
from daytrace.privacy import delete, history, write_file


def test_exclusion(store):
    rule(store, "private", "Research", None, True)
    t = store.tick + 1
    for i, a in enumerate(["private", "public", "public", "private"]):
        store.observe("active", a, "secret", t + i, t + i)
    assert (
        store.scalar("select count(*) from activity where app='private' or title is not null") == 0
    )
    assert "secret" not in str(list(store.db.iterdump()))
    for k, v in [("timeout", True), ("retention", -1), ("titles", "yes"), ("enabled", True)]:
        with pytest.raises(Error):
            configure(store, k, v)


def test_erase_export(store, tmp_path):
    d = "2025-02-01"
    a, b = bounds(d, d)
    store.db.execute("insert into activity(start,end) values(?,?)", (a - 5, b + 5))
    store.db.execute(
        "insert into sessions(id,start,end,agent) values('x',?,?,'=calc')", (a - 5, b + 5)
    )
    rows = history(store, d, d)
    for fmt in ["json", "csv"]:
        path = tmp_path / fmt
        write_file(path, rows, fmt)
        assert path.stat().st_mode & 0o777 == 0o600
        with pytest.raises(Error):
            write_file(path, rows, fmt)
    assert json.loads((tmp_path / "json").read_text()) == rows
    assert list(csv.DictReader((tmp_path / "csv").read_text().splitlines()))[1]["agent"] == "'=calc"
    with pytest.raises(Error):
        delete(store, "no")
    delete(store, "DELETE RANGE", d, d)
    assert not history(store, d, d)
    for table in ("activity", "sessions"):
        assert store.scalar(f"select sum(end-start) from {table}") == 10
    before = store.settings()["device"]
    delete(store, "DELETE ALL")
    assert store.settings()["device"] != before and not store.settings()["enabled"]
    assert not store.scalar("select count(*) from sessions")
