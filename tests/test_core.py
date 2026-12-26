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
