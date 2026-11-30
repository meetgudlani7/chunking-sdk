"""Private subprocess entry point. No raw document text is logged."""

import base64
import json
import resource
import socket
import sys
from pathlib import Path

from chunkforge.config.schema import Config
from chunkforge.core.errors import ChunkForgeError, ResourceLimit
from chunkforge.intelligence.advanced import Response

from .channel import receive, send


def main() -> None:
    from chunkforge import Pipeline

    scratch = Path(sys.argv[1])
    config = Config.model_validate_json((scratch / "config.json").read_text())
    channel = socket.socket(fileno=int(sys.argv[2]))
    resource.setrlimit(resource.RLIMIT_CPU, (int(config.limits.timeout_seconds) + 1,) * 2)
    resource.setrlimit(resource.RLIMIT_FSIZE, (config.limits.max_output_bytes,) * 2)
    resource.setrlimit(resource.RLIMIT_NOFILE, (128, 128))
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (config.limits.memory_mib * 4 * 1024 * 1024,) * 2)

    def broker(url: str, headers: dict[str, str], body: bytes, timeout: float) -> Response:
        send(
            channel,
            {
                "action": "provider",
                "url": url,
                "body": base64.b64encode(body).decode(),
                "timeout": timeout,
            },
        )
        response = receive(channel)
        return Response(
            int(response["status"]),
            base64.b64decode(response["body"]),
            float(response.get("retry_after", 0)),
        )

    def blocked(*args: object, **kwargs: object) -> None:
        raise OSError("worker networking is disabled")

    # Defense in depth; native sandbox mode also prevents OS-level network access.
    socket.create_connection = blocked  # type: ignore[assignment]
    output: dict[str, object]
    try:
        if config.parser.enable_local_services:
            raise ChunkForgeError("local parser services require trusted SDK execution")
        data = (scratch / "input.bin").read_bytes()
        filename = (scratch / "filename.json").read_text()
        result = Pipeline(config, transport=broker).process_bytes(
            data, filename=json.loads(filename)
        )
        output = {"result": result.model_dump(mode="json")}
    except ChunkForgeError as exc:
        output = {"error": {"code": exc.code, "message": str(exc)}}
    except MemoryError:
        output = {"error": {"code": "resource_limit", "message": "worker memory limit"}}
    except Exception:
        output = {
            "error": {"code": "unprocessable_document", "message": "parser or pipeline failed"}
        }
    encoded = json.dumps(output).encode()
    if len(encoded) > config.limits.max_output_bytes:
        encoded = json.dumps(
            {"error": {"code": ResourceLimit.code, "message": "serialized output exceeds limit"}}
        ).encode()
    (scratch / "output.json").write_bytes(encoded)
    channel.close()


if __name__ == "__main__":
    main()
