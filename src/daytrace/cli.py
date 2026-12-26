import argparse
import json
import os
import platform
import shutil
import sqlite3
import subprocess
import sys

from . import __version__
from .agents import MARKERS, marker, wrap
from .core import Error, Paths
from .ipc import request


def doctor():
    p = Paths.current()
    try:
        import gi

        gi.require_version("Adw", "1")
        gi.require_version("Gtk", "4.0")
        ui = True
    except (ImportError, ValueError):
        ui = False
    shell = shutil.which("gnome-shell")
    try:
        live = request("doctor")
    except Error:
        live = {}
    return {
        "python": platform.python_version(),
        "gtk4_adwaita": ui,
        "sqlite": sqlite3.sqlite_version,
        "session": os.getenv("XDG_SESSION_TYPE", "unknown"),
        "shell": subprocess.run([shell, "--version"], capture_output=True, text=True).stdout.strip()
        if shell
        else "unavailable",
        "database": "offline" if p.db.exists() else "not created",
        "service": "unchecked" if p.socket.exists() else "offline",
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
    args = parser.parse_args()
    if args.action == "sessions":
        from .transfer import transfer

        return transfer(args.operation, args.path)
    if args.action == "ui":
        from .ui.app import launch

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
