from dataclasses import dataclass
from functools import cached_property

from chunkforge.core.document import Document
from chunkforge.core.element import Element


@dataclass(frozen=True)
class Region:
    document: Document
    start: int
    end: int
    section_path: tuple[str, ...] = ()

    @cached_property
    def source_elements(self) -> tuple[Element, ...]:
        return tuple(
            e
            for e in self.document.elements
            if e.text and e.source and e.source[0].char_start is not None
        )

    @cached_property
    def element_starts(self) -> tuple[int, ...]:
        return tuple(e.source[0].char_start or 0 for e in self.source_elements)


def regions(document: Document, structural: bool) -> tuple[Region, ...]:
    if not document.original_text:
        return ()
    if not structural:
        return (Region(document, 0, len(document.original_text)),)
    by_id = {e.id: e for e in document.elements}
    result: list[Region] = []
    start = 0
    path: tuple[str, ...] = ()
    for e in document.elements:
        if e.kind != "heading":
            continue
        offset = e.source[0].char_start
        assert offset is not None
        if offset > start:
            result.append(Region(document, start, offset, path))
        ancestors = [e.text.strip()]
        parent = e.parent_id
        while parent:
            ancestors.append(by_id[parent].text.strip())
            parent = by_id[parent].parent_id
        start, path = offset, tuple(reversed(ancestors))
    result.append(Region(document, start, len(document.original_text), path))
    return tuple(result)
