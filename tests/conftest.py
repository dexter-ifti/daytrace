import pytest

from daytrace.storage import Store


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "test.sqlite")
    s.set("enabled", True)
    yield s
    s.db.close()
