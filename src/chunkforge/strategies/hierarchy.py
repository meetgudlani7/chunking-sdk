from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.planning.regions import Region

from .fixed import make_chunk


def attach_parents(
    document: Document, chunks: list[Chunk], plan: ChunkingConfig, context: Context
) -> list[Chunk]:
    parents: list[Chunk] = []
    leaves: list[Chunk] = []
    group: list[Chunk] = []

    def flush() -> None:
        if not group:
            return
        start, end = group[0].source[0].char_start, group[-1].source[0].char_end
        assert start is not None and end is not None
        parent = make_chunk(
            Region(document, start, end, group[0].section_path), start, end, "hierarchy", context
        ).model_copy(update={"kind": "parent"})
        parents.append(parent)
        leaves.extend(c.model_copy(update={"parent_id": parent.id}) for c in group)
        group.clear()

    for chunk in chunks:
        start, end = chunk.source[0].char_start, chunk.source[0].char_end
        assert start is not None and end is not None
        if group:
            first = group[0].source[0].char_start
            assert first is not None
            if (
                chunk.section_path != group[0].section_path
                or context.tokenizer.count(document.original_text[first:end])
                > plan.parent_max_tokens
            ):
                flush()
        if context.tokenizer.count(document.original_text[start:end]) > plan.parent_max_tokens:
            flush()
            leaves.append(
                chunk.model_copy(
                    update={
                        "warnings": (*chunk.warnings, "Leaf exceeds parent cap; no parent emitted.")
                    }
                )
            )
        else:
            group.append(chunk)
    flush()
    return leaves + parents
