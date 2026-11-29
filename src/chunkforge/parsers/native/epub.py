import posixpath

from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.errors import ChunkForgeError
from chunkforge.core.source import Source, SourceLocation
from chunkforge.parsers.archive import open_archive
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.detect import detect
from chunkforge.parsers.native.html import HTMLParser


def local_path(base: str, href: str) -> str:
    path = posixpath.normpath(posixpath.join(posixpath.dirname(base), href.split("#", 1)[0]))
    if path.startswith(("/", "../")) or ":" in path or "\\" in path:
        raise ChunkForgeError("unsafe EPUB reference")
    return path


class EPUBParser:
    name = "native_epub"

    def supports(self, source: Source) -> bool:
        return detect(source) == "epub"

    def capabilities(self) -> set[str]:
        return {"text", "spine_order", "chapter_paths"}

    def parse(self, source: Source, context: Context) -> Document:
        builder = DocumentBuilder(source, "epub", "application/epub+zip")
        try:
            with open_archive(source.data) as archive:
                if "META-INF/encryption.xml" in archive.namelist():
                    raise ChunkForgeError("encrypted EPUB resources are unsupported")
                container = ET.fromstring(archive.read("META-INF/container.xml"), forbid_dtd=True)
                rootfile = next(e for e in container.iter() if e.tag.endswith("}rootfile"))
                package = local_path("", rootfile.attrib["full-path"])
                opf = ET.fromstring(archive.read(package), forbid_dtd=True)
                manifest = {e.attrib["id"]: e.attrib for e in opf.iter() if e.tag.endswith("}item")}
                spine = [e.attrib["idref"] for e in opf.iter() if e.tag.endswith("}itemref")]
                processed: set[str] = set()
                for item_id in spine + [key for key in manifest if key not in spine]:
                    item = manifest[item_id]
                    path = local_path(package, item["href"])
                    if path in processed:
                        continue
                    processed.add(path)
                    if item.get("media-type") not in {"application/xhtml+xml", "text/html"}:
                        builder.exclusions.append(f"Non-HTML EPUB resource excluded: {path}")
                        continue
                    document = HTMLParser().parse(
                        Source(filename="chapter.html", data=archive.read(path)), context
                    )
                    for e in document.elements:
                        if e.text:
                            builder.add(
                                e.text,
                                e.kind,
                                location=SourceLocation(
                                    element_path=path + (e.source[0].element_path or "")
                                ),
                            )
                    exclusions = document.metadata.get("exclusions", [])
                    if isinstance(exclusions, list):
                        builder.exclusions.extend(str(x) for x in exclusions)

        except (KeyError, StopIteration, ET.ParseError, DefusedXmlException) as exc:
            raise ChunkForgeError("invalid EPUB container") from exc
        builder.warnings.append(
            "EPUB spine text first; supplemental HTML follows; table text flattened."
        )
        return builder.finish()
