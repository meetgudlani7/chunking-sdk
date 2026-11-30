"""Vendor-free construction of canonical extracted text with native locators."""

from pathlib import Path

from pydantic import JsonValue

from chunkforge.core.document import Document
from chunkforge.core.element import Element, ElementKind, HeadingPayload, TableCell, TablePayload
from chunkforge.core.errors import ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, SourceLocation, stable_id


class DocumentBuilder:
    def __init__(self, source: Source, fmt: str, mime: str) -> None:
        self.source, self.format, self.mime = source, fmt, mime
        self.elements: list[Element] = []
        self.parts: list[str] = []
        self.offset = 0
        self.warnings: list[str] = []
        self.exclusions: list[str] = []

    def add(
        self,
        text: str,
        kind: ElementKind = "paragraph",
        *,
        location: SourceLocation | None = None,
        parent: str | None = None,
        metadata: dict[str, JsonValue] | None = None,
        level: int | None = None,
    ) -> str:
        if any(0xD800 <= ord(char) <= 0xDFFF for char in text):
            raise ChunkForgeError("extracted text contains an unpaired Unicode surrogate")
        if len(self.elements) >= 100000 or self.offset + len(text) > 40 * 1024 * 1024:
            raise ResourceLimit("decoded document limit")
        eid = stable_id("el", self.source.source_hash, self.offset, len(self.elements))
        loc = (location or SourceLocation()).model_copy(
            update={
                "char_start": self.offset,
                "char_end": self.offset + len(text),
            }
        )
        self.elements.append(
            Element(
                id=eid,
                kind=kind,
                text=text,
                original_text=text,
                order=len(self.elements),
                parent_id=parent,
                source=(loc,),
                metadata=metadata or {},
                payload=HeadingPayload(level=level) if level else None,
            )
        )
        self.parts.append(text)
        self.offset += len(text)
        return eid

    def table(
        self,
        rows: list[list[str]],
        *,
        location: SourceLocation,
        headers: bool = False,
        spans: dict[tuple[int, int], tuple[int, int]] | None = None,
        cell_metadata: dict[tuple[int, int], dict[str, JsonValue]] | None = None,
    ) -> str:
        tid = self.add("", "table", location=location)
        cells: list[TableCell] = []
        for r, row in enumerate(rows):
            rid = self.add(
                "",
                "row",
                location=location.model_copy(
                    update={
                        "element_path": f"{location.element_path}/row/{r}",
                    }
                ),
                parent=tid,
            )
            for c, value in enumerate(row):
                loc = location.model_copy(
                    update={"element_path": f"{location.element_path}/row/{r}/cell/{c}"}
                )
                meta = (cell_metadata or {}).get((r, c), {})
                if isinstance(meta.get("cell_range"), str):
                    loc = loc.model_copy(update={"cell_range": meta["cell_range"]})
                cid = self.add(
                    value + ("\n" if c == len(row) - 1 else "\t"),
                    "cell",
                    location=loc,
                    parent=rid,
                    metadata=meta,
                )
                rowspan, colspan = (spans or {}).get((r, c), (1, 1))
                cells.append(
                    TableCell(
                        element_id=cid,
                        row=r,
                        column=c,
                        row_span=rowspan,
                        column_span=colspan,
                        is_header=headers and r == 0,
                        source=(loc,),
                    )
                )
        index = next(i for i, e in enumerate(self.elements) if e.id == tid)
        self.elements[index] = self.elements[index].model_copy(
            update={
                "payload": TablePayload(cells=tuple(cells)),
            }
        )
        return tid

    def finish(self) -> Document:
        children: dict[str, list[str]] = {e.id: [] for e in self.elements}
        for e in self.elements:
            if e.parent_id:
                children[e.parent_id].append(e.id)
        elements = tuple(
            e.model_copy(update={"child_ids": tuple(children[e.id])}) for e in self.elements
        )
        return Document(
            id=stable_id("doc", self.source.source_hash, self.format),
            filename=Path(self.source.filename).name,
            format=self.format,
            mime=self.mime,
            source_hash=self.source.source_hash,
            original_text="".join(self.parts),
            elements=elements,
            root_ids=tuple(e.id for e in elements if e.parent_id is None),
            diagnostics=tuple(self.warnings + self.exclusions),
            metadata={
                "text_space": "canonical extracted text; separators explicit",
                "parse_coverage": "partial" if self.exclusions else "extracted",
                "exclusions": [str(x) for x in self.exclusions],
            },
        )
