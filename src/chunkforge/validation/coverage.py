from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Tokenizer, UnicodeTokenizer
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Model, SourceLocation


class Coverage(Model):
    eligible_chars: int
    covered_chars: int
    repeated_source_chars: int
    generated_context_chars: int = 0
    ratio: float


def validate(
    document: Document,
    chunks: tuple[Chunk, ...],
    max_tokens: int,
    parent_max_tokens: int | None = None,
    tokenizer: Tokenizer | None = None,
) -> Coverage:
    tokenizer = tokenizer or UnicodeTokenizer()
    ids: set[str] = set()
    by_id = {e.id: e for e in document.elements}
    ranges: list[tuple[int, int]] = []
    previous = -1
    by_chunk = {c.id: c for c in chunks}
    for chunk in chunks:
        if chunk.id in ids or chunk.document_id != document.id:
            raise ChunkForgeError("invalid chunk identity")
        ids.add(chunk.id)
        if chunk.parent_id is not None:
            parent = by_chunk.get(chunk.parent_id)
            if parent is None or parent.kind != "parent" or parent.parent_id is not None:
                raise ChunkForgeError("invalid parent chunk reference")
        if chunk.kind == "parent" and chunk.parent_id is not None:
            raise ChunkForgeError("parent chunk cannot have a parent")
        if not chunk.content or tokenizer.count(chunk.content) != chunk.token_count:
            raise ChunkForgeError("empty chunk or incorrect token count")
        limit = (parent_max_tokens or max_tokens) if chunk.kind == "parent" else max_tokens
        if chunk.tokenizer_id != tokenizer.id or chunk.token_count > limit:
            raise ChunkForgeError("tokenizer or size violation")
        if not chunk.source:
            raise ChunkForgeError("expected one contiguous source span")
        loc = chunk.source[0]
        a, b = loc.char_start, loc.char_end
        if a is None or b is None or not 0 <= a < b <= len(document.original_text):
            raise ChunkForgeError("invalid source range")
        source_content = chunk.content
        last_context_end = 0
        for generated in chunk.generated_context:
            if not last_context_end <= generated.start < generated.end <= len(chunk.content):
                raise ChunkForgeError("invalid generated-context range")
            last_context_end = generated.end
        for generated in reversed(chunk.generated_context):
            source_content = source_content[: generated.start] + source_content[generated.end :]
        for native in chunk.source[1:]:
            if (
                native.char_start is None
                or native.char_end is None
                or not (a <= native.char_start <= native.char_end <= b)
            ):
                raise ChunkForgeError("native source lies outside chunk")
        if (chunk.kind == "leaf" and a < previous) or source_content != document.original_text[a:b]:
            raise ChunkForgeError("incorrect source content or order")
        if chunk.kind == "leaf":
            previous = a
        rebuilt = ""
        expected_native: list[SourceLocation] = []
        cursor = a
        for span in chunk.element_spans:
            element = by_id.get(span.element_id)
            if element is None or span.end > len(element.text) or len(element.source) != 1:
                raise ChunkForgeError("invalid element span")
            base = element.source[0].char_start
            if base is None or base + span.start != cursor:
                raise ChunkForgeError("discontinuous element provenance")
            original = element.source[0]
            if any(
                (
                    original.page,
                    original.slide,
                    original.sheet,
                    original.element_path,
                    original.time_end,
                    original.bbox,
                )
            ):
                expected_native.append(
                    original.model_copy(
                        update={"char_start": base + span.start, "char_end": base + span.end}
                    )
                )
            rebuilt += element.text[span.start : span.end]
            cursor = base + span.end
        if tuple(expected_native) != chunk.source[1:]:
            raise ChunkForgeError("native source pointers do not match elements")
        if chunk.parent_id:
            parent_range = by_chunk[chunk.parent_id].source[0]
            if (
                parent_range.char_start is None
                or parent_range.char_end is None
                or not (parent_range.char_start <= a <= b <= parent_range.char_end)
            ):
                raise ChunkForgeError("leaf outside parent source range")
        if rebuilt != source_content or cursor != b:
            raise ChunkForgeError("element provenance does not reconstruct chunk")
        if chunk.kind == "leaf":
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
        generated_context_chars=sum(g.end - g.start for c in chunks for g in c.generated_context),
        ratio=covered / eligible if eligible else 1.0,
    )
