import ast
import re

from chunkforge.config.schema import ChunkingConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context
from chunkforge.planning.regions import Region

from .recursive import RecursiveChunker


class CodeChunker(RecursiveChunker):
    name = "code"

    def chunk(self, region: Region, plan: ChunkingConfig, context: Context) -> list[Chunk]:
        text = region.document.original_text[region.start : region.end]
        offsets = [0] + [m.end() for m in re.finditer("\n", text)]
        cuts = {0, len(text)}
        signatures: dict[int, str] = {}
        method = "python_ast"
        try:
            tree = ast.parse(text)
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    line = min([node.lineno] + [d.lineno for d in node.decorator_list])
                    cuts.add(offsets[line - 1])
                    signatures[offsets[line - 1]] = node.name
        except (SyntaxError, ValueError, RecursionError):
            method = "line_fallback"
            cuts.update(offsets)
        result: list[Chunk] = []
        ordered = sorted(cuts)
        for a, b in zip(ordered, ordered[1:], strict=False):
            for chunk in super().chunk(
                Region(region.document, region.start + a, region.start + b, region.section_path),
                plan,
                context,
            ):
                loc = chunk.source[0]
                start = loc.char_start or 0
                end = loc.char_end or start
                result.append(
                    chunk.model_copy(
                        update={
                            "metadata": {
                                "boundary_method": method,
                                "symbol": signatures.get(a),
                                "line_start": region.document.original_text.count("\n", 0, start)
                                + 1,
                                "line_end": region.document.original_text.count(
                                    "\n", 0, max(start, end - 1)
                                )
                                + 1,
                            }
                        }
                    )
                )
        return result
