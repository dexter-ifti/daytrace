import os
import subprocess
import sys

import pytest


def test_install(tmp_path):
    env = dict(
        os.environ,
        HOME=str(tmp_path),
        XDG_DATA_HOME=str(tmp_path / "data"),
        XDG_RUNTIME_DIR=str(tmp_path),
    )
    cmd = [sys.executable, "scripts/install.py"]
    subprocess.run(cmd, check=True, env=env)
    exe = tmp_path / ".local/bin/daytrace"
    assert subprocess.check_output([exe, "--version"], env=env).strip() == b"0.1.0rc1"
    assert not (tmp_path / "data").exists()
    other = exe.parent / "keep"
    other.write_text("keep")
    subprocess.run([*cmd, "--uninstall"], check=True, env=env)
    assert other.read_text() == "keep" and not exe.exists()
    exe.write_text("user file")
    with pytest.raises(subprocess.CalledProcessError):
        subprocess.run(cmd, check=True, env=env)
    assert exe.read_text() == "user file"
