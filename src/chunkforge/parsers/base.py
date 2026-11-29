from typing import Protocol

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.source import Source


class Parser(Protocol):
    name: str

    def supports(self, source: Source) -> bool: ...
    def capabilities(self) -> set[str]: ...
    def parse(self, source: Source, context: Context) -> Document: ...
