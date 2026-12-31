import pytest

from daytrace.cli import doctor
from daytrace.core import DEFAULTS, Error, Paths, private


def test_xdg(tmp_path, monkeypatch):
    for k in ("XDG_DATA_HOME", "XDG_RUNTIME_DIR"):
        monkeypatch.setenv(k, str(tmp_path))
    p = Paths.current()
    assert doctor()["database"] == "not created"
    private(p.db.parent)
    assert p.db.parent == tmp_path / "daytrace"
    p.db.parent.chmod(0o755)
    with pytest.raises(Error):
        private(p.db.parent)
    monkeypatch.setenv("XDG_DATA_HOME", "relative")
    with pytest.raises(Error):
        Paths.current()
    assert not DEFAULTS["titles"] and not DEFAULTS["enabled"]


def test_safe_doctor(tmp_path, monkeypatch):
    import json
    import sys

    from daytrace import cli

    for key in ("HOME", "XDG_DATA_HOME", "XDG_RUNTIME_DIR"):
        monkeypatch.setenv(key, str(tmp_path))
    monkeypatch.setenv("XDG_SESSION_TYPE", "private-token")
    monkeypatch.setattr(
        cli,
        "probe",
        lambda *args: "GNOME Shell 50.1" if len(args) == 2 else "private-token\n  State: ACTIVE",
    )
    monkeypatch.setattr(cli, "startup", lambda: "private-token")
    monkeypatch.setattr(
        cli,
        "request",
        lambda op: dict(settings={"title": "private-token"}, collector="private-token"),
    )
    out = tmp_path / "diagnostics.json"
    monkeypatch.setattr(sys, "argv", ["daytrace", "doctor", "--export", str(out)])
    cli.run()
    assert "private-token" not in out.read_text() and str(tmp_path) not in out.read_text()
    assert json.loads(out.read_text())["extension_state"] == "ACTIVE"
    assert out.stat().st_mode & 0o777 == 0o600
    with pytest.raises(Error):
        cli.run()


@pytest.mark.parametrize("state,hint", [("disabled", True), ("enabled", False)])
def test_resume_login_hint(monkeypatch, capsys, state, hint):
    import json
    import sys

    from daytrace import cli

    monkeypatch.setattr(cli, "startup", lambda: state)
    monkeypatch.setattr(cli, "request", lambda op: {"service": "running"})
    monkeypatch.setattr(sys, "argv", ["daytrace", "resume"])
    assert cli.run() == 0
    out, err = capsys.readouterr()
    assert json.loads(out) == {"service": "running"}
    assert (cli.LOGIN_HINT in err) is hint
