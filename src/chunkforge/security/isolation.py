"""Bounded subprocess execution with optional native filesystem/network sandbox."""

import base64
import hashlib
import json
import os
import select
import signal
import socket
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from time import monotonic
from typing import Literal

import psutil

from chunkforge.config.schema import Config
from chunkforge.core.errors import (
    BackendUnavailable,
    ChunkForgeError,
    DeadlineExceeded,
    InvalidConfiguration,
    ResourceLimit,
    UnsupportedFormat,
)
from chunkforge.intelligence.advanced import Response, Transport, http_transport
from chunkforge.intelligence.budget import BudgetLedger
from chunkforge.pipeline.engine import Result

from .channel import receive, send
from .sandbox import sandbox_command

ERRORS = {
    cls.code: cls
    for cls in (
        BackendUnavailable,
        ChunkForgeError,
        DeadlineExceeded,
        InvalidConfiguration,
        ResourceLimit,
        UnsupportedFormat,
    )
}


def process_isolated(
    data: bytes,
    *,
    filename: str,
    config: Config | None = None,
    isolation: Literal["sandbox", "process"] = "sandbox",
    budget: BudgetLedger | None = None,
    transport: Transport = http_transport,
) -> Result:
    config = config or Config()
    if len(data) > config.limits.max_input_bytes:
        raise ResourceLimit("input exceeds byte limit")
    # Resolve trusted setup paths before changing the worker's working directory.
    embeddings = config.intelligence.embeddings
    if embeddings.model_dir:
        embeddings = embeddings.model_copy(
            update={"model_dir": str(Path(embeddings.model_dir).resolve())}
        )
    chunking = config.chunking
    if chunking.tokenizer_path:
        chunking = chunking.model_copy(
            update={"tokenizer_path": str(Path(chunking.tokenizer_path).resolve())}
        )
    parser_policy = config.parser
    if parser_policy.whisper_model:
        parser_policy = parser_policy.model_copy(
            update={"whisper_model": str(Path(parser_policy.whisper_model).resolve())}
        )
    config = config.model_copy(
        update={
            "chunking": chunking,
            "parser": parser_policy,
            "intelligence": config.intelligence.model_copy(update={"embeddings": embeddings}),
        }
    )
    ledger = budget or BudgetLedger()
    cfg = config.intelligence.advanced
    key = os.environ.get(cfg.api_key_env, "")
    account = cfg.provider + ":" + hashlib.sha256(key.encode()).hexdigest()
    approved = cfg.provider == "llamacpp" or (
        cfg.allow_remote and cfg.server_approved and cfg.free_tier_confirmed and bool(key)
    )
    urls = {
        "groq": "https://api.groq.com/openai/v1/chat/completions",
        "gemini": "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
        "openrouter": "https://openrouter.ai/api/v1/chat/completions",
        "llamacpp": cfg.local_url,
    }
    with (
        tempfile.TemporaryDirectory(prefix="chunkforge-worker-") as temporary,
        ExitStack() as sockets,
    ):
        scratch = Path(temporary).resolve()
        (scratch / "input.bin").write_bytes(data)
        (scratch / "filename.json").write_text(json.dumps(Path(filename.replace("\\", "/")).name))
        (scratch / "config.json").write_text(config.model_dump_json(by_alias=True))
        parent, child = socket.socketpair()
        sockets.enter_context(parent)
        sockets.enter_context(child)
        command = [
            sys.executable,
            "-m",
            "chunkforge.security.worker",
            str(scratch),
            str(child.fileno()),
        ]
        if isolation == "sandbox":
            command = sandbox_command(command, scratch, config)
        env = {
            "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
            "HOME": str(scratch),
            "TMPDIR": str(scratch),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1",
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "TOKENIZERS_PARALLELISM": "false",
        }
        if isolation == "sandbox":
            env["CHUNKFORGE_NATIVE_SANDBOX"] = "1"
        if approved and cfg.provider != "llamacpp":
            env[cfg.api_key_env] = (
                "parent-broker-placeholder"  # Never expose the actual key to parsers.
            )
        process = subprocess.Popen(
            command,
            pass_fds=(child.fileno(),),
            env=env,
            cwd=scratch,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        child.close()
        start = monotonic()
        calls = reserved = 0
        peak_rss = 0
        try:
            monitor = psutil.Process(process.pid)
            while process.poll() is None:
                remaining = config.limits.timeout_seconds - (monotonic() - start)
                if remaining <= 0:
                    raise DeadlineExceeded("worker deadline exceeded")
                try:
                    rss = sum(
                        p.memory_info().rss
                        for p in [monitor, *monitor.children(recursive=True)]
                        if p.is_running()
                    )
                    peak_rss = max(peak_rss, rss)
                    if rss > config.limits.memory_mib * 1024 * 1024:
                        raise ResourceLimit("worker process-tree memory limit")
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
                ready, _, _ = select.select([parent], [], [], min(0.05, remaining))
                if not ready:
                    continue
                parent.settimeout(min(1, remaining))
                try:
                    message = receive(parent)
                except EOFError:
                    process.wait(timeout=max(0.01, remaining))
                    break
                if message.get("action") != "provider" or message.get("url") != urls[cfg.provider]:
                    raise ChunkForgeError("invalid worker broker request")
                response = Response(503, b"")
                body = base64.b64decode(message.get("body", ""), validate=True)
                payload = json.loads(body)
                reservation = len(body) + cfg.max_completion_tokens + 128
                allowed = (
                    approved
                    and config.intelligence.mode == "advanced"
                    and calls < cfg.max_calls_per_document
                    and reserved + reservation <= cfg.max_total_tokens_per_document
                    and payload.get("model") == cfg.model
                    and "tools" not in payload
                    and payload.get("max_completion_tokens") == cfg.max_completion_tokens
                )
                if cfg.provider == "openrouter":
                    allowed = (
                        allowed
                        and cfg.model.endswith(":free")
                        and payload.get("provider")
                        == {"allow_fallbacks": False, "max_price": {"prompt": 0, "completion": 0}}
                    )
                if allowed:
                    try:
                        ledger.reserve(
                            account, reservation, cfg.account_max_calls, cfg.account_max_tokens
                        )
                        calls += 1
                        reserved += reservation
                        headers = {"Content-Type": "application/json"}
                        if key and cfg.provider != "llamacpp":
                            headers["Authorization"] = "Bearer " + key
                        response = transport(
                            urls[cfg.provider], headers, body, min(cfg.timeout_seconds, remaining)
                        )
                        if response.status == 200:
                            ledger.success(account)
                        else:
                            ledger.failure(account, response.retry_after)
                    except BackendUnavailable:
                        response = Response(503, b"")
                send(
                    parent,
                    {
                        "status": response.status,
                        "body": base64.b64encode(response.body).decode(),
                        "retry_after": response.retry_after,
                    },
                )
            output = scratch / "output.json"
            if not output.is_file():
                raise BackendUnavailable(
                    "worker could not finish; sandbox/runtime may be unavailable"
                )
            if output.stat().st_size > config.limits.max_output_bytes:
                raise ResourceLimit("worker serialized output limit")
            payload = json.loads(output.read_bytes())
            if "error" in payload:
                error = payload["error"]
                raise ERRORS.get(error["code"], ChunkForgeError)(error["message"])
            result = Result.model_validate(payload["result"])
            diagnostics = result.diagnostics.model_copy(
                update={
                    "isolation": isolation,
                    "worker_peak_rss_bytes": peak_rss,
                    "provider_calls": calls,
                    "provider_reserved_tokens": reserved,
                }
            )
            return result.model_copy(update={"diagnostics": diagnostics})
        finally:
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            parent.close()
