import argparse
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys

from . import __version__
from .agents import MARKERS, marker, wrap
from .core import Error, Paths
from .ipc import request
from .privacy import startup


def doctor():
    p = Paths.current()
    try:
        import gi

        gi.require_version("Adw", "1")
        gi.require_version("Gtk", "4.0")
        gi.require_foreign("cairo")
        from gi.repository import Adw

        ui = (Adw.get_major_version(), Adw.get_minor_version()) >= (1, 4)
    except (ImportError, ValueError):
        ui = False
    shell = shutil.which("gnome-shell")
    version = (
        subprocess.run([shell, "--version"], capture_output=True, text=True).stdout.strip()
        if shell
        else "unavailable"
    )
    target = (
        bool(re.search(r"\b(49|50|51)\b", version)) and os.getenv("XDG_SESSION_TYPE") == "wayland"
    )
    try:
        live = request("doctor")
    except Error:
        live = {}
    return {
        "python": platform.python_version(),
        "gtk4_adwaita": ui,
        "sftp_available": bool(shutil.which("sftp")),
        "guidance": [
            msg
            for ok, msg in [
                (ui, "Install GTK4, Libadwaita 1.4+ and PyGObject with Cairo for desktop views."),
                (target, "Desktop collection requires supported GNOME Shell on Wayland."),
                (live, "Start the user service with daytrace service start."),
            ]
            if not ok
        ],
        "sqlite": sqlite3.sqlite_version,
        "session": os.getenv("XDG_SESSION_TYPE", "unknown"),
        "shell": version,
        "desktop_target": target,
        "os": platform.freedesktop_os_release().get("PRETTY_NAME", "unknown")
        if os.path.exists("/etc/os-release")
        else "unknown",
        "login_service": startup(),
        "database": "offline" if p.db.exists() else "not created",
        "service": "unreachable" if p.socket.exists() else "offline",
        "collector": "unknown",
    } | live


def run():
    parser = argparse.ArgumentParser(prog="daytrace")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("doctor")
    for op in ("status", "pause", "resume"):
        commands.add_parser(op)
    commands.add_parser("service").add_argument("verb", choices=["start", "stop"])
    runner = commands.add_parser("run")
    runner.add_argument("--agent", required=True)
    runner.add_argument("--project")
    runner.add_argument(
        "--directory",
        action="store_true",
        help="Allow matching current directory against saved projects",
    )
    runner.add_argument("command", nargs=argparse.REMAINDER)
    commands.add_parser("mark").add_argument("state", choices=MARKERS)
    commands.add_parser("ui").add_argument("--demo", action="store_true")
    port = commands.add_parser("sessions")
    port.add_argument("operation", choices=["export", "import"])
    port.add_argument("path")
    port.add_argument("--device")
    admin = commands.add_parser("database")
    admin.add_argument(
        "verb",
        choices=[
            "validate",
            "stats",
            "retention",
            "backup",
            "backups",
            "restore",
            "auto-on",
            "auto-off",
        ],
    )
    admin.add_argument("--name")
    admin.add_argument("--confirm")
    goal = commands.add_parser("goals")
    goal.add_argument("verb", choices=["add", "remove", "list"])
    goal.add_argument("--kind", choices=["category", "project", "limit", "continuous"])
    goal.add_argument("--target")
    goal.add_argument("--minutes", type=int)
    goal.add_argument("--notify", action="store_true")
    goal.add_argument("--id", type=int)
    dev = commands.add_parser("devices")
    dev.add_argument("verb", choices=["list", "add", "remove"])
    dev.add_argument("name", nargs="?")
    dev.add_argument("--ssh-host")
    commands.add_parser("sync").add_argument("name")
    integration = commands.add_parser("integrations")
    integration.add_argument("verb", choices=["doctor", "setup", "remove"])
    integration.add_argument("tool", nargs="?", choices=["codex", "claude"])
    args = parser.parse_args()
    if args.action == "integrations":
        from . import integrations

        if args.verb == "doctor":
            print(json.dumps(integrations.doctor(), indent=2))
        elif args.tool:
            integrations.manage(args.tool, args.verb == "setup")
            print("Settings checked. Review hooks and trust prompts in your agent.")
        else:
            parser.error("Choose codex or claude")
        return 0
    if args.action == "database":
        print(
            json.dumps(
                request("database", action=args.verb, name=args.name, confirm=args.confirm),
                indent=2,
            )
        )
        return 0
    if args.action == "goals":
        print(
            json.dumps(
                request(
                    "goals",
                    action=args.verb,
                    kind=args.kind,
                    target=args.target,
                    minutes=args.minutes,
                    notify=args.notify,
                    id=args.id,
                ),
                indent=2,
            )
        )
        return 0
    if args.action == "devices":
        print(
            json.dumps(
                request("devices", action=args.verb, name=args.name, ssh_host=args.ssh_host),
                indent=2,
            )
        )
        return 0
    if args.action == "sync":
        from .devices import sync

        return sync(args.name)
    if args.action == "sessions":
        from .transfer import transfer

        return transfer(args.operation, args.path, args.device)
    if args.action == "ui":
        try:
            from .ui.app import launch
        except (ValueError, ImportError) as e:
            raise Error(
                "Install GTK4, Libadwaita and PyGObject with Cairo to open DayTrace."
            ) from e

        return launch(args.demo)
    if args.action == "run":
        return wrap(args.agent, args.project, args.command, args.directory)
    if args.action == "mark":
        return marker(args.state)
    if args.action == "doctor":
        print(json.dumps(doctor(), indent=2))
    elif args.action == "service":
        return subprocess.call(["systemctl", "--user", args.verb, "daytrace.service"])
    else:
        print(json.dumps(request(args.action), indent=2))
    return 0


def main():
    try:
        return run()
    except (Error, OSError) as e:
        print(str(e) if isinstance(e, Error) else type(e).__name__, file=sys.stderr)
        return 1
