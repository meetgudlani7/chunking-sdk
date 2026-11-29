from pathlib import Path

from chunkforge.core.errors import UnsupportedFormat
from chunkforge.core.source import Source


def decode(source: Source) -> str:
    try:
        if source.data.startswith((b"\xff\xfe", b"\xfe\xff")):
            text = source.data.decode("utf-16")
        else:
            text = source.data.decode("utf-8")
        if any(ord(c) < 32 and c not in "\t\n\r\f" for c in text):
            raise UnsupportedFormat("binary controls in text")
        return text
    except UnicodeError as exc:
        raise UnsupportedFormat("expected strict UTF-8 or BOM-marked UTF-16") from exc


def detect(source: Source) -> str:
    if source.data.startswith((b"%PDF-", b"PK", b"\x89PNG", b"\xff\xd8", b"\x1f\x8b")):
        raise UnsupportedFormat("binary format is not supported in Phase 1")
    suffix = Path(source.filename).suffix.lower()
    if suffix not in {".txt", ".md", ".markdown", ""}:
        raise UnsupportedFormat("unsupported extension; no silent text fallback")
    decode(source)
    return "markdown" if suffix in {".md", ".markdown"} else "text"
