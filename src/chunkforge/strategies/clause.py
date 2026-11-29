import re

from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context
from chunkforge.planning.regions import Region

from .recursive import RecursiveChunker


class ClauseChunker(RecursiveChunker):
    name = "clause"

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]:
        text = region.document.original_text
        matches = list(
            re.finditer(
                r"(?m)^[ \t]*(?:Clause\s+)?(\d+(?:\.\d+)*[.)]?)[ \t]+",
                text[region.start : region.end],
            )
        )
        cuts = sorted({region.start, region.end, *(region.start + m.start() for m in matches)})
        labels = {region.start + m.start(): m.group(1) for m in matches}
        result: list[Chunk] = []
        for a, b in zip(cuts, cuts[1:], strict=False):
            batch = super().chunk(Region(region.document, a, b, region.section_path), plan, context)
            for index, chunk in enumerate(batch):
                result.append(
                    chunk.model_copy(
                        update={
                            "metadata": {
                                **chunk.metadata,
                                "clause_id": labels.get(a),
                                "continuation_index": index,
                                "previous_chunk_id": batch[index - 1].id if index else None,
                                "next_chunk_id": batch[index + 1].id
                                if index + 1 < len(batch)
                                else None,
                            }
                        }
                    )
                )
        return result
