import re
from pathlib import Path

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.element import Element
from chunkforge.core.errors import UnsupportedFormat
from chunkforge.core.source import Source, SourceLocation, stable_id
from chunkforge.parsers.detect import decode, detect


class TextParser:
    name = "native_text"

    def supports(self, source: Source) -> bool:
        try:
            return detect(source) == "text"
        except UnsupportedFormat:
            return False

    def capabilities(self) -> set[str]:
        return {"text", "character_offsets", "paragraphs", "lossless_decoded_text"}

    def parse(self, source: Source, context: Context) -> Document:
        text = decode(source)
        ends = [m.end() for m in re.finditer(r"(?:\r?\n)[ \t]*(?:\r?\n)+", text)]
        ends.append(len(text))
        elements: list[Element] = []
        start = 0
        for end in ends:
            if end == start:
                continue
            eid = stable_id("el", source.source_hash, start, end, len(elements))
            elements.append(
                Element(
                    id=eid,
                    kind="paragraph",
                    text=text[start:end],
                    original_text=text[start:end],
                    order=len(elements),
                    source=(SourceLocation(char_start=start, char_end=end),),
                )
            )
            start = end
        return Document(
            id=stable_id("doc", source.source_hash, "text"),
            filename=Path(source.filename).name,
            format="text",
            mime="text/plain",
            source_hash=source.source_hash,
            original_text=text,
            elements=tuple(elements),
            root_ids=tuple(e.id for e in elements),
            diagnostics=("Strict decoding; no normalization or exclusions.",),
        )
