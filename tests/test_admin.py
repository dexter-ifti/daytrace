import pytest

from daytrace.core import Error, Paths
from daytrace.ipc import request


def test_admin(service):
    service()

    def db(action, **kw):
        return request("database", action=action, **kw)

    assert db("stats")["schema"] == 5 and db("validate")["integrity"]
    assert db("retention")["activity"]["remove"] == 0
    request("project", name="demo", path=None)
    request("resume")
    name = db("backup")["backup"]
    assert name in db("backups")
    path = Paths.current().db.parent / "backups" / name
    assert path.stat().st_mode & 0o777 == 0o600
    with pytest.raises(Error):
        db("restore", name=name, confirm="RESTORE")
    request("pause")
    request("project", name="second", path=None)
    with pytest.raises(Error):
        db("restore", name=name)
    assert db("restore", name=name, confirm="RESTORE")["recovery"] in db("backups")
    assert db("stats")["counts"]["projects"] == 1
    assert not request("status")["settings"]["enabled"]
    assert db("auto-on")["automatic"]
    assert not db("auto-off")["automatic"]
    path.write_bytes(b"broken")
    with pytest.raises(Error):
        db("restore", name=name, confirm="RESTORE")
    assert db("validate")["integrity"]


def test_automatic_snapshot_cadence(tmp_path):
    from daytrace.daemon import Service
    from daytrace.storage import Store

    s = Store(tmp_path / "automatic.sqlite")
    api = Service(s)
    api.maintain()
    assert not (tmp_path / "backups").exists()
    with s.db:
        s.set("automatic_backups", True)
    for _ in range(2):
        api.maintain()
    assert len(list((tmp_path / "backups").glob("daily-*.sqlite"))) == 1
    s.db.close()
