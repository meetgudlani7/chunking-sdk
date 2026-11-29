from typing import Protocol

from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context
from chunkforge.planning.regions import Region


class Chunker(Protocol):
    name: str

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]: ...
