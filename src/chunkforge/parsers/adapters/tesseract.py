import csv
import shutil
import subprocess
import tempfile
from contextlib import closing
from io import BytesIO, StringIO
from pathlib import Path

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class TesseractParser:
    name = "tesseract"

    def supports(self, source: Source) -> bool:
        return detect(source) == "image"

    def capabilities(self) -> set[str]:
        return {"ocr", "text", "pixel_boxes", "confidence"}

    def parse(self, source: Source, context: Context) -> Document:
        binary = shutil.which("tesseract")
        if binary is None:
            raise BackendUnavailable(
                "Tesseract executable and language data must be installed explicitly"
            )
        try:
            from PIL import Image
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[ocr]") from exc
        with Image.open(BytesIO(source.data)) as image:
            if (
                image.width * image.height > 20_000_000
                or getattr(image, "n_frames", 1) > context.max_pages
            ):
                raise ResourceLimit("OCR pixel/frame limit")
            dimensions = (image.width, image.height)
        builder = DocumentBuilder(source, "image", "application/octet-stream")
        with tempfile.TemporaryDirectory(prefix="chunkforge-ocr-") as directory:
            input_file, output_base = Path(directory) / "input", Path(directory) / "output"
            input_file.write_bytes(source.data)
            try:
                subprocess.run(
                    [binary, str(input_file), str(output_base), "-l", "eng", "tsv"],
                    check=True,
                    timeout=30,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            except (subprocess.SubprocessError, OSError) as exc:
                raise BackendUnavailable("Tesseract failed or exceeded deadline") from exc
            with output_base.with_suffix(".tsv").open("rb") as stream:
                data = stream.read(context.max_output_chars + 1)
            if len(data) > context.max_output_chars:
                raise ResourceLimit("OCR output limit")
            for index, row in enumerate(
                csv.DictReader(StringIO(data.decode("utf-8")), delimiter="\t")
            ):
                if not row.get("text", "").strip():
                    continue
                x, y = float(row["left"]), float(row["top"])
                width, height = float(row["width"]), float(row["height"])
                builder.add(
                    row["text"] + " ",
                    location=SourceLocation(
                        page=int(row["page_num"]),
                        bbox=(x, y, x + width, y + height),
                        coordinate_system="pixels; top-left origin",
                        element_path=f"/ocr/word/{index}",
                    ),
                    metadata={
                        "ocr_confidence": float(row["conf"]),
                        "image_width": dimensions[0],
                        "image_height": dimensions[1],
                    },
                )
        if not builder.offset:
            raise ChunkForgeError("OCR produced no text")
        builder.warnings.append(
            "OCR is uncertain; English language data used; verify confidence and source."
        )
        return builder.finish()


class PDFOCRParser(TesseractParser):
    name = "tesseract_pdf"

    def supports(self, source: Source) -> bool:
        return detect(source) == "pdf"

    def parse(self, source: Source, context: Context) -> Document:
        try:
            import pypdfium2
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[pdf,ocr]") from exc
        builder = DocumentBuilder(source, "pdf", "application/pdf")
        with pypdfium2.PdfDocument(source.data) as pdf:
            if len(pdf) > context.max_pages:
                raise ResourceLimit("OCR PDF page limit")
            for index in range(len(pdf)):
                with closing(pdf[index]) as page:
                    width, height = page.get_size()
                    if width * height * 4 > 20_000_000:
                        raise ResourceLimit("rendered PDF pixel limit")
                    bitmap = page.render(scale=2)
                    try:
                        image = bitmap.to_pil()
                        buffer = BytesIO()
                        image.save(buffer, format="PNG")
                        result = super().parse(
                            Source(filename="page.png", data=buffer.getvalue()), context
                        )
                    finally:
                        bitmap.close()
                    for element in result.elements:
                        builder.add(
                            element.text,
                            element.kind,
                            location=element.source[0].model_copy(update={"page": index + 1}),
                            metadata=element.metadata,
                        )
        builder.warnings.append(
            "All PDF pages explicitly OCR-rendered at 144 DPI; pixel coordinates."
        )
        return builder.finish()
