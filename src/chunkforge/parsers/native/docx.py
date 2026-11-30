"""OOXML traversal adds content omitted by top-level python-docx collections."""

from xml.etree.ElementTree import Element as XMLElement

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException
from pydantic import JsonValue

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.archive import open_archive
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def paragraph_text(node: XMLElement) -> str:
    return "".join(
        (el.text or "")
        if el.tag.rsplit("}", 1)[-1] in {"t", "delText", "instrText"}
        else "\t"
        if el.tag == W + "tab"
        else "\n"
        if el.tag in {W + "br", W + "cr"}
        else ""
        for el in node.iter()
    )


class DOCXParser:
    name = "native_docx"

    def supports(self, source: Source) -> bool:
        return detect(source) == "docx"

    def capabilities(self) -> set[str]:
        return {
            "text",
            "tables",
            "styles",
            "lists",
            "package_paths",
            "headers",
            "footnotes",
            "relationships",
        }

    def parse(self, source: Source, context: Context) -> Document:
        builder = DocumentBuilder(
            source,
            "docx",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        )
        relationships: list[dict[str, str]] = []
        with open_archive(source.data) as archive:
            names = archive.namelist()
            for relationship_part in sorted(n for n in names if n.endswith(".rels")):
                try:
                    root = ET.fromstring(archive.read(relationship_part), forbid_dtd=True)
                    seen: set[str] = set()
                    for relationship in root:
                        identifier = relationship.get("Id", "")
                        if not identifier or identifier in seen or not relationship.get("Target"):
                            raise ValueError("invalid relationship")
                        seen.add(identifier)
                        relationships.append(
                            {
                                "part": relationship_part,
                                "id": identifier,
                                "type": relationship.get("Type", ""),
                                "target": relationship.get("Target", ""),
                                "target_mode": relationship.get("TargetMode", "Internal"),
                            }
                        )
                except (ET.ParseError, DefusedXmlException, ValueError) as exc:
                    raise ChunkForgeError("invalid DOCX relationships") from exc
            parts = ["word/document.xml"] + sorted(
                n
                for n in names
                if n.startswith(
                    (
                        "word/header",
                        "word/footer",
                        "word/footnotes",
                        "word/endnotes",
                        "word/comments",
                    )
                )
                and n.endswith(".xml")
            )

            def visit(node: XMLElement, path: str) -> None:
                if node.tag == W + "tbl":
                    rows: list[list[str]] = []
                    spans: dict[tuple[int, int], tuple[int, int]] = {}
                    for r, row in enumerate(node.findall(W + "tr")):
                        cells = row.findall(W + "tc")
                        rows.append([paragraph_text(cell) for cell in cells])
                        for c, cell in enumerate(cells):
                            span = cell.find(f"{W}tcPr/{W}gridSpan")
                            spans[r, c] = (
                                1,
                                int(span.get(W + "val", "1")) if span is not None else 1,
                            )
                            if cell.find(f"{W}tcPr/{W}vMerge") is not None:
                                builder.warnings.append(
                                    f"Vertical merge retained as row cells: {path}"
                                )
                    builder.table(rows, location=SourceLocation(element_path=path), spans=spans)
                    if node.find(f".//{W}tbl") is not None:
                        builder.warnings.append(f"Nested table text flattened inside cells: {path}")
                    return
                if node.tag == W + "p":
                    style = node.find(f"{W}pPr/{W}pStyle")
                    style_name = style.get(W + "val", "") if style is not None else ""
                    level = (
                        int(style_name[-1])
                        if style_name.lower().startswith("heading")
                        and (style_name[-1:] in "123456" and style_name[-1:])
                        else None
                    )
                    relationship_ids: list[JsonValue] = [
                        value
                        for value in sorted(
                            {
                                value
                                for descendant in node.iter()
                                for attribute, value in descendant.attrib.items()
                                if attribute.startswith(R)
                            }
                        )
                    ]
                    builder.add(
                        paragraph_text(node) + "\n",
                        "heading" if level else "paragraph",
                        location=SourceLocation(element_path=path),
                        level=level,
                        metadata={
                            "style": style_name,
                            "relationship_ids": relationship_ids,
                            "numbered": node.find(f"{W}pPr/{W}numPr") is not None,
                        },
                    )
                    return
                for index, child in enumerate(node):
                    visit(child, f"{path}/{child.tag.rsplit('}', 1)[-1]}[{index}]")

            for name in parts:
                try:
                    visit(ET.fromstring(archive.read(name), forbid_dtd=True), name)
                except (ET.ParseError, DefusedXmlException, ValueError) as exc:
                    raise ChunkForgeError("invalid DOCX XML") from exc
            for name in names:
                if name.startswith(("word/media/", "word/embeddings/", "word/charts/")):
                    builder.exclusions.append(f"Non-text embedded object not decoded: {name}")
            builder.warnings.append(
                "Field instructions and tracked changes retained; no evaluation."
            )
        document = builder.finish()
        return document.model_copy(
            update={
                "metadata": {**document.metadata, "relationships": relationships},
            }
        )
