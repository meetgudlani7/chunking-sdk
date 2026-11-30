import ast

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


class SourceCodeParser:
    name = "native_code"

    def supports(self, source: Source) -> bool:
        return detect(source) == "code"

    def capabilities(self) -> set[str]:
        return {"text", "code", "line_paths", "lossless_decoded_text"}

    def parse(self, source: Source, context: Context) -> Document:
        text = decode(source)
        builder = DocumentBuilder(source, "code", "text/plain")
        if source.filename.endswith(".py"):
            try:
                ast.parse(text)
            except (SyntaxError, RecursionError):
                builder.warnings.append(
                    "Invalid Python syntax; line-aware chunking remains available"
                )
        else:
            builder.warnings.append("Language grammar not installed; line-aware code fallback")
        builder.add(text, "code", location=SourceLocation(element_path="/source"))
        return builder.finish()
