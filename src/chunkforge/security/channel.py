"""Length-framed JSON only: never unpickle an untrusted worker message."""

import json
import socket
import struct
from typing import Any

from chunkforge.core.errors import ResourceLimit


def send(channel: socket.socket, message: dict[str, Any]) -> None:
    data = json.dumps(message).encode()
    if len(data) > 131072:
        raise ResourceLimit("worker control message limit")
    channel.sendall(struct.pack("!I", len(data)) + data)


def receive(channel: socket.socket) -> dict[str, Any]:
    def read(count: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < count:
            part = channel.recv(count - len(chunks))
            if not part:
                raise EOFError("worker channel closed")
            chunks.extend(part)
        return bytes(chunks)

    size = struct.unpack("!I", read(4))[0]
    if size > 131072:
        raise ResourceLimit("worker control message limit")
    result = json.loads(read(size))
    if not isinstance(result, dict):
        raise ValueError("invalid worker message")
    return result
