import json
import subprocess
from io import BytesIO
from pathlib import Path

import pytest

from chunkforge.config.schema import Config, ParserConfig
from chunkforge.core.context import Context, UnicodeTokenizer
from chunkforge.core.errors import BackendUnavailable
from chunkforge.core.source import Source
from chunkforge.parsers.adapters.legacy import LegacyParser
from chunkforge.parsers.adapters.media import MediaParser


def test_legacy_refuses_unsandboxed_execution(monkeypatch) -> None:
    monkeypatch.delenv("CHUNKFORGE_NATIVE_SANDBOX", raising=False)
    with pytest.raises(BackendUnavailable, match="sandbox"):
        LegacyParser().parse(Source(filename="x.doc", data=b"x"), Context(UnicodeTokenizer()))


def test_legacy_conversion_contract_and_identity(monkeypatch) -> None:
    docx = pytest.importorskip("docx")
    from chunkforge.parsers.adapters import legacy

    document = docx.Document()
    document.add_paragraph("Converted content")
    buffer = BytesIO()
    document.save(buffer)
    monkeypatch.setenv("CHUNKFORGE_NATIVE_SANDBOX", "1")
    monkeypatch.setattr(legacy.shutil, "which", lambda name: "/synthetic/libreoffice")

    def run(command, **kwargs):
        target = Path(command[-1]).with_suffix(".docx")
        target.write_bytes(buffer.getvalue())
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(legacy.subprocess, "run", run)
    source = Source(filename="x.doc", data=b"original binary")
    result = LegacyParser().parse(source, Context(UnicodeTokenizer()))
    assert result.original_text == "Converted content\n"
    assert result.source_hash == source.source_hash
    assert result.metadata["parse_coverage"] == "partial"


def test_media_transcription_contract(monkeypatch, tmp_path: Path) -> None:
    from chunkforge.parsers.adapters import media

    model = tmp_path / "model.bin"
    model.write_bytes(b"synthetic weights placeholder; not executed")
    monkeypatch.setenv("CHUNKFORGE_NATIVE_SANDBOX", "1")
    monkeypatch.setattr(media.shutil, "which", lambda name: "/synthetic/" + name)

    def run(command, **kwargs):
        if command[0].endswith("ffprobe"):
            return subprocess.CompletedProcess(command, 0, stdout=b'{"format":{"duration":"1.5"}}')
        if command[0].endswith("ffmpeg"):
            Path(command[-1]).write_bytes(b"waveform")
        if command[0].endswith("whisper-cli"):
            output = Path(command[-1]).with_suffix(".json")
            output.write_text(
                json.dumps(
                    {"transcription": [{"text": "Hello", "offsets": {"from": 0, "to": 1500}}]}
                )
            )
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(media.subprocess, "run", run)
    result = MediaParser(str(model)).parse(
        Source(filename="x.wav", data=b"original audio"), Context(UnicodeTokenizer())
    )
    assert result.original_text == "Hello"
    assert result.elements[0].source[0].time_end == 1.5
    assert result.metadata["parse_coverage"] == "partial"


def test_media_and_legacy_disabled_by_default() -> None:
    from chunkforge import Pipeline

    for data, filename in [(b"RIFF", "x.wav"), (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "x.doc")]:
        with pytest.raises(BackendUnavailable, match="disabled"):
            Pipeline().process_bytes(data, filename=filename)
    with pytest.raises(BackendUnavailable):
        Pipeline(Config(parser=ParserConfig(enable_media=True))).process_bytes(
            b"RIFF", filename="x.wav"
        )
