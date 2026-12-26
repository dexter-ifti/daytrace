import os

import pytest

from daytrace.core import Error
from daytrace.integrations import manage
from daytrace.storage import Store


def test_links_and_permissions(tmp_path, monkeypatch):
    other = tmp_path / "keep"
    other.write_text("unchanged")
    path = tmp_path / "db"
    for link in (path, tmp_path / "db-wal"):
        link.symlink_to(other)
        with pytest.raises(Error):
            Store(path)
        link.unlink()
    path.unlink(missing_ok=True)
    os.link(other, path)
    with pytest.raises(Error):
        Store(path)
    monkeypatch.setenv("HOME", str(tmp_path))
    (tmp_path / ".codex").mkdir()
    (tmp_path / ".codex/hooks.json").symlink_to(other)
    with pytest.raises(Error):
        manage("codex", True)
    assert other.read_text() == "unchanged"


def test_consent_type(store):
    store.set("enabled", "false")
    with pytest.raises(Error):
        store.observe("active", "A", None, 10, 10)
    assert not store.scalar("SELECT count(*) FROM activity")


def test_duplicate_import(tmp_path):
    from daytrace.transfer import transfer

    file = tmp_path / "events"
    file.write_text('{"version":1,"sessions":[],"sessions":[]}')
    with pytest.raises(Error):
        transfer("import", file)


def test_remote_project_limit(store):
    import uuid

    from daytrace.transfer import receive

    with store.transaction():
        store.db.executemany(
            "INSERT INTO projects(name) VALUES(?)", [(str(i),) for i in range(2000)]
        )
    with pytest.raises(Error), store.transaction():
        receive(
            store,
            [
                dict(
                    id=str(uuid.uuid4()),
                    device=str(uuid.uuid4()),
                    agent="test",
                    project="extra",
                    start=1,
                    end=2,
                    code=0,
                    status="exited",
                )
            ],
        )
    assert store.scalar("SELECT count(*) FROM projects") == 2000
