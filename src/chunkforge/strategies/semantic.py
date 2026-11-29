import re

import numpy as np

from chunkforge.config.schema import ChunkingConfig, SemanticConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context
from chunkforge.core.errors import ChunkForgeError, ResourceLimit
from chunkforge.core.tokenizers import fitting_end
from chunkforge.intelligence.base import EmbeddingProvider
from chunkforge.planning.regions import Region

from .recursive import RecursiveChunker


class SemanticChunker(RecursiveChunker):
    name = "semantic"

    def __init__(self, provider: EmbeddingProvider, config: SemanticConfig) -> None:
        self.provider, self.config = provider, config

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]:
        text = region.document.original_text
        ends = [
            region.start + m.end()
            for m in re.finditer(
                r"(?<=[.!?。！？])(?:[ \t]+|(?=[^\x00-\x7f]))|\n+", text[region.start : region.end]
            )
        ]
        ends.append(region.end)
        units: list[tuple[int, int]] = []
        start = region.start
        for end in ends:
            while start < end:
                # Reserve prefix/special-token room for all supported model profiles.
                stop = fitting_end(
                    text,
                    start,
                    end,
                    max(1, self.provider.max_input_tokens - 8),
                    self.provider.tokenizer.count,
                )
                units.append((start, stop))
                start = stop
        if not units:
            return []
        if len(units) > 100000:
            raise ResourceLimit("semantic unit limit")
        vectors = self.provider.embed([text[a:b] for a, b in units])
        if vectors.ndim != 2 or vectors.shape[0] != len(units) or not np.isfinite(vectors).all():
            raise ChunkForgeError("embedding shape/nonfinite output")
        norms = np.linalg.norm(vectors, axis=1, keepdims=True)
        if np.any(norms <= 0):
            raise ChunkForgeError("zero embedding vector")
        vectors = vectors / norms
        distances = 1 - np.sum(vectors[:-1] * vectors[1:], axis=1)
        if len(distances):
            median = float(np.median(distances))
            threshold = (
                float(np.quantile(distances, self.config.quantile))
                if self.config.threshold == "quantile"
                else median + self.config.mad_scale * float(np.median(np.abs(distances - median)))
            )
        else:
            threshold = 0.0
        cuts = [region.start]
        for index, score in enumerate(distances):
            boundary = units[index][1]
            if (
                float(score) > threshold
                and context.tokenizer.count(text[cuts[-1] : boundary]) >= plan.min_tokens
            ):
                cuts.append(boundary)
        if len(cuts) > 1 and context.tokenizer.count(text[cuts[-1] : region.end]) < plan.min_tokens:
            cuts.pop()
        cuts.append(region.end)
        result: list[Chunk] = []
        total = 0
        for a, b in zip(cuts, cuts[1:], strict=False):
            for chunk in super().chunk(
                Region(region.document, a, b, region.section_path), plan, context
            ):
                total += len(chunk.content)
                if len(result) >= context.max_chunks or total > context.max_output_chars:
                    raise ResourceLimit("semantic output limit")
                result.append(
                    chunk.model_copy(
                        update={
                            "metadata": {
                                **chunk.metadata,
                                "embedding_model": self.provider.id,
                                "semantic_threshold": threshold,
                                "semantic_unit_count": len(units),
                                "boundary_scores": [float(d) for d in distances[:1000]]
                                if self.config.debug
                                else [],
                            }
                        }
                    )
                )
        return result
