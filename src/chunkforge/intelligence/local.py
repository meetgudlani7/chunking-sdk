from chunkforge.core.context import Context
from chunkforge.core.document import Document
from chunkforge.domains.local import classify
from chunkforge.planning.regions import Region

from .base import Analysis


class RuleIntelligence:
    def analyze(
        self, document: Document, regions: tuple[Region, ...], context: Context
    ) -> Analysis:
        evidence = classify(
            document.original_text, tuple(e.id for e in document.elements if e.text)
        )
        return Analysis(domain_candidates=(evidence,), diagnostics=("Deterministic lexical rules",))
