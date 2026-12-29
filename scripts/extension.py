"""Build a standalone, root-level Shell archive from the installer allowlist."""

import json
import runpy
from zipfile import ZIP_DEFLATED, ZipFile

from install import ROOT, UUID, files

folder = ROOT / "extensions/gnome-shell"
meta = json.loads((folder / "metadata.json").read_bytes())
if meta["uuid"] != UUID or meta["shell-version"] != ["48", "49", "50", "51"]:
    raise SystemExit("Review UUID, compatibility matrix and doctor before packaging")
version = runpy.run_path(str(ROOT / "src/daytrace/__init__.py"))["__version__"]
out = ROOT / "dist" / f"daytrace-{version}.shell-extension.zip"
out.parent.mkdir(exist_ok=True)
with ZipFile(out, "w", ZIP_DEFLATED) as archive:
    for path, data, _ in files(system=True):
        if path.startswith(f"share/gnome-shell/extensions/{UUID}/"):
            archive.writestr(path.split("/")[-1], data)
with ZipFile(out) as archive:
    assert sorted(archive.namelist()) == ["collector.js", "extension.js", "metadata.json"]
    assert archive.testzip() is None
print(out.name)
