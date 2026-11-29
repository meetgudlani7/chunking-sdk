from collections.abc import Callable
from typing import cast

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


class RTFParser:
    name = "native_rtf"

    def supports(self, source: Source) -> bool:
        return detect(source) == "rtf"

    def capabilities(self) -> set[str]:
        return {"text"}

    def parse(self, source: Source, context: Context) -> Document:
        try:
            from striprtf.striprtf import rtf_to_text
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[extended]") from exc
        try:
            decoder = cast(Callable[..., str], rtf_to_text)
            text = decoder(source.data.decode("latin-1"), errors="strict")
        except (ValueError, UnicodeError) as exc:
            raise ChunkForgeError("invalid RTF text") from exc
        builder = DocumentBuilder(source, "rtf", "application/rtf")
        builder.add(text, location=SourceLocation(element_path="/rtf"))
        builder.exclusions.append("RTF formatting and embedded objects not decoded")
        return builder.finish()


class LaTeXParser:
    name = "native_latex"

    def supports(self, source: Source) -> bool:
        return detect(source) == "latex"

    def capabilities(self) -> set[str]:
        return {"text", "lossless_decoded_text"}

    def parse(self, source: Source, context: Context) -> Document:
        builder = DocumentBuilder(source, "latex", "text/x-tex")
        builder.add(decode(source), "code", location=SourceLocation(element_path="/latex"))
        builder.warnings.append(
            "LaTeX source retained verbatim; macros/includes are never expanded."
        )
        return builder.finish()
