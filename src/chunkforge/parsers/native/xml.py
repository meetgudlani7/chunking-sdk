from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


class XMLParser:
    name = "native_xml"

    def supports(self, source: Source) -> bool:
        return detect(source) == "xml"

    def capabilities(self) -> set[str]:
        return {"text", "lossless_decoded_text", "xml_validation"}

    def parse(self, source: Source, context: Context) -> Document:
        try:
            ET.fromstring(source.data, forbid_dtd=True)
        except (ET.ParseError, DefusedXmlException) as exc:
            raise ChunkForgeError("invalid or unsafe XML") from exc
        builder = DocumentBuilder(source, "xml", "application/xml")
        builder.add(decode(source), location=SourceLocation(element_path="/"))
        builder.warnings.append("XML syntax retained verbatim; mixed-content tree is opaque.")
        return builder.finish()
