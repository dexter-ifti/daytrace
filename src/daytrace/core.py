import json
import os
import stat
import sys
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class Error(Exception):
    """Safe, user-facing failure."""


def private_file(path: Path):
    """Create or validate a single-owner regular file without following links."""
    try:
        fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    except OSError as exc:
        raise Error("Unsafe or inaccessible private file") from exc
    with os.fdopen(fd, "rb+"):
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.getuid():
            raise Error("Expected an owned regular file")
        os.fchmod(fd, 0o600)


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise Error("Duplicate JSON field")
    return result


class State(StrEnum):
    ACTIVE = "active"
    IDLE = "idle"
    PASSIVE = "passive"
    SUSPENDED = "suspended"
    LOCKED = "locked"
    UNKNOWN = "unknown"
    EXCLUDED = "excluded"
    PAUSED = "paused"
    NONE = "none"


DEFAULTS = {
    "enabled": False,
    "automatic_backups": False,
    "onboarded": False,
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
