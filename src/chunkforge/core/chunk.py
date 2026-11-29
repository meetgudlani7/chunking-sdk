from typing import Literal, Self

from pydantic import Field, JsonValue, model_validator

from .source import Model, SourceLocation


class ElementSpan(Model):
    element_id: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if self.end <= self.start:
            raise ValueError("empty or reversed element span")
        return self


class GeneratedContext(Model):
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    reason: str


class Chunk(Model):
    id: str
    document_id: str
    content: str
    token_count: int = Field(ge=0)
    tokenizer_id: str
    element_spans: tuple[ElementSpan, ...]
    source: tuple[SourceLocation, ...]
    section_path: tuple[str, ...] = ()
    strategy: str
    parent_id: str | None = None
    kind: Literal["leaf", "parent"] = "leaf"
    metadata: dict[str, JsonValue] = Field(default_factory=dict)
    generated_context: tuple[GeneratedContext, ...] = ()
    warnings: tuple[str, ...] = ()
