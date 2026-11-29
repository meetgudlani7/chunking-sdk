from chunkforge.core.chunk import Chunk
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Model


class Coverage(Model):
    eligible_chars: int
    covered_chars: int
    repeated_source_chars: int
    generated_context_chars: int = 0
    ratio: float


def validate(document: Document, chunks: tuple[Chunk, ...], max_tokens: int) -> Coverage:
    ids: set[str] = set()
    by_id = {e.id: e for e in document.elements}
    ranges: list[tuple[int, int]] = []
    previous = -1
    for chunk in chunks:
        if chunk.id in ids or chunk.document_id != document.id:
            raise ChunkForgeError("invalid chunk identity")
        ids.add(chunk.id)
        if chunk.kind != "leaf" or chunk.generated_context:
            raise ChunkForgeError("unsupported Phase 1 chunk role or generated context")
        if not chunk.content or len(chunk.content) != chunk.token_count:
            raise ChunkForgeError("empty chunk or incorrect token count")
        if chunk.tokenizer_id != "unicode_codepoint_v1" or chunk.token_count > max_tokens:
            raise ChunkForgeError("tokenizer or size violation")
        if len(chunk.source) != 1:
            raise ChunkForgeError("expected one contiguous source span")
        loc = chunk.source[0]
        a, b = loc.char_start, loc.char_end
        if a is None or b is None or not 0 <= a < b <= len(document.original_text):
            raise ChunkForgeError("invalid source range")
        if a < previous or chunk.content != document.original_text[a:b]:
            raise ChunkForgeError("incorrect source content or order")
        previous = a
        rebuilt = ""
        cursor = a
        for span in chunk.element_spans:
            element = by_id.get(span.element_id)
            if element is None or span.end > len(element.text) or len(element.source) != 1:
                raise ChunkForgeError("invalid element span")
            base = element.source[0].char_start
            if base is None or base + span.start != cursor:
                raise ChunkForgeError("discontinuous element provenance")
            rebuilt += element.text[span.start : span.end]
            cursor = base + span.end
        if rebuilt != chunk.content or cursor != b:
            raise ChunkForgeError("element provenance does not reconstruct chunk")
        ranges.append((a, b))
    covered = 0
    right = 0
    for a, b in ranges:
        if a > right:
            raise ChunkForgeError("uncovered source text")
        covered += max(0, b - right)
        right = max(right, b)
    eligible = len(document.original_text)
    if covered != eligible:
        raise ChunkForgeError("incomplete source coverage")
    return Coverage(
        eligible_chars=eligible,
        covered_chars=covered,
        repeated_source_chars=sum(b - a for a, b in ranges) - covered,
        ratio=covered / eligible if eligible else 1.0,
    )
