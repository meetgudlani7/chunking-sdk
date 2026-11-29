from hashlib import sha256
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)


def stable_id(prefix: str, *parts: str | int) -> str:
    import json

    encoded = json.dumps(parts, ensure_ascii=True, separators=(",", ":")).encode()
    return prefix + "_" + sha256(encoded).hexdigest()


class SourceLocation(Model):
    page: int | None = Field(default=None, ge=1)
    slide: int | None = Field(default=None, ge=1)
    sheet: str | None = None
    cell_range: str | None = None
    element_path: str | None = None
    char_start: int | None = Field(default=None, ge=0)
    char_end: int | None = Field(default=None, ge=0)
    bbox: tuple[float, float, float, float] | None = None
    coordinate_system: str | None = None
    time_start: float | None = Field(default=None, ge=0)
    time_end: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def check_ranges(self) -> Self:
        for start, end in [(self.char_start, self.char_end), (self.time_start, self.time_end)]:
            if (start is None) != (end is None) or (
                start is not None and end is not None and end < start
            ):
                raise ValueError("invalid half-open range")
        if self.bbox is not None:
            x0, y0, x1, y1 = self.bbox
            if not self.coordinate_system or x1 < x0 or y1 < y0:
                raise ValueError("bbox needs declared units/origin and ordered bounds")
        return self


class Source(Model):
    filename: str
    data: bytes

    @property
    def source_hash(self) -> str:
        return sha256(self.data).hexdigest()
