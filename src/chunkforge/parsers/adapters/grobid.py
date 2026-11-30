import urllib.error
import urllib.request
from typing import Any
from uuid import uuid4
from xml.etree.ElementTree import Element as XMLElement

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str
    ) -> None:
        return None


class GROBIDParser:
    name = "grobid"

    def supports(self, source: Source) -> bool:
        return detect(source) == "pdf"

    def capabilities(self) -> set[str]:
        return {"text", "research_tei", "local_service"}

    def parse(self, source: Source, context: Context) -> Document:
        boundary = "chunkforge-" + uuid4().hex
        body = (
            f'--{boundary}\r\nContent-Disposition: form-data; name="input"; '
            f'filename="document.pdf"\r\nContent-Type: application/pdf\r\n\r\n'
        ).encode()
        body += source.data + f"\r\n--{boundary}--\r\n".encode()
        request = urllib.request.Request(
            "http://127.0.0.1:8070/api/processFulltextDocument",
            data=body,
            headers={"Content-Type": "multipart/form-data; boundary=" + boundary},
        )
        try:
            with urllib.request.build_opener(NoRedirect).open(request, timeout=30) as response:
                data = response.read(context.max_output_chars + 1)
        except (urllib.error.URLError, OSError) as exc:
            raise BackendUnavailable("local GROBID service unavailable") from exc
        if len(data) > context.max_output_chars:
            raise ResourceLimit("GROBID output limit")
        try:
            root = ET.fromstring(data, forbid_dtd=True)
        except (ET.ParseError, DefusedXmlException) as exc:
            raise ChunkForgeError("invalid GROBID TEI response") from exc
        builder = DocumentBuilder(source, "pdf", "application/pdf")

        def visit(node: XMLElement, path: str) -> None:
            if node.text:
                builder.add(node.text, location=SourceLocation(element_path=path + "/text"))
            for index, child in enumerate(node):
                visit(child, f"{path}/{index}")
                if child.tail:
                    builder.add(
                        child.tail, location=SourceLocation(element_path=f"{path}/{index}/tail")
                    )

        visit(root, "/tei")
        if not builder.offset:
            raise ChunkForgeError("GROBID returned no text")
        builder.warnings.append(
            "GROBID TEI extraction; PDF figures/layout may be omitted by backend."
        )
        return builder.finish()
