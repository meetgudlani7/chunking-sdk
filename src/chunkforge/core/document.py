from typing import Literal, Self

from pydantic import Field, JsonValue, model_validator

from .element import Element, TablePayload
from .source import Model


class Document(Model):
    schema_version: Literal["1.0"] = "1.0"
    id: str
    filename: str
    format: str
    mime: str
    source_hash: str
    language: str | None = None
    original_text: str
    elements: tuple[Element, ...]
    root_ids: tuple[str, ...]
    diagnostics: tuple[str, ...] = ()
    metadata: dict[str, JsonValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_tree(self) -> Self:
        by_id = {e.id: e for e in self.elements}
        if len(by_id) != len(self.elements):
            raise ValueError("duplicate element IDs")
        if [e.order for e in self.elements] != list(range(len(self.elements))):
            raise ValueError("elements must have contiguous document order")
        if self.root_ids != tuple(e.id for e in self.elements if e.parent_id is None):
            raise ValueError("invalid ordered roots")
        for e in self.elements:
            if len(set(e.child_ids)) != len(e.child_ids):
                raise ValueError("duplicate children")
            if e.parent_id is not None:
                if e.parent_id not in by_id or e.id not in by_id[e.parent_id].child_ids:
                    raise ValueError("invalid parent reference")
            for child in e.child_ids:
                if child not in by_id or by_id[child].parent_id != e.id:
                    raise ValueError("invalid child reference")
            seen = {e.id}
            parent = e.parent_id
            while parent is not None:
                if parent in seen or parent not in by_id:
                    raise ValueError("cyclic or invalid hierarchy")
                seen.add(parent)
                parent = by_id[parent].parent_id
            if isinstance(e.payload, TablePayload):
                refs = [c.element_id for c in e.payload.cells] + list(e.payload.caption_ids)
                if any(ref not in by_id for ref in refs):
                    raise ValueError("unresolved table reference")
            if not e.source and e.original_text:
                raise ValueError("text requires source provenance")
            character_sources = [loc for loc in e.source if loc.char_start is not None]
            if character_sources:
                reconstructed = "".join(
                    self.original_text[loc.char_start : loc.char_end] for loc in character_sources
                )
                if reconstructed != e.original_text:
                    raise ValueError("element original text does not match source")
            for loc in e.source:
                if loc.char_end is not None and loc.char_end > len(self.original_text):
                    raise ValueError("source offset outside document")
        return self
