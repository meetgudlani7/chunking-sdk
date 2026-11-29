from collections.abc import Iterable

from chunkforge.core.errors import InvalidConfiguration

from .base import Chunker


class ChunkerRegistry:
    def __init__(self, strategies: Iterable[Chunker]) -> None:
        self._strategies = {s.name: s for s in strategies}

    def get(self, name: str) -> Chunker:
        if name not in self._strategies:
            raise InvalidConfiguration("unregistered strategy: " + name)
        return self._strategies[name]
