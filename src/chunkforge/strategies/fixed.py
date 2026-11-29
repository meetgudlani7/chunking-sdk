from bisect import bisect_right
from itertools import islice

from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk, ElementSpan
from chunkforge.core.context import Context
from chunkforge.core.errors import ResourceLimit
from chunkforge.core.source import SourceLocation, stable_id
from chunkforge.core.tokenizers import fitting_end
from chunkforge.planning.regions import Region


def make_chunk(region: Region, start: int, end: int, strategy: str, context: Context) -> Chunk:
    spans: list[ElementSpan] = []
    native: list[SourceLocation] = []
    index = max(0, bisect_right(region.element_starts, start) - 1)
    for e in islice(region.source_elements, index, None):
        if (e.source[0].char_start or 0) >= end:
            break
        for loc in e.source:
            if loc.char_start is None or loc.char_end is None:
                continue
            left, right = max(start, loc.char_start), min(end, loc.char_end)
            if left < right:
                if any((loc.page, loc.slide, loc.sheet, loc.element_path, loc.time_end, loc.bbox)):
                    native.append(loc.model_copy(update={"char_start": left, "char_end": right}))
                spans.append(
                    ElementSpan(
                        element_id=e.id,
                        start=left - loc.char_start,
                        end=right - loc.char_start,
                    )
                )
    content = region.document.original_text[start:end]
    return Chunk(
        id=stable_id("ch", region.document.id, strategy, context.tokenizer.id, start, end),
        document_id=region.document.id,
        content=content,
        token_count=context.tokenizer.count(content),
        tokenizer_id=context.tokenizer.id,
        element_spans=tuple(spans),
        source=(SourceLocation(char_start=start, char_end=end), *native),
        section_path=region.section_path,
        strategy=strategy,
    )


class FixedChunker:
    name = "fixed"

    def boundaries(self, region: Region, plan: ChunkingConfig) -> list[tuple[int, int]]:
        bounds: list[tuple[int, int]] = []
        start = region.start
        while start < region.end:
            end = min(start + plan.max_tokens, region.end)
            bounds.append((start, end))
            if len(bounds) > 100000:
                raise ResourceLimit("too many chunks")
            if end == region.end:
                break
            start = end - plan.overlap_tokens
        return bounds

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]:

        result: list[Chunk] = []
        total = 0
        bounds = self.boundaries(region, plan)
        if context.tokenizer.id != "unicode_codepoint_v1":
            refined: list[tuple[int, int]] = []
            text = region.document.original_text
            for left, right in bounds:
                while left < right:
                    stop = fitting_end(text, left, right, plan.max_tokens, context.tokenizer.count)
                    refined.append((left, stop))
                    if stop == right:
                        break
                    overlap_start = stop
                    while (
                        overlap_start > left + 1
                        and context.tokenizer.count(text[overlap_start - 1 : stop])
                        <= plan.overlap_tokens
                    ):
                        overlap_start -= 1
                    left = max(left + 1, overlap_start)
            bounds = refined
        for a, b in bounds:
            total += b - a
            if len(result) >= context.max_chunks or total > context.max_output_chars:
                raise ResourceLimit("chunk generation exceeds output limits")
            result.append(make_chunk(region, a, b, self.name, context))
        return result
