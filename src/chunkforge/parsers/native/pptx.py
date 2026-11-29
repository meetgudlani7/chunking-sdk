from io import BytesIO
from typing import Any

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.archive import open_archive
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class PPTXParser:
    name = "native_pptx"

    def supports(self, source: Source) -> bool:
        return detect(source) == "pptx"

    def capabilities(self) -> set[str]:
        return {"text", "tables", "slides", "groups", "notes", "shape_paths"}

    def parse(self, source: Source, context: Context) -> Document:
        try:
            from pptx import Presentation
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[office]") from exc
        with open_archive(source.data):
            pass
        presentation = Presentation(BytesIO(source.data))
        if len(presentation.slides) > context.max_pages:
            raise ResourceLimit("slide limit")
        builder = DocumentBuilder(
            source,
            "pptx",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )

        def shape_content(shape: Any, slide: int, path: str) -> None:
            loc = SourceLocation(slide=slide, element_path=path)
            if hasattr(shape, "shapes"):
                for index, child in enumerate(shape.shapes):
                    shape_content(child, slide, f"{path}/group/{index}")
            elif shape.has_table:
                builder.table(
                    [[cell.text for cell in row.cells] for row in shape.table.rows], location=loc
                )
            elif shape.has_text_frame:
                builder.add(shape.text + "\n", location=loc)
            else:
                builder.exclusions.append(f"Non-text shape not decoded: {path}")

        for index, slide in enumerate(presentation.slides, 1):
            for number, shape in enumerate(slide.shapes):
                shape_content(shape, index, f"/slide/{index}/shape/{number}")
            if slide.has_notes_slide and slide.notes_slide.notes_text_frame is not None:
                builder.add(
                    slide.notes_slide.notes_text_frame.text + "\n",
                    "footnote",
                    location=SourceLocation(slide=index, element_path=f"/slide/{index}/notes"),
                )
        return builder.finish()
