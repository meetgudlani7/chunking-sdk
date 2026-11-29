from io import BytesIO
from typing import Any

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.archive import open_archive
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class XLSXParser:
    name = "native_xlsx"

    def supports(self, source: Source) -> bool:
        return detect(source) == "xlsx"

    def capabilities(self) -> set[str]:
        return {"text", "tables", "cells", "formulas", "cached_values", "merged_cells"}

    def parse(self, source: Source, context: Context) -> Document:
        try:
            from openpyxl import load_workbook
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[office]") from exc
        with open_archive(source.data) as archive:
            names = archive.namelist()
        book = load_workbook(BytesIO(source.data), data_only=False, keep_links=False)
        cached = load_workbook(BytesIO(source.data), data_only=True, keep_links=False)
        builder = DocumentBuilder(
            source, "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        try:
            for sheet in book.worksheets:
                if sheet.max_row * sheet.max_column > 100000:
                    raise ResourceLimit("spreadsheet cell limit")
                rows: list[list[str]] = []
                metadata: dict[tuple[int, int], dict[str, Any]] = {}
                spans: dict[tuple[int, int], tuple[int, int]] = {}
                for merged in sheet.merged_cells.ranges:
                    spans[merged.min_row - 1, merged.min_col - 1] = (
                        merged.max_row - merged.min_row + 1,
                        merged.max_col - merged.min_col + 1,
                    )
                for r, row in enumerate(sheet.iter_rows()):
                    values = []
                    for c, cell in enumerate(row):
                        value = "" if cell.value is None else str(cell.value)
                        values.append(value)
                        metadata[r, c] = {
                            "cell_range": cell.coordinate,
                            "formula": value if cell.data_type == "f" else None,
                            "cached_value": str(cached[sheet.title][cell.coordinate].value)
                            if cached[sheet.title][cell.coordinate].value is not None
                            else None,
                        }
                    rows.append(values)
                builder.table(
                    rows,
                    location=SourceLocation(
                        sheet=sheet.title,
                        cell_range=sheet.calculate_dimension(),
                        element_path=sheet.title,
                    ),
                    spans=spans,
                    cell_metadata=metadata,
                )
            for name in names:
                if name.startswith(("xl/media/", "xl/charts/", "xl/embeddings/")):
                    builder.exclusions.append(f"Embedded object not decoded: {name}")
        finally:
            book.close()
            cached.close()
        builder.warnings.append(
            "Formula source and cached values retained separately; never evaluated."
        )
        return builder.finish()
