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
    from chunkforge.parsers.archive import open_archive

    data = source.data
    if data.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        if Path(source.filename).suffix.lower() in {".doc", ".xls", ".ppt"}:
            return "legacy"
        raise UnsupportedFormat("unrecognized OLE container")
    if Path(source.filename).suffix.lower() in {
        ".wav",
        ".mp3",
        ".m4a",
        ".mp4",
        ".webm",
        ".flac",
        ".ogg",
    }:
        return "media"
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"PK"):
        with open_archive(data) as archive:
            names = set(archive.namelist())
            if "META-INF/container.xml" in names:
                return "epub"
            if "mimetype" in names:
                mime = archive.read("mimetype").decode("ascii", errors="strict")
                odf = {
                    "application/vnd.oasis.opendocument.text": "odt",
                    "application/vnd.oasis.opendocument.spreadsheet": "ods",
                    "application/vnd.oasis.opendocument.presentation": "odp",
                }
                if mime in odf:
                    return odf[mime]
            for marker, fmt in [
                ("word/document.xml", "docx"),
                ("xl/workbook.xml", "xlsx"),
                ("ppt/presentation.xml", "pptx"),
            ]:
                if marker in names:
                    return fmt
        raise UnsupportedFormat("unsupported ZIP package")
    if data.startswith(b"{\\rtf"):
        return "rtf"
    if data.startswith((b"\x89PNG", b"\xff\xd8", b"II*\x00", b"MM\x00*")):
        return "image"
    if data.startswith((b"\x1f\x8b",)):
        raise UnsupportedFormat("binary format requires an optional adapter")
    suffix = Path(source.filename).suffix.lower()
    formats = {
        ".txt": "text",
        "": "text",
        ".md": "markdown",
        ".markdown": "markdown",
        ".html": "html",
        ".htm": "html",
        ".csv": "csv",
        ".tsv": "tsv",
        ".json": "json",
        ".jsonl": "jsonl",
        ".xml": "xml",
    }
    formats.update({".ipynb": "notebook", ".eml": "email", ".tex": "latex", ".rtf": "rtf"})
    formats.update(
        dict.fromkeys([".py", ".js", ".ts", ".java", ".c", ".cpp", ".rs", ".go", ".sh"], "code")
    )
    if suffix not in formats:
        raise UnsupportedFormat("unsupported extension; no silent text fallback")
    decode(source)
    return formats[suffix]
