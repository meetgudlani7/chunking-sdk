from io import BytesIO

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class PyPDFParser:
    name = "pypdf"

    def supports(self, source: Source) -> bool:
        return detect(source) == "pdf"

    def capabilities(self) -> set[str]:
        return {"text", "pages", "page_dimensions"}

    def parse(self, source: Source, context: Context) -> Document:
        try:
            from pypdf import PdfReader
            from pypdf.errors import PdfReadError
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[pdf]") from exc
        builder = DocumentBuilder(source, "pdf", "application/pdf")
        try:
            reader = PdfReader(BytesIO(source.data))
            if reader.is_encrypted:
                raise ChunkForgeError("encrypted PDF is unsupported")
            if len(reader.pages) > context.max_pages:
                raise ResourceLimit("PDF page limit")
            for number, page in enumerate(reader.pages, 1):
                text = page.extract_text() or ""
                if not text.strip():
                    builder.exclusions.append(f"Page {number}: no text; OCR may be required")
                builder.add(
                    text,
                    location=SourceLocation(
                        page=number,
                        element_path=f"/page/{number}",
                        bbox=(
                            float(page.mediabox.left),
                            float(page.mediabox.bottom),
                            float(page.mediabox.right),
                            float(page.mediabox.top),
                        ),
                        coordinate_system="PDF points; bottom-left origin",
                    ),
                    metadata={"rotation": page.rotation},
                )
        except PdfReadError as exc:
            raise ChunkForgeError("invalid PDF") from exc
        if not builder.offset:
            raise ChunkForgeError(
                "PDF has no extractable text; use an explicitly enabled OCR backend"
            )
        builder.warnings.append(
            "PDF reading order is decoder order; tables/figures not reconstructed."
        )
        return builder.finish()


class PDFPlumberParser(PyPDFParser):
    name = "pdfplumber"

    def parse(self, source: Source, context: Context) -> Document:
        try:
            import pdfplumber
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[pdf]") from exc
        builder = DocumentBuilder(source, "pdf", "application/pdf")
        with pdfplumber.open(BytesIO(source.data)) as pdf:
            if len(pdf.pages) > context.max_pages:
                raise ResourceLimit("PDF page limit")
            for number, page in enumerate(pdf.pages, 1):
                text = page.extract_text() or ""
                if not text.strip():
                    builder.exclusions.append(f"Page {number}: no extractable text")
                builder.add(
                    text,
                    location=SourceLocation(
                        page=number,
                        bbox=(0, 0, float(page.width), float(page.height)),
                        coordinate_system="PDF points; top-left origin",
                    ),
                )
        if not builder.offset:
            raise ChunkForgeError("PDF has no extractable text")
        builder.warnings.append("PDF text extraction only; table geometry not reconstructed.")
        return builder.finish()
