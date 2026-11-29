import csv
from io import StringIO

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


class CSVParser:
    name = "native_csv"

    def supports(self, source: Source) -> bool:
        return detect(source) in {"csv", "tsv"}

    def capabilities(self) -> set[str]:
        return {"text", "tables", "rows", "cell_paths"}

    def parse(self, source: Source, context: Context) -> Document:
        fmt = detect(source)
        builder = DocumentBuilder(
            source, fmt, "text/tab-separated-values" if fmt == "tsv" else "text/csv"
        )
        try:
            rows = list(
                csv.reader(
                    StringIO(decode(source), newline=""),
                    delimiter="\t" if fmt == "tsv" else ",",
                    strict=True,
                )
            )
        except csv.Error as exc:
            raise ChunkForgeError("invalid delimited records") from exc
        builder.table(rows, location=SourceLocation(element_path="/records"))
        builder.warnings.append("CSV header status is unknown; no first-row header assumption.")
        return builder.finish()
