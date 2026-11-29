from collections.abc import Iterable

from chunkforge.core.errors import UnsupportedFormat

from .base import Parser


class ParserRegistry:
    def __init__(self, parsers: Iterable[Parser]) -> None:
        self._parsers = {p.name: p for p in parsers}

    def get(self, name: str) -> Parser:
        if name not in self._parsers:
            raise UnsupportedFormat("parser is not registered: " + name)
        return self._parsers[name]
