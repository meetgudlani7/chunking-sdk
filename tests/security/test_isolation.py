import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from chunkforge.config.schema import AdvancedConfig, Config, IntelligenceConfig, Limits
from chunkforge.core.errors import DeadlineExceeded, ResourceLimit
from chunkforge.intelligence.advanced import Response
from chunkforge.security.isolation import process_isolated
from chunkforge.security.sandbox import sandbox_command

NATIVE = shutil.which("sandbox-exec") if sys.platform == "darwin" else shutil.which("bwrap")


@pytest.mark.skipif(not NATIVE, reason="native sandbox runtime not installed")
def test_actual_sandbox_text() -> None:
    result = process_isolated(b"Original text", filename="../x.txt")
    assert result.chunks[0].content == "Original text"
    assert result.diagnostics.isolation == "sandbox"
    assert result.diagnostics.worker_peak_rss_bytes > 0
    assert result.document.filename == "x.txt"


@pytest.mark.skipif(not NATIVE, reason="native sandbox runtime not installed")
def test_native_blocks_network_and_outside_files(tmp_path: Path) -> None:
    outside = tmp_path / "private.txt"
    outside.write_text("must not be readable")
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    program = """
import socket,sys
blocked=0
try:
    open(sys.argv[1]).read()
except (PermissionError, FileNotFoundError):
    blocked += 1
try:
    socket.create_connection(('1.1.1.1',80),timeout=0.5)
except OSError:
    blocked += 1
assert blocked == 2, blocked
print('restrictions verified')
"""
    command = sandbox_command([sys.executable, "-c", program, str(outside)], scratch, Config())
    result = subprocess.run(command, capture_output=True, text=True, timeout=10)
    assert result.returncode == 0, result.stderr
    assert "restrictions verified" in result.stdout


def test_worker_deadline_and_memory() -> None:
    with pytest.raises(DeadlineExceeded):
        process_isolated(
            b"text",
            filename="x.txt",
            isolation="process",
            config=Config(limits=Limits(timeout_seconds=0.05)),
        )
    with pytest.raises(ResourceLimit):
        process_isolated(
            b"text" * 10000,
            filename="x.txt",
            isolation="process",
            config=Config(limits=Limits(memory_mib=32)),
        )


@pytest.mark.skipif(not NATIVE, reason="native sandbox runtime not installed")
def test_parent_broker_keeps_real_key_out_of_worker(monkeypatch) -> None:
    monkeypatch.setenv("GROQ_API_KEY", "synthetic-private-key")
    seen = []

    def transport(url, headers, body, timeout):
        assert headers["Authorization"] == "Bearer synthetic-private-key"
        assert b"synthetic-private-key" not in body
        seen.append(1)
        content = json.dumps({"domain": "general", "confidence": 0.9})
        return Response(200, json.dumps({"choices": [{"message": {"content": content}}]}).encode())

    config = Config(
        intelligence=IntelligenceConfig(
            mode="advanced",
            advanced=AdvancedConfig(
                allow_remote=True, server_approved=True, free_tier_confirmed=True
            ),
        )
    )
    result = process_isolated(b"Hello", filename="x.txt", config=config, transport=transport)
    assert len(seen) == 1
    assert result.diagnostics.provider_calls == 1
    assert result.diagnostics.effective_mode == "advanced"
    assert "synthetic-private-key" not in result.model_dump_json()


def test_failed_sandbox_start_does_not_leak_descriptors(monkeypatch) -> None:
    import psutil

    from chunkforge.core.errors import BackendUnavailable
    from chunkforge.security import isolation

    def unavailable(*args):
        raise BackendUnavailable("synthetic missing runtime")

    monkeypatch.setattr(isolation, "sandbox_command", unavailable)
    process = psutil.Process()
    before = process.num_fds()
    for _ in range(10):
        with pytest.raises(BackendUnavailable, match="synthetic"):
            process_isolated(b"fixture", filename="fixture.txt")
    assert process.num_fds() == before
