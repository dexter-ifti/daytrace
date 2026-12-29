import json

import pytest

from daytrace.analytics import phases
from daytrace.core import Error
from daytrace.integrations import config, doctor, manage


@pytest.mark.parametrize("name", ["codex", "claude"])
def test_manage(name, tmp_path, monkeypatch, service):
    monkeypatch.setenv("HOME", str(tmp_path))
    service()
    path = config(name)
    path.parent.mkdir()
    before = dict(x=3, hooks={"Stop": [{"hooks": []}]})
    path.write_text(json.dumps(before))
    manage(name, True)
    manage(name, True)
    assert doctor()[name]["configuration"] == "configured"
    manage(name, False)
    assert json.loads(path.read_text()) == before
    path.write_text('{"x":1,"x":2}')
    with pytest.raises(Error):
        manage(name, True)


def test_outdated_hooks_are_replaced(tmp_path, monkeypatch, service):
    from daytrace.integrations import groups

    monkeypatch.setenv("HOME", str(tmp_path))
    service()
    path = config("claude")
    path.parent.mkdir()
    path.write_text(json.dumps({"hooks": {k: [v] for k, v in groups("claude", True).items()}}))
    assert doctor()["claude"]["configuration"] == "outdated"
    manage("claude", True)
    assert json.loads(path.read_text())["hooks"] == {k: [v] for k, v in groups("claude").items()}
    manage("claude", False)
    assert not json.loads(path.read_text())["hooks"]


def test_phases():
    events = [
        dict(at=i * 10, state=k)
        for i, k in enumerate(
            ["executing", "finished", "waiting", "continued", "executing", "failure", "finished"]
        )
    ]
    assert phases(events, 5, 70) == dict(waiting=10, executing=5, unknown=50)
