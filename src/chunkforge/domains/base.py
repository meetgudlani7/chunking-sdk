from typing import Protocol

from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.core.source import Model


class DomainEvidence(Model):
    domain: str
    confidence: float
    evidence_ids: tuple[str, ...] = ()
    signals: tuple[str, ...] = ()
    calibrated: bool = False


class DomainAnalyzer(Protocol):
    name: str

    def match(self, document: Document) -> float: ...
    def enrich(self, document: Document, context: Context) -> Document: ...
