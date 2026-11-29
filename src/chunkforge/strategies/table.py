from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk, GeneratedContext
from chunkforge.core.context import Context
from chunkforge.core.element import TablePayload
from chunkforge.core.errors import ResourceLimit
from chunkforge.planning.regions import Region

from .recursive import RecursiveChunker


class TableChunker(RecursiveChunker):
    name = "table"

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]:
        by_id = {e.id: e for e in region.document.elements}
        cuts = {region.start, region.end}
        headers: dict[int, str] = {}
        for element in region.document.elements:
            if isinstance(element.payload, TablePayload):
                header = "".join(
                    by_id[c.element_id].text for c in element.payload.cells if c.is_header
                )
                for cell in element.payload.cells:
                    loc = by_id[cell.element_id].source[0]
                    if cell.column == 0 and loc.char_start is not None:
                        if region.start <= loc.char_start < region.end:
                            cuts.add(loc.char_start)
                            headers[loc.char_start] = "" if cell.is_header else header
                if element.payload.cells:
                    end = by_id[element.payload.cells[-1].element_id].source[0].char_end
                    if end is not None and region.start < end < region.end:
                        cuts.add(end)
        result: list[Chunk] = []
        ordered = sorted(cuts)
        total = 0
        for a, b in zip(ordered, ordered[1:], strict=False):
            prefix = headers.get(a, "")
            warnings: tuple[str, ...] = ()
            if context.tokenizer.count(prefix) >= plan.max_tokens:
                prefix = ""
                warnings = (
                    "Header too large to repeat; original header retained in source chunks.",
                )
            available = plan.max_tokens - (context.tokenizer.count(prefix) if prefix else 0)
            adjusted = plan.model_copy(
                update={
                    "max_tokens": available,
                    "target_tokens": min(plan.target_tokens, available),
                    "min_tokens": min(plan.min_tokens, available),
                    "overlap_tokens": min(plan.overlap_tokens, available - 1),
                }
            )
            batch = super().chunk(
                Region(region.document, a, b, region.section_path), adjusted, context
            )
            for chunk in batch:
                content = prefix + chunk.content
                total += len(content)
                if total > context.max_output_chars or len(result) >= context.max_chunks:
                    raise ResourceLimit("table output limit")
                result.append(
                    chunk.model_copy(
                        update={
                            "content": content,
                            "token_count": context.tokenizer.count(content),
                            "generated_context": (
                                GeneratedContext(
                                    start=0, end=len(prefix), reason="repeated table header"
                                ),
                            )
                            if prefix
                            else (),
                            "warnings": (
                                *chunk.warnings,
                                *warnings,
                                *(
                                    ("Oversized row split; cell provenance retained.",)
                                    if b - a > available
                                    else ()
                                ),
                            ),
                        }
                    )
                )
        return result


class RecordChunker(RecursiveChunker):
    name = "record"

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]:
        cuts = {region.start, region.end}
        for e in region.source_elements:
            start = e.source[0].char_start
            if start is not None and region.start < start < region.end:
                cuts.add(start)
        ordered = sorted(cuts)
        result: list[Chunk] = []
        total = 0
        for a, b in zip(ordered, ordered[1:], strict=False):
            for chunk in super().chunk(
                Region(region.document, a, b, region.section_path), plan, context
            ):
                total += len(chunk.content)
                if len(result) >= context.max_chunks or total > context.max_output_chars:
                    raise ResourceLimit("record output limit")
                result.append(chunk)
        return result
