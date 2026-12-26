import json
import os
import socket
import struct

from .core import Error, Paths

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
                reply = json.loads(stream.readline(MAX_REPLY))
            if "error" in reply:
                raise Error(reply["error"])
            return reply["data"]
    except (OSError, ValueError, KeyError) as e:
        raise Error("Service unavailable. Run daytrace service start.") from e
