import re
from bisect import bisect_right

from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.errors import ResourceLimit
from chunkforge.planning.regions import Region

from .fixed import FixedChunker


class RecursiveChunker(FixedChunker):
    name = "recursive"

    def boundaries(self, region: Region, plan: ChunkingConfig) -> list[tuple[int, int]]:
        text = region.document.original_text
        # Prefer strong separators; descend only when an atomic unit exceeds the budget.
        patterns = [r"\n[ \t]*\r?\n", r"(?<=[.!?。！？])\s+", r"\s+"]

        def split(a: int, b: int, level: int) -> list[tuple[int, int]]:
            if b - a <= plan.max_tokens:
                return [(a, b)]
            if level == len(patterns):
                return [(i, min(i + plan.max_tokens, b)) for i in range(a, b, plan.max_tokens)]
            cuts = [a] + [a + m.end() for m in re.finditer(patterns[level], text[a:b])] + [b]
            return [
                part
                for left, right in zip(cuts, cuts[1:], strict=False)
                if left < right
                for part in split(left, right, level + 1)
            ]

        units = split(region.start, region.end, 0)
        ends = sorted({b for _, b in units})
        result: list[tuple[int, int]] = []
        start = region.start
        while start < region.end:
            hard_end = min(start + plan.max_tokens, region.end)
            first = bisect_right(ends, start)
            last = bisect_right(ends, hard_end)
            preferred = bisect_right(ends, min(start + plan.target_tokens, hard_end))
            if preferred > first:
                end = ends[preferred - 1]
            elif last > first:
                end = ends[first]
            else:
                end = hard_end
            # A short boundary behind the overlap must never prevent forward progress.
            if end - start <= plan.overlap_tokens and end < region.end:
                end = hard_end
            result.append((start, end))
            if len(result) > 100000:
                raise ResourceLimit("too many chunks")
            if end == region.end:
                break
            start = end - plan.overlap_tokens
        return result
