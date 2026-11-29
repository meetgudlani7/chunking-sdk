from typing import Literal, Self

from pydantic import Field, JsonValue, model_validator

from .source import Model, SourceLocation

ElementKind = Literal[
    "section",
    "heading",
    "paragraph",
    "list",
    "item",
    "table",
    "row",
    "cell",
    "image",
    "figure",
    "caption",
    "equation",
    "code",
    "footnote",
    "header",
    "footer",
    "quote",
    "reference",
    "form_field",
    "page_break",
    "unknown",
]


class TextMapping(Model):
    original_start: int = Field(ge=0)
    original_end: int = Field(ge=0)
    normalized_start: int = Field(ge=0)
    normalized_end: int = Field(ge=0)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.original_end < self.original_start or self.normalized_end < self.normalized_start:
            raise ValueError("reversed normalization mapping")
        return self


class TableCell(Model):
    element_id: str
    row: int = Field(ge=0)
    column: int = Field(ge=0)
    row_span: int = Field(default=1, ge=1)
    column_span: int = Field(default=1, ge=1)
    is_header: bool = False
    source: tuple[SourceLocation, ...] = ()


class TablePayload(Model):
    type: Literal["table"] = "table"
    cells: tuple[TableCell, ...]
    caption_ids: tuple[str, ...] = ()


class HeadingPayload(Model):
    type: Literal["heading"] = "heading"
    level: int = Field(ge=1, le=6)


class Element(Model):
    id: str
    kind: ElementKind
    text: str
    original_text: str
    order: int = Field(ge=0)
    parent_id: str | None = None
    child_ids: tuple[str, ...] = ()
    source: tuple[SourceLocation, ...]
    payload: TablePayload | HeadingPayload | None = None
    mappings: tuple[TextMapping, ...] = ()
    metadata: dict[str, JsonValue] = Field(default_factory=dict)

    @model_validator(mode="after")
    def normalization(self) -> Self:
        if self.text != self.original_text and not self.mappings:
            raise ValueError("normalization requires mappings")
        for m in self.mappings:
            if m.original_end > len(self.original_text) or m.normalized_end > len(self.text):
                raise ValueError("normalization mapping out of bounds")
        return self
