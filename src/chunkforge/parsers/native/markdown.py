import re
from pathlib import Path

from markdown_it import MarkdownIt

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.element import Element, ElementKind, HeadingPayload
from chunkforge.core.errors import UnsupportedFormat
from chunkforge.core.source import Source, SourceLocation, stable_id
from chunkforge.parsers.detect import decode, detect


class MarkdownParser:
    name = "native_markdown"

    def supports(self, source: Source) -> bool:
        try:
            return detect(source) == "markdown"
        except UnsupportedFormat:
            return False

    def capabilities(self) -> set[str]:
        return {"text", "character_offsets", "heading_tree", "lossless_decoded_text"}

    def parse(self, source: Source, context: Context) -> Document:
        text = decode(source)
        offsets = [0] + [m.end() for m in re.finditer(r"\r\n|\r|\n", text)]
        marks: dict[int, tuple[ElementKind, int | None]] = {}
        # Top-level blocks partition raw source. Inline markup is never discarded.
        for token in MarkdownIt("commonmark").parse(text):
            if token.map is None or token.level != 0 or token.nesting == -1:
                continue
            kind: ElementKind = "unknown"
            level = None
            if token.type == "heading_open":
                kind, level = "heading", int(token.tag[1:])
            elif token.type == "paragraph_open":
                kind = "paragraph"
            elif token.type in {"fence", "code_block"}:
                kind = "code"
            elif token.type in {"bullet_list_open", "ordered_list_open"}:
                kind = "list"
            elif token.type == "blockquote_open":
                kind = "quote"
            marks[offsets[token.map[0]]] = (kind, level)
        if text:
            marks.setdefault(0, ("unknown", None))
        starts = sorted(marks)
        elements: list[Element] = []
        stack: list[tuple[int, str]] = []
        for order, start in enumerate(starts):
            end = starts[order + 1] if order + 1 < len(starts) else len(text)
            kind, level = marks[start]
            if level is not None:
                while stack and stack[-1][0] >= level:
                    stack.pop()
            eid = stable_id("el", source.source_hash, start, end, order)
            elements.append(
                Element(
                    id=eid,
                    kind=kind,
                    text=text[start:end],
                    original_text=text[start:end],
                    order=order,
                    parent_id=stack[-1][1] if stack else None,
                    payload=HeadingPayload(level=level) if level is not None else None,
                    source=(SourceLocation(char_start=start, char_end=end),),
                )
            )
            if level is not None:
                stack.append((level, eid))
        children: dict[str, list[str]] = {e.id: [] for e in elements}
        for e in elements:
            if e.parent_id:
                children[e.parent_id].append(e.id)
        elements = [e.model_copy(update={"child_ids": tuple(children[e.id])}) for e in elements]
        return Document(
            id=stable_id("doc", source.source_hash, "markdown"),
            filename=Path(source.filename).name,
            format="markdown",
            mime="text/markdown",
            source_hash=source.source_hash,
            original_text=text,
            elements=tuple(elements),
            root_ids=tuple(e.id for e in elements if e.parent_id is None),
            diagnostics=(
                "CommonMark blocks; raw markup, HTML and whitespace preserved as data.",
                "Nested list/quote internals and tables are opaque blocks in Phase 1.",
            ),
        )
