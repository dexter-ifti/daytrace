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
