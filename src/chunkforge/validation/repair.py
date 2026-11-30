"""Bounded source-preserving size repair. Provenance failures are never repaired away."""

from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import stable_id
from chunkforge.planning.regions import Region
from chunkforge.strategies.hierarchy import attach_parents
from chunkforge.strategies.recursive import RecursiveChunker

from .coverage import Coverage, validate


def validate_or_repair(
    document: Document,
    chunks: list[Chunk],
    plan: ChunkingConfig,
    context: Context,
    max_passes: int = 2,
) -> tuple[list[Chunk], Coverage, int]:
    for attempt in range(max_passes + 1):
        try:
            coverage = validate(
                document, tuple(chunks), plan.max_tokens, plan.parent_max_tokens, context.tokenizer
            )
            return chunks, coverage, attempt
        except ChunkForgeError as exc:
            if str(exc) != "tokenizer or size violation" or attempt == max_passes:
                raise
            # Prove source correctness before changing boundaries. Invalid IDs/content still fail.
            relaxed = max(
                [plan.max_tokens, plan.parent_max_tokens] + [c.token_count for c in chunks]
            )
            validate(document, tuple(chunks), relaxed, relaxed, context.tokenizer)
            repaired = []
            for chunk in chunks:
                if chunk.kind == "parent":
                    continue
                if chunk.token_count <= plan.max_tokens:
                    repaired.append(chunk.model_copy(update={"parent_id": None}))
                    continue
                a, b = chunk.source[0].char_start, chunk.source[0].char_end
                assert a is not None and b is not None
                pieces = RecursiveChunker().chunk(
                    Region(document, a, b, chunk.section_path), plan, context
                )
                repaired.extend(
                    piece.model_copy(
                        update={
                            "id": stable_id("ch", piece.id, chunk.id, attempt),
                            "warnings": (
                                *piece.warnings,
                                "Oversized output deterministically split during validation.",
                            ),
                            "metadata": {**piece.metadata, "repaired_from": chunk.id},
                        }
                    )
                    for piece in pieces
                )
            chunks = (
                attach_parents(document, repaired, plan, context) if plan.hierarchy else repaired
            )
    raise ChunkForgeError("bounded repair exhausted")
