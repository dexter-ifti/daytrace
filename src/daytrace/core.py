import json
import os
import stat
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class Error(Exception):
    """Safe, user-facing failure."""


class State(StrEnum):
    ACTIVE = "active"
    IDLE = "idle"
    LOCKED = "locked"
    UNKNOWN = "unknown"
    EXCLUDED = "excluded"
    PAUSED = "paused"
    NONE = "none"


DEFAULTS = {
    "enabled": False,
    "automatic_backups": False,
    "titles": False,
    "timeout": 300,
    "retention": 90,
    "desktop": True,
    "agents": True,
}


def log(event: str, error: Exception | None = None):
    print(
        json.dumps({"event": event, "error": type(error).__name__ if error else None}),
        file=sys.stderr,
        flush=True,
    )


def private(path: Path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Error("Expected a private directory owned by this user")


@dataclass(frozen=True)
class Paths:
    db: Path
    socket: Path

    @classmethod
    def current(cls) -> "Paths":
        data = Path(os.getenv("XDG_DATA_HOME") or Path.home() / ".local/share")
        runtime = Path(os.getenv("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}")
        if not data.is_absolute() or not runtime.is_absolute():
            raise Error("Use absolute XDG paths")
        return cls(data / "daytrace/history.sqlite", runtime / "daytrace/service.sock")
