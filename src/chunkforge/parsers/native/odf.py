from xml.etree.ElementTree import Element as XMLElement

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError, ResourceLimit
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.archive import open_archive
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect

T = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"


class ODFParser:
    name = "native_odf"

    def supports(self, source: Source) -> bool:
        return detect(source) in {"odt", "ods", "odp"}

    def capabilities(self) -> set[str]:
        return {"text", "tables", "package_paths"}

    def parse(self, source: Source, context: Context) -> Document:
        fmt = detect(source)
        builder = DocumentBuilder(source, fmt, "application/vnd.oasis.opendocument")
        with open_archive(source.data) as archive:
            try:
                tree = ET.fromstring(archive.read("content.xml"), forbid_dtd=True)
            except (ET.ParseError, DefusedXmlException, KeyError) as exc:
                raise ChunkForgeError("invalid ODF content") from exc

            def visit(node: XMLElement, path: str) -> None:
                name = node.tag.rsplit("}", 1)[-1]
                if name == "table":
                    rows: list[list[str]] = []
                    for row in node.iter(T + "table-row"):
                        values = []
                        for cell in row:
                            repeat = int(cell.get(T + "number-columns-repeated", "1"))
                            if not 1 <= repeat <= 1000:
                                raise ResourceLimit("ODF repeated-cell limit")
                            text = "".join(cell.itertext())
                            formula = cell.get(T + "formula")
                            if formula:
                                text += f" [formula: {formula}]"
                            values.extend([text] * repeat)
                        repeat = int(row.get(T + "number-rows-repeated", "1"))
                        if not 1 <= repeat <= 1000 or len(rows) + repeat > 100000:
                            raise ResourceLimit("ODF repeated-row limit")
                        rows.extend([values] * repeat)
                    builder.table(rows, location=SourceLocation(element_path=path))
                    return
                if name in {"p", "h"}:
                    builder.add(
                        "".join(node.itertext()) + "\n",
                        "paragraph",
                        location=SourceLocation(element_path=path),
                    )
                    return
                for index, child in enumerate(node):
                    visit(child, f"{path}/{child.tag.rsplit('}', 1)[-1]}[{index}]")

            visit(tree, "content.xml")
            for name in archive.namelist():
                if name.startswith(("Pictures/", "Object")):
                    builder.exclusions.append(f"ODF embedded object excluded: {name}")
        builder.warnings.append(
            "ODF text/table extraction; style, merge and slide geometry not reconstructed."
        )
        return builder.finish()
