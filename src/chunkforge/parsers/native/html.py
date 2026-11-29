from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.element import ElementKind
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import decode, detect


class HTMLParser:
    name = "native_html"

    def supports(self, source: Source) -> bool:
        return detect(source) == "html"

    def capabilities(self) -> set[str]:
        return {"text", "dom_paths", "headings", "tables"}

    def parse(self, source: Source, context: Context) -> Document:
        soup = BeautifulSoup(decode(source), "html.parser")
        builder = DocumentBuilder(source, "html", "text/html")

        for unsafe in soup.find_all(["script", "style"]):
            builder.exclusions.append(f"Excluded non-content {unsafe.name}")
            unsafe.decompose()

        def walk(node: Tag, path: str) -> None:
            if node.name in {"script", "style"}:
                builder.exclusions.append(f"Excluded non-content {node.name} at {path}")
                return
            if node.name == "table" and not node.find("table"):
                rows: list[list[str]] = []
                spans: dict[tuple[int, int], tuple[int, int]] = {}
                for r, row in enumerate(node.find_all("tr")):
                    values: list[str] = []
                    for c, cell in enumerate(row.find_all(["td", "th"], recursive=False)):
                        values.append(cell.get_text())
                        try:
                            spans[r, c] = (
                                max(1, int(str(cell.get("rowspan", "1")))),
                                max(1, int(str(cell.get("colspan", "1")))),
                            )
                        except ValueError:
                            spans[r, c] = (1, 1)
                    rows.append(values)
                caption = node.find("caption")
                if caption:
                    builder.add(
                        caption.get_text() + "\n",
                        "caption",
                        location=SourceLocation(element_path=path + "/caption"),
                    )
                builder.table(
                    rows,
                    location=SourceLocation(element_path=path),
                    headers=bool(node.select("tr:first-child th")),
                    spans=spans,
                )
                return
            for index, child in enumerate(node.children):
                child_path = f"{path}/{getattr(child, 'name', None) or 'text'}[{index}]"
                if isinstance(child, Tag):
                    walk(child, child_path)
                elif type(child) is NavigableString and str(child):
                    kind: ElementKind = (
                        "heading"
                        if node.name in {"h1", "h2", "h3", "h4", "h5", "h6"}
                        else "paragraph"
                    )
                    builder.add(
                        str(child),
                        kind,
                        location=SourceLocation(element_path=child_path),
                        level=int(node.name[1]) if kind == "heading" else None,
                    )
            if node.name == "img":
                alt = str(node.get("alt", ""))
                if alt:
                    builder.add(alt, "caption", location=SourceLocation(element_path=path))
                builder.exclusions.append(f"Image pixels not OCR-extracted: {path}")

        walk(soup, "")
        return builder.finish()
