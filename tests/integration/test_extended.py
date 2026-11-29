import json
import shutil
from email.message import EmailMessage
from io import BytesIO
from zipfile import ZipFile

import pytest

from chunkforge import Pipeline
from chunkforge.config.schema import Config, ParserConfig, PlanningConfig
from chunkforge.core.errors import ChunkForgeError


def package(files):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_notebook_no_execution() -> None:
    notebook = {
        "nbformat": 4,
        "cells": [
            {
                "cell_type": "code",
                "source": ['raise Exception("never execute")'],
                "outputs": [
                    {"output_type": "stream", "text": ["Recorded output"]},
                    {"output_type": "display_data", "data": {"image/png": "ignored pixels"}},
                ],
            },
            {"cell_type": "markdown", "source": "# Notes", "outputs": []},
        ],
    }
    result = Pipeline().process_bytes(json.dumps(notebook).encode(), filename="x.ipynb")
    assert "never execute" in result.document.original_text
    assert "Recorded output" in result.document.original_text
    assert result.document.metadata["parse_coverage"] == "partial"
    assert result.coverage.ratio == 1


def test_email_attachments_excluded_explicitly() -> None:
    message = EmailMessage()
    message["Subject"] = "Synthetic test"
    message["From"] = "test@example.invalid"
    message.set_content("Original body")
    message.add_attachment(
        b"attachment data", maintype="application", subtype="octet-stream", filename="x.bin"
    )
    result = Pipeline().process_bytes(message.as_bytes(), filename="x.eml")
    assert "Original body" in result.document.original_text
    assert result.document.metadata["parse_coverage"] == "partial"
    assert any("Attachment excluded" in d for d in result.document.diagnostics)


def test_epub_spine_order() -> None:
    data = package(
        {
            "META-INF/container.xml": (
                '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container'
                '"><rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles>'
                "</container>"
            ),
            "OPS/book.opf": (
                '<package xmlns="http://www.idpf.org/2007/opf"><manifest>'
                '<item id="b" href="b.xhtml" media-type="application/xhtml+xml"/>'
                '<item id="a" href="a.xhtml" media-type="application/xhtml+xml"/>'
                '</manifest><spine><itemref idref="a"/><itemref idref="b"/>'
                "</spine></package>"
            ),
            "OPS/a.xhtml": "<html><p>First chapter</p></html>",
            "OPS/b.xhtml": "<html><p>Second chapter</p></html>",
        }
    )
    result = Pipeline().process_bytes(data, filename="x.epub")
    assert result.document.original_text == "First chapterSecond chapter"
    assert result.coverage.ratio == 1


@pytest.mark.parametrize(
    "mime,suffix", [("text", "odt"), ("spreadsheet", "ods"), ("presentation", "odp")]
)
def test_odf(mime, suffix) -> None:
    data = package(
        {
            "mimetype": "application/vnd.oasis.opendocument." + mime,
            "content.xml": (
                '<office:document-content xmlns:office="urn:oasis:names:tc:opendoc'
                'ument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocume'
                'nt:xmlns:text:1.0"><office:body><text:p>Original content</text:p>'
                "</office:body></office:document-content>"
            ),
        }
    )
    result = Pipeline().process_bytes(data, filename="x." + suffix)
    assert result.document.original_text == "Original content\n"
    assert result.coverage.ratio == 1


def test_source_code_and_latex() -> None:
    result = Pipeline(Config(planning=PlanningConfig(default="code"))).process_bytes(
        b"def function():\n    return 123\n", filename="x.py"
    )
    assert result.chunks[0].metadata["symbol"] == "function"
    result = Pipeline().process_bytes(b"\\input{/etc/passwd}", filename="x.tex")
    assert result.document.original_text == "\\input{/etc/passwd}"


def test_rtf() -> None:
    pytest.importorskip("striprtf")
    result = Pipeline().process_bytes(b"{\\rtf1\\ansi Hello \\b world\\b0}", filename="x.rtf")
    assert "Hello world" in result.document.original_text
    assert result.document.metadata["parse_coverage"] == "partial"


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Tesseract not installed")
def test_actual_ocr() -> None:
    from PIL import Image, ImageDraw, ImageFont

    image = Image.new("RGB", (900, 200), "white")
    draw = ImageDraw.Draw(image)
    draw.text((30, 50), "CHUNKFORGE TEST 123", fill="black", font=ImageFont.load_default(size=48))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    with pytest.raises(ChunkForgeError, match="disabled"):
        Pipeline().process_bytes(buffer.getvalue(), filename="x.png")
    result = Pipeline(Config(parser=ParserConfig(enable_ocr=True))).process_bytes(
        buffer.getvalue(), filename="x.png"
    )
    assert "123" in result.document.original_text
    assert result.coverage.ratio == 1
    assert result.document.elements[0].source[0].coordinate_system == "pixels; top-left origin"
    assert "ocr_confidence" in result.document.elements[0].metadata


def test_grobid_tei_contract(monkeypatch) -> None:
    from chunkforge.core.context import Context, UnicodeTokenizer
    from chunkforge.core.source import Source
    from chunkforge.parsers.adapters import grobid

    class Opener:
        def open(self, request, timeout):
            assert request.full_url == "http://127.0.0.1:8070/api/processFulltextDocument"
            return BytesIO(b"<TEI><text>Before <p>Inside</p> after</text></TEI>")

    monkeypatch.setattr(grobid.urllib.request, "build_opener", lambda *args: Opener())
    document = grobid.GROBIDParser().parse(
        Source(filename="x.pdf", data=b"%PDF-"), Context(UnicodeTokenizer())
    )
    assert document.original_text == "Before Inside after"
    with pytest.raises(ChunkForgeError, match="disabled"):
        Pipeline(Config(parser=ParserConfig(pdf="grobid"))).process_bytes(
            b"%PDF-", filename="x.pdf"
        )
