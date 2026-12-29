"""Opt-in, exact-group JSON changes. Never read hook stdin."""

import json
import os
import shutil
import tempfile
from pathlib import Path

from .core import Error
from .ipc import request
from .storage import require

EVENTS = {
    "SessionStart": "opened",
    "UserPromptSubmit": "submitted",
    "Stop": "stopped",
    "Interrupt": "interrupted",
    "SessionEnd": "closed",
    "PreToolUse": "tool_start",
    "PostToolUse": "tool_end",
}


def groups(tool, legacy=False):
    # Before hooks could open sessions the commands carried no agent name.
    name = "" if legacy else f" --agent {tool}"
    events = EVENTS | (
        {"StopFailure": "failure", "PostToolUseFailure": "tool_failed"} if tool == "claude" else {}
    )
    return {
        event: {
            "hooks": [{"type": "command", "command": f"daytrace mark {state}{name} </dev/null"}]
        }
        for event, state in events.items()
    }


def config(tool):
    return Path.home() / (".claude/settings.json" if tool == "claude" else ".codex/hooks.json")


def read(path):
    from .core import unique

    require(not path.is_symlink() and not path.parent.is_symlink())
    if not path.exists():
        return b"", {}
    info = path.stat()
    require(
        path.is_file()
        and info.st_uid == os.getuid()
        and info.st_nlink == 1
        and info.st_size <= 1048576
    )
    with path.open("rb") as stream:
        raw = stream.read(1048577)
    require(len(raw) <= 1048576)
    try:
        data = json.loads(raw, object_pairs_hook=unique, parse_constant=lambda _: require(False))
    except (RecursionError, ValueError) as exc:
        raise Error("Invalid integration JSON. Settings unchanged.") from exc
    require(isinstance(data, dict) and isinstance(data.get("hooks", {}), dict))
    return raw, data


def manage(tool, install):
    path = config(tool)
    raw, data = read(path)
    if not raw and not install:
        return
    hooks = data.setdefault("hooks", {})
    changed = False
    for key, group in groups(tool, True).items():
        entries = hooks.get(key, [])
        require(isinstance(entries, list))
        if group in entries:
            entries.remove(group)
            if not entries:
                del hooks[key]
            changed = True
    for key, group in groups(tool).items():
        entries = hooks.get(key, [])
        require(isinstance(entries, list))
        if install and group not in entries:
            hooks[key] = [*entries, group]
            changed = True
        if not install and group in entries:
            entries.remove(group)
            if not entries:
                del hooks[key]
            changed = True
    if not changed:
        return
    path.parent.mkdir(mode=0o700, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            encoded = json.dumps(data, indent=2, allow_nan=False).encode() + b"\n"
            require(len(encoded) <= 1048576)
            f.write(encoded)
            f.flush()
            os.fsync(f.fileno())
            require(read(path)[0] == raw)
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def doctor():
    try:
        health = request("integrations")
    except Error:
        health = {"service": "offline"}
    for tool in ("codex", "claude"):
        try:
            raw, data = read(config(tool))
            hooks = data.get("hooks", {})
            installed = [
                k
                for k, v in groups(tool).items()
                if isinstance(hooks.get(k), list) and v in hooks[k]
            ]
            status = (
                "configured"
                if len(installed) == len(groups(tool))
                else "partial"
                if installed
                else "outdated"
                if any(
                    isinstance(hooks.get(k), list) and v in hooks[k]
                    for k, v in groups(tool, True).items()
                )
                else "absent"
            )
        except (Error, OSError):
            status = "unreadable"
            installed = []
        health[tool] = dict(
            detected=bool(shutil.which(tool)),
            configuration=status,
            installed=installed,
            available=list(groups(tool)),
            unsupported=["inference", "automatic waits", "parallel tool durations", "billing"],
        )
    return health
