import shutil
from io import BytesIO
from pathlib import Path

import pytest

from chunkforge import Pipeline
from chunkforge.config.schema import Config, ParserConfig, PlanningConfig
from chunkforge.core.element import TablePayload
from chunkforge.core.errors import ChunkForgeError


@pytest.mark.parametrize(
    "name,text",
    [
        ("records.json", '[ {"a":1}, {"b":[2,3]} ]'),
        ("records.jsonl", '{"a":1}\n\n{"b":2}\n'),
        ("tree.xml", "<root>Hello <b>world</b>!</root>"),
    ],
)
def test_raw_formats(name: str, text: str) -> None:
    result = Pipeline().process_bytes(text.encode(), filename=name)
    assert result.document.original_text == text
    assert result.coverage.ratio == 1


def test_csv_quoted_newline_and_table() -> None:
    result = Pipeline(Config(planning=PlanningConfig(default="table"))).process_bytes(
        b'name,value\n"multi\nline","a,b"\n', filename="x.csv"
    )
    payload = result.document.elements[0].payload
    assert isinstance(payload, TablePayload)
    assert len(payload.cells) == 4
    assert "multi\nline" in result.document.original_text
    assert result.coverage.ratio == 1
    assert len(result.chunks) == 2


def test_html() -> None:
    result = Pipeline().process_bytes(
        b"<h1>Title</h1><p>Hello</p><script>secret script</script>"
        b'<table><tr><th>A</th></tr><tr><td rowspan="2">42</td></tr></table>',
        filename="x.html",
    )
    assert "secret script" not in result.document.original_text
    assert result.document.metadata["parse_coverage"] == "partial"
    assert result.coverage.ratio == 1
    assert any(isinstance(e.payload, TablePayload) for e in result.document.elements)
    with pytest.raises(ChunkForgeError):
        Pipeline(Config(parser=ParserConfig(on_partial="error"))).process_bytes(
            b"<script>x</script>", filename="x.html"
        )


def test_docx_order_and_table(tmp_path: Path) -> None:
    docx = pytest.importorskip("docx")
    document = docx.Document()
    document.add_paragraph("Before")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "A", "B"
    document.add_paragraph("After")
    document.sections[0].header.paragraphs[0].text = "Header"
    file = tmp_path / "x.docx"
    document.save(file)
    result = Pipeline().process(file)
    text = result.document.original_text
    assert text.index("Before") < text.index("A\tB") < text.index("After")
    assert "Header" in text
    assert result.coverage.ratio == 1
    assert all(loc.page is None for e in result.document.elements for loc in e.source)


def test_xlsx_formulas_and_merges(tmp_path: Path) -> None:
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.Workbook()
    sheet = book.active
    sheet["A1"] = "Header"
    sheet.merge_cells("A1:B1")
    sheet["A2"], sheet["B2"] = 42, "=A2*2"
    file = tmp_path / "x.xlsx"
    book.save(file)
    result = Pipeline().process(file)
    assert "=A2*2" in result.document.original_text
    table = result.document.elements[0].payload
    assert isinstance(table, TablePayload)
    assert table.cells[0].column_span == 2
    assert any(e.metadata.get("formula") == "=A2*2" for e in result.document.elements)
    assert result.coverage.ratio == 1


def test_pptx(tmp_path: Path) -> None:
    pptx = pytest.importorskip("pptx")
    presentation = pptx.Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Title"
    slide.placeholders[1].text = "Body"
    slide.notes_slide.notes_text_frame.text = "Speaker note"
    file = tmp_path / "x.pptx"
    presentation.save(file)
    result = Pipeline().process(file)
    assert all(t in result.document.original_text for t in ["Title", "Body", "Speaker note"])
    assert result.coverage.ratio == 1


def test_pdf_text_and_encryption() -> None:
    pypdf = pytest.importorskip("pypdf")
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    writer = pypdf.PdfWriter()
    page = writer.add_blank_page(width=200, height=200)
    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    page[NameObject("/Resources")] = DictionaryObject(
        {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
    )
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 10 100 Td (Hello PDF) Tj ET")
    page[NameObject("/Contents")] = writer._add_object(stream)
    data = BytesIO()
    writer.write(data)
    backends = ["pypdf", "pdfplumber"]
    if shutil.which("tesseract"):
        backends.append("tesseract_pdf")
    for backend in backends:
        result = Pipeline(
            Config(parser=ParserConfig(pdf=backend, enable_ocr=backend == "tesseract_pdf"))
        ).process_bytes(data.getvalue(), filename="misleading.txt")
        assert "Hello PDF" in result.document.original_text
        assert result.document.elements[0].source[0].page == 1
        assert result.coverage.ratio == 1
    writer.encrypt("password")
    encrypted = BytesIO()
    writer.write(encrypted)
    with pytest.raises(ChunkForgeError, match="encrypted"):
        Pipeline().process_bytes(encrypted.getvalue(), filename="x.pdf")


def test_table_generated_header_coverage() -> None:
    result = Pipeline(Config(planning=PlanningConfig(default="table"))).process_bytes(
        b"<table><tr><th>Header</th></tr><tr><td>Value</td></tr></table>", filename="x.html"
    )
    assert result.chunks[-1].content == "Header\nValue\n"
    assert result.chunks[-1].generated_context[0].reason == "repeated table header"
    assert result.coverage.generated_context_chars == 7
    assert result.coverage.ratio == 1
    assert result.chunks[-1].source[1].element_path is not None


def test_known_pdf_backend_fallback() -> None:
    from chunkforge.core.errors import BackendUnavailable
    from chunkforge.parsers.builder import DocumentBuilder
    from chunkforge.parsers.registry import ParserRegistry

    class Missing:
        name = "pypdf"

        def supports(self, source):
            return True

        def capabilities(self):
            return {"text"}

        def parse(self, source, context):
            raise BackendUnavailable("synthetic unavailable backend")

    class Fallback(Missing):
        name = "pdfplumber"

        def parse(self, source, context):
            builder = DocumentBuilder(source, "pdf", "application/pdf")
            builder.add("Recovered text")
            return builder.finish()

    result = Pipeline(
        Config(parser=ParserConfig(pdf_fallback="pdfplumber")),
        parsers=ParserRegistry([Missing(), Fallback()]),
    ).process_bytes(b"%PDF-", filename="x.pdf")
    assert result.diagnostics.parser == "pdfplumber"
    assert result.diagnostics.parser_fallback_reason
    assert result.coverage.ratio == 1


def test_docx_preserves_external_relationships_as_inert_metadata() -> None:
    from io import BytesIO

    import docx
    from docx.opc.constants import RELATIONSHIP_TYPE
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    from chunkforge import Pipeline

    document = docx.Document()
    paragraph = document.add_paragraph("Original link: ")
    identifier = document.part.relate_to(
        "https://example.invalid/never-fetch", RELATIONSHIP_TYPE.HYPERLINK, is_external=True
    )
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), identifier)
    run, text = OxmlElement("w:r"), OxmlElement("w:t")
    text.text = "reference"
    run.append(text)
    link.append(run)
    paragraph._p.append(link)
    buffer = BytesIO()
    document.save(buffer)
    result = Pipeline().process_bytes(buffer.getvalue(), filename="links.docx")
    assert "Original link: reference" in result.document.original_text
    assert any(
        relationship["id"] == identifier
        and relationship["target"] == "https://example.invalid/never-fetch"
        and relationship["target_mode"] == "External"
        for relationship in result.document.metadata["relationships"]
    )
    assert result.coverage.ratio == 1
