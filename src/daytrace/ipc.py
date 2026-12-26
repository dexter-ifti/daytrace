import json
import os
import socket
import struct

from .core import Error, Paths, unique

LIMIT = 65536
MAX_REPLY = 8 * 1024 * 1024


def peer(sock) -> bool:
    return (
        struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        == os.getuid()
    )


def request(op: str, **fields):
    msg = json.dumps({"v": 1, "op": op, **fields}).encode() + b"\n"
    if len(msg) > LIMIT:
        raise Error("Request too large")
    try:
        with socket.socket(socket.AF_UNIX) as sock:
            sock.settimeout(5)
            sock.connect(str(Paths.current().socket))
            if not peer(sock):
                raise Error("Unexpected service owner")
            sock.sendall(msg)
            with sock.makefile("rb") as stream:
                line = stream.readline(MAX_REPLY + 1)
                if len(line) > MAX_REPLY or not line.endswith(b"\n"):
                    raise Error("Invalid service response")
                reply = json.loads(line, object_pairs_hook=unique)
            if not isinstance(reply, dict) or set(reply) not in ({"data"}, {"error"}):
                raise Error("Invalid service response")
            if "error" in reply:
                message = reply["error"]
                if message not in (
                    "Invalid request or value",
                    "Tracking paused or agent integration disabled",
                    "Result too large. Select a shorter period.",
                    "Session no longer tracked",
                    "Conflicting session identifier",
                    "Invalid message",
                    "Storage operation failed",
                    "Select a shorter period",
                ):
                    raise Error("Service rejected request. Check parameters and permissions.")
                raise Error(message)
            return reply["data"]
    except (OSError, ValueError, KeyError, RecursionError) as e:
        raise Error("Service unavailable. Run daytrace service start.") from e
