"""Build a private installation tree or install into ~/.local. No activation."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ID = "io.github.daytrace.DayTrace"
UUID = "daytrace@daytrace.xyz"
OLD_UUID = "daytrace@daytrace.local"  # through 0.2.0rc4
EXTENSION = ("metadata.json", "extension.js", "collector.js")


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
    for f in EXTENSION:
        yield (
            f"share/gnome-shell/extensions/{UUID}/{f}",
            (ROOT / "extensions/gnome-shell" / f).read_bytes(),
            0o644,
        )
    for suffix, folder in [
        (".metainfo.xml", "metainfo"),
        ("-symbolic.svg", "icons/hicolor/symbolic/apps"),
    ]:
        file = ID + suffix
        yield f"share/{folder}/{file}", (ROOT / "packaging/desktop" / file).read_bytes(), 0o644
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
    parser.add_argument("--system-root", type=Path, help="Package staging directory")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--uninstall", action="store_true")
    modes.add_argument("--upgrade", action="store_true")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--check", action="store_true", help="Check desktop prerequisites only")
    args = parser.parse_args()
    if sys.platform != "linux":
        raise SystemExit("Use Linux with a systemd user session")
    prefix = args.system_root / "usr" if args.system_root else Path.home() / ".local"
    if sys.version_info < (3, 12):  # noqa: UP036 - installer runs before package checks
        raise SystemExit("DayTrace requires Python 3.12 or newer")
    if args.check:
        import shutil

        if not shutil.which("systemctl"):
            raise SystemExit("Install systemd and use a user login session")
        if not args.headless:
            try:
                import gi

                gi.require_version("Gtk", "4.0")
                gi.require_version("Adw", "1")
                gi.require_foreign("cairo")
                from gi.repository import Adw

                if (Adw.get_major_version(), Adw.get_minor_version()) < (1, 4):
                    raise ValueError
            except (ValueError, ImportError) as exc:
                raise SystemExit(
                    "Install GTK4, Adwaita 1.4+ and Python GI Cairo. See docs/install.md"
                ) from exc
            print("Check GNOME Shell 48–51 on Wayland separately for desktop tracking.")
        print("Runtime prerequisites found. No changes made.")
        return
    if not args.system_root and any(c in str(Path.home()) for c in '\\"%$`\n\r'):
        raise SystemExit("Home path cannot be safely represented in a desktop launcher")
    entries = list(files(bool(args.system_root), args.headless))
    manifest = prefix / "share/daytrace/installed.json"
    previous = {}
    stale = set()
    if not args.system_root:
        if manifest.is_symlink() or any(p.is_symlink() for p in manifest.parents):
            raise SystemExit("Refusing linked installation path")
        expected = {name: hashlib.sha256(body).hexdigest() for name, body, _ in entries}
        if manifest.exists():
            if not manifest.is_file() or manifest.stat().st_size > 65536:
                raise SystemExit("Invalid installation manifest")
            previous = json.loads(manifest.read_bytes())
            if args.upgrade and not args.headless and isinstance(previous, dict):
                stale = {f"share/gnome-shell/extensions/{OLD_UUID}/{f}" for f in EXTENSION}
                stale &= set(previous)
            if not isinstance(previous, dict) or not set(previous) - stale <= set(expected):
                raise SystemExit("Use matching installer mode or remove with original checkout")
        if args.upgrade and not previous:
            raise SystemExit("No manifest. Remove RC1 using its original installer first.")
        entries.append(
            ("share/daytrace/installed.json", json.dumps(expected, sort_keys=True).encode(), 0o600)
        )

    def upgrade_ok(name, target):
        return (
            args.upgrade
            and target.is_file()
            and target.stat().st_size <= 1048576
            and (
                target == manifest
                or previous.get(name) == hashlib.sha256(target.read_bytes()).hexdigest()
            )
        )

    for name, body, _mode in entries:
        target = prefix / name
        if (
            any(p.is_symlink() for p in target.parents)
            or target.is_symlink()
            or (
                target.exists()
                and not upgrade_ok(name, target)
                and (
                    not target.is_file()
                    or target.stat().st_size != len(body)
                    or target.read_bytes() != body
                )
            )
        ):
            raise SystemExit(f"Refusing to replace a different file: {target}")
    for name in stale:
        target = prefix / name
        if (
            any(p.is_symlink() for p in target.parents)
            or target.is_symlink()
            or (target.exists() and not upgrade_ok(name, target))
        ):
            raise SystemExit(f"Refusing to remove a different file: {target}")

    def remove(target):
        target.unlink(missing_ok=True)
        for parent in target.parents:
            if parent == prefix or not parent.exists() or any(parent.iterdir()):
                break
            parent.rmdir()

    if not args.system_root and not args.uninstall:
        # The default database shares this directory with local program files.
        manifest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        if manifest.parent.stat().st_uid != os.getuid():
            raise SystemExit("Expected an owned local DayTrace directory")
        manifest.parent.chmod(0o700)
    # Before the manifest is replaced, so an interrupted upgrade can be repeated.
    for name in stale:
        remove(prefix / name)
    for name, body, mode in entries:
        target = prefix / name
        if args.uninstall:
            remove(target)
        elif args.upgrade and target.exists():
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as out:
                os.fchmod(out.fileno(), mode)
                out.write(body)
            os.replace(out.name, target)
        elif not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("xb") as out:
                os.fchmod(out.fileno(), mode)
                out.write(body)
    print(
        "Removed program files. History retained."
        if args.uninstall
        else "Installed without activation. Run systemctl --user daemon-reload then daytrace doctor. See docs/install.md."
    )


if __name__ == "__main__":
    main()
