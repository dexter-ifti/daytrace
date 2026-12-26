import subprocess
import sys
import time

import pytest

from daytrace.core import Error, Paths
from daytrace.ipc import request
from daytrace.storage import Store


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "test.sqlite")
    s.set("enabled", True)
    yield s
    s.db.close()


@pytest.fixture
def service(tmp_path, monkeypatch):
    for k in ("XDG_RUNTIME_DIR", "XDG_DATA_HOME"):
        monkeypatch.setenv(k, str(tmp_path))
    processes = []

    def start():
        p = subprocess.Popen([sys.executable, "-m", "daytrace.daemon"])
        processes.append(p)
        for _ in range(100):
            assert p.poll() is None
            try:
                request("status")
                return p
            except Error:
                time.sleep(0.02)
        pytest.fail(str(Paths.current().socket))

    try:
        yield start
    finally:
        for p in processes:
            p.terminate()
            p.wait(timeout=5)
