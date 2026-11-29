import json
import re

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


def reject_constant(value: str) -> None:
    raise ValueError("non-finite JSON constant")


class JSONParser:
    name = "native_json"

    def supports(self, source: Source) -> bool:
        return detect(source) in {"json", "jsonl"}

    def capabilities(self) -> set[str]:
        return {"text", "records", "json_pointer", "lossless_decoded_text"}

    def parse(self, source: Source, context: Context) -> Document:
        text, fmt = decode(source), detect(source)
        builder = DocumentBuilder(source, fmt, "application/json")
        try:
            if fmt == "jsonl":
                for index, line in enumerate(text.splitlines(keepends=True)):
                    if line.strip():
                        json.loads(line, parse_constant=reject_constant)
                    builder.add(line, location=SourceLocation(element_path=f"/{index}"))
            else:
                json.loads(text, parse_constant=reject_constant)
                # Preserve all syntax/duplicates. Top-level records get source partitions.
                decoder = json.JSONDecoder(parse_constant=reject_constant)
                start = len(text) - len(text.lstrip())
                if text[start : start + 1] == "[":
                    cursor, previous, index = start + 1, 0, 0
                    while True:
                        cursor = re.compile(r"\s*").match(text, cursor).end()  # type: ignore[union-attr]
                        if text[cursor : cursor + 1] == "]":
                            break
                        _, end = decoder.raw_decode(text, cursor)
                        end = re.compile(r"\s*").match(text, end).end()  # type: ignore[union-attr]
                        if text[end : end + 1] == ",":
                            end += 1
                        builder.add(
                            text[previous:end], location=SourceLocation(element_path=f"/{index}")
                        )
                        previous, cursor, index = end, end, index + 1
                    if previous < len(text):
                        builder.add(text[previous:], location=SourceLocation(element_path=""))
                else:
                    builder.add(text, location=SourceLocation(element_path=""))
        except (ValueError, RecursionError, IndexError) as exc:
            raise ChunkForgeError("invalid or excessively nested JSON") from exc
        return builder.finish()
