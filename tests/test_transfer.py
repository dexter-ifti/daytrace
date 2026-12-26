import uuid

import pytest

from daytrace.agents import handle
from daytrace.core import Error
from daytrace.storage import Store
from daytrace.transfer import portable, receive


def test_transfer(store, tmp_path):
    sid = str(uuid.uuid4())
    handle(store, dict(id=sid, state="start", agent="codex", project="sample"), 100)
    assert portable(store, 0) == []
    handle(store, dict(id=sid, state="end", code=4), 999)
    row = portable(store, 0)[0]
    row.pop("cursor")
    other = Store(tmp_path / "other.sqlite")
    with pytest.raises(Error):
        receive(store, [row])
    for change in [
        dict(extra="prompt"),
        dict(start=1000),
        dict(code=False),
        dict(status="running"),
    ]:
        with pytest.raises(Error):
            receive(other, [row | change])
    assert receive(other, [row, row]) == 1
    assert receive(other, [row]) == 0
    assert not portable(other, 0)
    assert other.scalar("SELECT end-start FROM sessions WHERE origin='remote'") == 899
    with pytest.raises(Error):
        receive(other, [row | dict(code=3)])
    other.db.close()


def test_device_sync(service, monkeypatch):
    import json
    import subprocess
    from pathlib import Path

    from daytrace.devices import sync
    from daytrace.ipc import request

    service()
    for bad in ("-oProxyCommand", "a;b", "user@host", "a\nb", "a b"):
        with pytest.raises(Error):
            request("devices", action="add", name="lab", ssh_host=bad)
    request("devices", action="add", name="lab", ssh_host="lab-vps")
    row = dict(
        id=str(uuid.uuid4()),
        device=str(uuid.uuid4()),
        agent="demo",
        start=100,
        end=200,
        status="exited",
        code=0,
        project=None,
    )

    def fetch(argv, **kw):
        assert argv[-2:] == ["--", "lab-vps"]
        assert "shell" not in kw
        Path(kw["cwd"], "events.json").write_text(json.dumps(dict(version=1, sessions=[row])))

    monkeypatch.setattr(subprocess, "run", fetch)
    for _ in range(2):
        sync("lab")
    device = request("devices", action="list")[0]
    assert device["uuid"] == row["device"] and device["imported"]
    row["device"] = str(uuid.uuid4())
    row["id"] = str(uuid.uuid4())
    with pytest.raises(Error):
        sync("lab")
    assert request("devices", action="list")[0]["health"] == "incomplete"
