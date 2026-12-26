"""Build a private installation tree or install into ~/.local. No activation."""

import argparse
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID = "io.github.daytrace.DayTrace"
UUID = "daytrace@daytrace.local"


def files(system=False, headless=False):
    unit = (ROOT / "packaging/systemd/daytrace.service").read_text()
    if not system:
        unit = unit.replace("/usr/bin/", "%h/.local/bin/")
    yield ("lib" if system else "share") + "/systemd/user/daytrace.service", unit.encode(), 0o644
    for name, module in [("daytrace", "daytrace"), ("daytrace-daemon", "daytrace.daemon")]:
        body = f"""#!/usr/bin/python3 -I
import sys,runpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'share/daytrace/python'))
runpy.run_module('{module}',run_name='__main__')
"""
        yield "bin/" + name, body.encode(), 0o755
    for p in sorted((ROOT / "src/daytrace").rglob("*.py")):
        yield "share/daytrace/python/" + str(p.relative_to(ROOT / "src")), p.read_bytes(), 0o644
    yield "share/daytrace/LICENSE", (ROOT / "LICENSE").read_bytes(), 0o644
    if headless:
        return
    for f in ("metadata.json", "extension.js", "collector.js"):
        yield (
            f"share/gnome-shell/extensions/{UUID}/{f}",
            (ROOT / "extensions/gnome-shell" / f).read_bytes(),
            0o644,
        )
    desktop = (ROOT / f"packaging/desktop/{ID}.desktop").read_text()
    if not system:
        desktop = desktop.replace("Exec=daytrace", f'Exec="{Path.home()}/.local/bin/daytrace"')
    yield f"share/applications/{ID}.desktop", desktop.encode(), 0o644
    yield (
        f"share/icons/hicolor/scalable/apps/{ID}.svg",
        (ROOT / f"packaging/desktop/{ID}.svg").read_bytes(),
        0o644,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--system-root", type=Path, help="RPM staging directory")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--headless", action="store_true")
    args = parser.parse_args()
    prefix = args.system_root / "usr" if args.system_root else Path.home() / ".local"
    entries = list(files(bool(args.system_root), args.headless))
    for name, body, _mode in entries:
        target = prefix / name
        if (
            any(p.is_symlink() for p in target.parents)
            or target.is_symlink()
            or (
                target.exists()
                and (
                    not target.is_file()
                    or target.stat().st_size != len(body)
                    or target.read_bytes() != body
                )
            )
        ):
            raise SystemExit(f"Refusing to replace a different file: {target}")
    for name, body, mode in entries:
        target = prefix / name
        if args.uninstall:
            target.unlink(missing_ok=True)
            for parent in target.parents:
                if parent == prefix or not parent.exists() or any(parent.iterdir()):
                    break
                parent.rmdir()
        elif not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                os.fchmod(out.fileno(), mode)
                out.write(body)
    print(
        "Removed program files. History retained."
        if args.uninstall
        else "Installed without activation. Read docs/install.md before enabling activity and agent tracking."
    )


if __name__ == "__main__":
    main()
