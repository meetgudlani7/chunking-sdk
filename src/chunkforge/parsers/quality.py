from chunkforge.core.document import Document
from chunkforge.core.source import Model


class ParseQuality(Model):
    extracted_characters: int
    replacement_characters: int
    empty_elements: int
    completeness: str


def assess(document: Document) -> ParseQuality:
    return ParseQuality(
        extracted_characters=len(document.original_text),
        replacement_characters=document.original_text.count("\ufffd"),
        empty_elements=sum(not e.text.strip() for e in document.elements),
        completeness=str(document.metadata.get("parse_coverage", "complete decoded text")),
    )
