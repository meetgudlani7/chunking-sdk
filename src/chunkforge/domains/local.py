import re

from chunkforge.core.context import Context
from chunkforge.core.document import Document

from .base import DomainEvidence

VOCABULARY = {
    "research": {"abstract", "methodology", "methods", "results", "hypothesis", "references"},
    "legal": {"clause", "agreement", "liability", "shall", "jurisdiction", "indemnity"},
    "finance": {"revenue", "assets", "liabilities", "balance", "cash", "income", "financial"},
    "technical": {"api", "endpoint", "request", "response", "function", "parameter", "return"},
    "insurance": {"coverage", "exclusions", "premium", "insured", "deductible"},
    "invoice": {"invoice", "subtotal", "tax", "total", "quantity"},
    "resume": {"experience", "education", "skills", "employment"},
}


def classify(text: str, evidence_ids: tuple[str, ...] = ()) -> DomainEvidence:
    words = set(re.findall(r"\w+", text.casefold()))
    scores = sorted(
        (
            (len(words & terms), name, tuple(sorted(words & terms)))
            for name, terms in VOCABULARY.items()
        ),
        reverse=True,
    )
    count, name, signals = scores[0]
    if count < 2 or count == scores[1][0]:
        return DomainEvidence(domain="general", confidence=0.0)
    return DomainEvidence(
        domain=name,
        confidence=min(0.95, 0.4 + count * 0.1),
        evidence_ids=evidence_ids,
        signals=signals,
    )


class LocalDomainAnalyzer:
    name = "local_rules"

    def match(self, document: Document) -> float:
        return classify(document.original_text).confidence

    def enrich(self, document: Document, context: Context) -> Document:
        evidence = classify(
            document.original_text, tuple(e.id for e in document.elements if e.text)
        )
        return document.model_copy(
            update={
                "metadata": {
                    **document.metadata,
                    "domain": evidence.domain,
                    "domain_evidence": evidence.model_dump(mode="json"),
                }
            }
        )
