"""Exercise installed commands against an isolated home with a synthetic desktop."""

import datetime as dt
import json
import subprocess
import sys
import time

from daytrace.core import Error
from daytrace.ipc import request
from daytrace.privacy import write_file
from daytrace.storage import mono


def test_installed_workflow(tmp_path, monkeypatch):
    for var in ["HOME", "XDG_RUNTIME_DIR", "XDG_DATA_HOME"]:
        monkeypatch.setenv(var, str(tmp_path))
    install = [sys.executable, "scripts/install.py"]
    subprocess.run(install, check=True)
    exe = tmp_path / ".local/bin/daytrace"
    sub = []

    def start():
        p = subprocess.Popen([str(exe) + "-daemon"])
        sub.append(p)
        for _ in range(100):
            try:
                return request("doctor")
            except Error:
                time.sleep(0.02)
        raise AssertionError("service not ready")

    def sample(state, app=None):
        time.sleep(0.012)
        request("observe", state=state, app=app, title="private" if app else None, tick=mono())

    def cli(*args):
        return subprocess.check_output([exe, *args])

    day = str(dt.date.today())
    dates = dict(first=day, last=day)
    try:
        assert not start()["settings"]["enabled"]
        cli("resume")
        sample("active", "editor")
        sample("active", "terminal")
        sample("idle")
        sample("active", "editor")
        workers = [
            subprocess.Popen([exe, "run", "--agent", name, "--", "sleep", "0.35"])
            for name in ("codex", "claude")
        ]
        assert all(p.wait(4) == 0 for p in workers)
        sample("none")
        d = request("report", **dates)
        assert [r["app"] for r in d["human"]] == ["editor", "terminal", None, "editor"]
        s = d["summary"]
        assert s["switches"] == 1 and s["idle"] > 0
        assert 0 < s["agents"] == s["overlap"] <= s["active"]
        assert s["agents"] < sum(r["end"] - r["start"] for r in d["sessions"])
        request("project", name="Test", path=None)
        request("assign", id=d["human"][0]["id"], project="Test", category="Research")
        cli("pause")
        sample("active", "ignored")
        cli("resume")
        request("rule", app="excluded", category="Research", project=None, excluded=True)
        sample("active", "excluded")
        sample("none")
        records = request("history", **dates)
        for fmt in ["json", "csv"]:
            target = tmp_path / f"data.{fmt}"
            write_file(target, records, fmt)
            assert not any(
                x in target.read_text() for x in ("private", "ignored", '"app": "excluded"')
            )
        cli("sessions", "export", str(tmp_path / "portable"))
        assert len(json.loads((tmp_path / "portable").read_text())["sessions"]) == 2
        request("delete", confirm="DELETE RANGE", **dates)
        sample("active", "retained")
        sample("none")
        sub[-1].terminate()
        sub[-1].wait(4)
        assert start()["database"] == "ok"
        d = request("report", **dates)
        assert list(d["summary"]["apps"]) == ["retained"] and not d["sessions"]
        request("delete", confirm="DELETE ALL")
        assert not request("status")["settings"]["enabled"]
        assert not request("report", **dates)["rules"]
    finally:
        for p in sub:
            p.terminate()
            p.wait(5)
        subprocess.run([*install, "--uninstall"], check=True)
    assert not exe.exists()
