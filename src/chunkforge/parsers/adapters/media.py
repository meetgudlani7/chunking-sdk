"""Opt-in local FFmpeg + whisper.cpp. No weights are downloaded or audio truncated."""

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class MediaParser:
    name = "whisper_cpp"

    def __init__(self, model_path: str | None = None) -> None:
        self.model_path = model_path

    def supports(self, source: Source) -> bool:
        return detect(source) == "media"

    def capabilities(self) -> set[str]:
        return {"transcription", "time_spans", "requires_native_sandbox"}

    def parse(self, source: Source, context: Context) -> Document:
        if os.environ.get("CHUNKFORGE_NATIVE_SANDBOX") != "1":
            raise BackendUnavailable("media decoding requires native sandbox execution")
        binaries = [shutil.which(name) for name in ("ffmpeg", "ffprobe", "whisper-cli")]
        if not all(binaries) or not self.model_path or not Path(self.model_path).is_file():
            raise BackendUnavailable(
                "install FFmpeg/whisper.cpp and explicitly configure local weights"
            )
        ffmpeg, ffprobe, whisper = [str(binary) for binary in binaries]
        with tempfile.TemporaryDirectory(prefix="chunkforge-media-") as directory:
            scratch = Path(directory)
            input_file = scratch / ("input" + Path(source.filename).suffix.lower())
            input_file.write_bytes(source.data)
            try:
                probe = subprocess.run(
                    [
                        ffprobe,
                        "-v",
                        "error",
                        "-protocol_whitelist",
                        "file,pipe",
                        "-show_entries",
                        "format=duration",
                        "-of",
                        "json",
                        str(input_file),
                    ],
                    check=True,
                    timeout=5,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                )
                duration = float(json.loads(probe.stdout)["format"]["duration"])
                if not 0 < duration <= 300:
                    raise ResourceLimit(
                        "media duration must be <= 300 seconds; no truncation performed"
                    )
                wav, output = scratch / "audio.wav", scratch / "transcript"
                subprocess.run(
                    [
                        ffmpeg,
                        "-v",
                        "error",
                        "-protocol_whitelist",
                        "file,pipe",
                        "-i",
                        str(input_file),
                        "-vn",
                        "-ar",
                        "16000",
                        "-ac",
                        "1",
                        "-c:a",
                        "pcm_s16le",
                        str(wav),
                    ],
                    check=True,
                    timeout=15,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if wav.stat().st_size > 20 * 1024 * 1024:
                    raise ResourceLimit("decoded audio limit")
                subprocess.run(
                    [
                        whisper,
                        "-ng",
                        "-m",
                        self.model_path,
                        "-f",
                        str(wav),
                        "-oj",
                        "-of",
                        str(output),
                    ],
                    check=True,
                    timeout=25,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                result_file = output.with_suffix(".json")
                if result_file.stat().st_size > context.max_output_chars:
                    raise ResourceLimit("transcript output limit")
                result = json.loads(result_file.read_text())
            except (subprocess.SubprocessError, OSError, ValueError, KeyError) as exc:
                raise BackendUnavailable("local transcription failed") from exc
        builder = DocumentBuilder(source, "media", "application/octet-stream")
        for index, segment in enumerate(result.get("transcription", [])):
            offsets = segment["offsets"]
            builder.add(
                segment["text"],
                location=SourceLocation(
                    time_start=offsets["from"] / 1000,
                    time_end=offsets["to"] / 1000,
                    element_path=f"/transcript/{index}",
                ),
            )
        if not builder.offset:
            raise ChunkForgeError("transcription produced no text")
        builder.exclusions.append(
            "Audio transcription only; video visuals/non-speech information excluded"
        )
        builder.warnings.append(
            "Machine transcription is uncertain; verify against original timestamps."
        )
        return builder.finish()
