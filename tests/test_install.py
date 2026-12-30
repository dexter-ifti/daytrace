import hashlib
import json
import os
import subprocess
import sys

import pytest


def test_install(tmp_path):
    from daytrace import __version__

    env = dict(
        os.environ,
        HOME=str(tmp_path),
        XDG_DATA_HOME=str(tmp_path / "data"),
        XDG_RUNTIME_DIR=str(tmp_path),
    )
    cmd = [sys.executable, "scripts/install.py"]
    subprocess.run(cmd, check=True, env=env)
    exe = tmp_path / ".local/bin/daytrace"
    assert subprocess.check_output([exe, "--version"], env=env).strip() == __version__.encode()
    assert not (tmp_path / "data").exists()
    subprocess.run([*cmd, "--upgrade"], check=True, env=env)
    original = exe.read_bytes()
    exe.write_bytes(b"edited")
    with pytest.raises(subprocess.CalledProcessError):
        subprocess.run([*cmd, "--upgrade"], check=True, env=env)
    assert exe.read_bytes() == b"edited"
    exe.write_bytes(original)
    other = exe.parent / "keep"
    other.write_text("keep")
    subprocess.run([*cmd, "--uninstall"], check=True, env=env)
    assert other.read_text() == "keep" and not exe.exists()
    exe.write_text("user file")
    with pytest.raises(subprocess.CalledProcessError):
        subprocess.run(cmd, check=True, env=env)
    assert exe.read_text() == "user file"


def test_default_data_directory(tmp_path):
    from daytrace.core import private

    env = dict(os.environ, HOME=str(tmp_path))
    env.pop("XDG_DATA_HOME", None)
    subprocess.run([sys.executable, "scripts/install.py"], check=True, env=env)
    folder = tmp_path / ".local/share/daytrace"
    private(folder)
    assert not (folder / "history.sqlite").exists()


def test_upgrade_replaces_old_extension_uuid(tmp_path):
    env = dict(os.environ, HOME=str(tmp_path))
    cmd = [sys.executable, "scripts/install.py"]
    subprocess.run(cmd, check=True, env=env)
    prefix = tmp_path / ".local"
    extensions = prefix / "share/gnome-shell/extensions"
    new, old = extensions / "daytrace@daytrace.xyz", extensions / "daytrace@daytrace.local"
    # Recreate the layout installed through 0.2.0rc4.
    new.rename(old)
    manifest = prefix / "share/daytrace/installed.json"
    names = json.loads(manifest.read_bytes())
    names = {k.replace("daytrace@daytrace.xyz", old.name): v for k, v in names.items()}
    manifest.write_text(json.dumps(names))
    for args in ([], ["--uninstall"], ["--upgrade", "--headless"]):
        assert subprocess.run([*cmd, *args], env=env).returncode
        assert len(list(old.iterdir())) == 3
    script = old / "extension.js"
    original = script.read_bytes()
    script.write_bytes(b"edited")
    assert subprocess.run([*cmd, "--upgrade"], env=env).returncode
    assert script.read_bytes() == b"edited" and not new.exists()
    script.write_bytes(original)
    subprocess.run([*cmd, "--upgrade"], check=True, env=env)
    assert not old.exists() and len(list(new.iterdir())) == 3
    for name, digest in json.loads(manifest.read_bytes()).items():
        assert hashlib.sha256((prefix / name).read_bytes()).hexdigest() == digest
    subprocess.run([*cmd, "--uninstall"], check=True, env=env)
    assert not extensions.exists()
