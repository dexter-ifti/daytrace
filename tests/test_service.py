import concurrent.futures
import json
import socket

import pytest

from daytrace.core import Error, Paths
from daytrace.ipc import request


def test_socket(service):
    p = service()
    path = Paths.current().socket
    assert path.stat().st_mode & 0o777 == 0o600
    assert not request("status")["settings"]["enabled"]
    for msg in [b"{}", b"{", b"[]", b'{"op":"resume","v":true}', b"x" * 66000]:
        with socket.socket(socket.AF_UNIX) as c:
            c.connect(str(path))
            c.sendall(msg + b"\n")
            assert "error" in json.loads(c.recv(1024))
    with pytest.raises(Error):
        request("resume", x=1)
    request("resume")
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        assert all(x["settings"]["enabled"] for x in pool.map(request, ["status"] * 50))
    p.kill()
    p.wait()
    p = service()
    assert request("doctor")["database"] == "ok"
    assert request("status")["settings"]["enabled"]
    request("pause")
    p.terminate()
    assert p.wait(3) == 0 and not path.exists()


def test_simulation(service):
    import shutil
    import subprocess

    from daytrace.storage import mono

    if not shutil.which("gjs"):
        pytest.skip("GJS unavailable")
    service()
    request("resume")
    for state in ["none", "locked", "idle", "none"]:
        request("observe", state=state, app=None, title=None, tick=mono())
    for _ in range(2):
        subprocess.run(["gjs", "-m", "tests/shell.js"], check=True, timeout=6)
    assert request("status")["collector"] == "connected"


def test_duplicate_keys_and_second_writer(service):
    import subprocess
    import sys

    service()
    with socket.socket(socket.AF_UNIX) as c:
        c.connect(str(Paths.current().socket))
        c.sendall(b'{"op":"pause","op":"resume","v":1}\n')
        assert "error" in json.loads(c.recv(512))
    assert subprocess.call([sys.executable, "-m", "daytrace.daemon"], timeout=3) != 0
    assert not request("status")["settings"]["enabled"]


def test_extension_lifecycle(tmp_path):
    import shutil
    import subprocess
    from pathlib import Path

    if not shutil.which("gjs"):
        pytest.skip("GJS unavailable")
    base = Path("extensions/gnome-shell")
    extension = (base / "extension.js").read_text()
    code = extension[extension.index("export default class") :]
    prelude = """import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import {snapshot} from './collector.js';
"""
    shutil.copy(base / "collector.js", tmp_path)
    script = tmp_path / "fixture.js"
    script.write_text(prelude + Path("tests/lifecycle.js").read_text() + code + "\nexercise();")
    subprocess.run(["gjs", "-m", script], check=True, timeout=5)


def test_indicator(service):
    service()
    assert request("indicator") == dict(enabled=False, active=0, desktop=True, running=0)
    request("resume")
    assert request("indicator")["enabled"]


def test_browser_prototype():
    import shutil
    import subprocess

    if not shutil.which("node"):
        pytest.skip("Optional Node runtime unavailable")
    subprocess.run(["node", "tests/browser.mjs"], check=True)


def test_headless_management(service, tmp_path, monkeypatch):
    import subprocess
    import sys

    monkeypatch.setenv("HOME", str(tmp_path))
    service()

    def cli(*args):
        return json.loads(subprocess.check_output([sys.executable, "-m", "daytrace", *args]))

    assert cli("database", "stats")["schema"] == 5
    assert cli("integrations", "doctor")["service"] == "running"
    assert cli("devices", "add", "lab", "--ssh-host", "lab-vps")[0]["health"] == "new"
    assert not cli("devices", "remove", "lab")
    assert cli("goals", "add", "--kind", "continuous", "--minutes", "30")[0]["notify"] == 0
    assert not cli("goals", "remove", "--id", "1")
