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

LOGIN_HINT = "To keep recording after you log in again run systemctl --user enable daytrace.service"


def probe(*args):
    try:
        result = subprocess.run(
            args, capture_output=True, timeout=4, env=dict(os.environ, LC_ALL="C")
        )
        if result.returncode == 0:
            return result.stdout.decode(errors="replace").strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    return ""


def doctor():
    from pathlib import Path

    from . import integrations

    p = Paths.current()
    try:
        import gi

        gi.require_version("Adw", "1")
        gi.require_version("Gtk", "4.0")
        gi.require_foreign("cairo")
        from gi.repository import Adw, Gtk

        ui = (Adw.get_major_version(), Adw.get_minor_version()) >= (1, 4)
        gtk = f"{Gtk.get_major_version()}.{Gtk.get_minor_version()}"
        adw = f"{Adw.get_major_version()}.{Adw.get_minor_version()}"
    except (ImportError, ValueError):
        ui = False
        gtk = adw = "unavailable"

    def allowed(value, *choices):
        return value if value in choices else "unknown"

    try:
        distro = platform.freedesktop_os_release()
    except OSError:
        distro = {}
    release = distro.get("VERSION_ID", "")
    match = re.fullmatch(
        r"GNOME Shell (\d{1,3}(?:\.\d{1,3}){0,2})", probe("gnome-shell", "--version")
    )
    version = match[1] if match else "unknown"
    session = allowed(os.getenv("XDG_SESSION_TYPE"), "wayland", "x11", "tty")
    target = version.split(".")[0] in ("48", "49", "50", "51") and session == "wayland"
    desktop = os.getenv("XDG_CURRENT_DESKTOP", "").upper().split(":")
    uuid = "daytrace@daytrace.xyz"
    info = probe("gnome-extensions", "info", uuid)
    installed = bool(info) or any(
        (root / "gnome-shell/extensions" / uuid / "metadata.json").is_file()
        for root in (p.db.parent.parent, Path("/usr/share"), Path("/usr/local/share"))
    )
    state = re.search(r"^\s*State: (\w+)", info, re.M)
    active = allowed(
        state[1] if state else "",
        "ACTIVE",
        "ENABLED",
        "DISABLED",
        "INACTIVE",
        "ERROR",
        "OUT_OF_DATE",
        "INITIALIZED",
    )
    try:
        live = request("doctor")
    except Error:
        live = {}
    agents = integrations.doctor()
    collector = allowed(live.get("collector"), "connected", "offline")
    database = (
        allowed(live.get("database"), "ok", "failed")
        if live
        else ("offline" if p.db.exists() else "not created")
    )
    login = allowed(startup(), "enabled", "disabled", "static", "masked")
    return {
        "daytrace": __version__,
        "os": allowed(
            distro.get("ID"),
            "ubuntu",
            "fedora",
            "debian",
            "arch",
            "opensuse-tumbleweed",
            "opensuse-leap",
            "rhel",
            "centos",
            "almalinux",
            "rocky",
        ),
        "os_version": release if re.fullmatch(r"[0-9]{1,4}(\.[0-9]{1,2})?", release) else "unknown",
        "desktop": next((d for d in ("GNOME", "KDE", "XFCE") if d in desktop), "unknown"),
        "python": platform.python_version(),
        "gtk4_adwaita": ui,
        "gtk": gtk,
        "adwaita": adw,
        "sftp_available": bool(shutil.which("sftp")),
        "systemctl_available": bool(shutil.which("systemctl")),
        "sqlite": sqlite3.sqlite_version,
        "session": session,
        "shell": version,
        "desktop_target": target,
        "extension_installed": installed,
        "extension_state": active,
        "login_service": login,
        "database": database,
        "service": "running"
        if live.get("service") == "running"
        else "unreachable"
        if p.socket.exists()
        else "offline",
        "collector": collector,
        "agents": {
            k: {"configuration": agents[k]["configuration"], "detected": agents[k]["detected"]}
            for k in ("claude", "codex")
        },
        "guidance": [
            msg
            for ok, msg in [
                (ui, "Install GTK4, Libadwaita 1.4+ and PyGObject with Cairo for desktop views."),
                (target, "Desktop collection requires GNOME Shell 48–51 on Wayland."),
                (live, "Run systemctl --user daemon-reload then daytrace service start."),
                (
                    database != "failed",
                    "Pause, preserve the stopped database and seek recovery help.",
                ),
                (installed, "Install the bundled extension or the release ZIP."),
                (
                    active in ("ACTIVE", "ENABLED"),
                    "Log in again and check DayTrace in GNOME Extensions.",
                ),
                (
                    collector == "connected",
                    "Check extension and service, then wait 15 seconds and retry.",
                ),
                (login != "disabled", LOGIN_HINT + "."),
                (
                    all(
                        agents[k]["configuration"] not in ("partial", "outdated", "unreadable")
                        for k in ("claude", "codex")
                    ),
                    "Review optional hook files with daytrace integrations doctor locally.",
                ),
            ]
            if not ok
        ],
    }


def run():
    parser = argparse.ArgumentParser(prog="daytrace")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("doctor").add_argument("--export", metavar="NEW_FILE")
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
    mark = commands.add_parser("mark")
    mark.add_argument("state", choices=MARKERS)
    mark.add_argument("--agent", help="Let a provider hook open a session for its own process")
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
        return marker(args.state, args.agent)
    if args.action == "doctor":
        if args.export:
            from .privacy import write_file

            write_file(args.export, doctor(), "json")
        else:
            print(json.dumps(doctor(), indent=2))
    elif args.action == "service":
        return subprocess.call(["systemctl", "--user", args.verb, "daytrace.service"])
    else:
        print(json.dumps(request(args.action), indent=2))
        if args.action == "resume" and startup() == "disabled":
            print(LOGIN_HINT, file=sys.stderr)
    return 0


def main():
    try:
        return run()
    except (Error, OSError) as e:
        print(str(e) if isinstance(e, Error) else type(e).__name__, file=sys.stderr)
        return 1
