from typing import Protocol

import numpy as np
from numpy.typing import NDArray

from chunkforge.core.context import Context, Tokenizer
from chunkforge.core.document import Document
from chunkforge.core.source import Model
from chunkforge.domains.base import DomainEvidence
from chunkforge.planning.regions import Region


class Analysis(Model):
    domain_candidates: tuple[DomainEvidence, ...] = ()
    boundary_ids: tuple[str, ...] = ()
    diagnostics: tuple[str, ...] = ()


class IntelligenceProvider(Protocol):
    def analyze(
        self, document: Document, regions: tuple[Region, ...], context: Context
    ) -> Analysis: ...


class EmbeddingProvider(Protocol):
    id: str
    max_input_tokens: int

    @property
    def tokenizer(self) -> Tokenizer: ...

    def embed(self, texts: list[str]) -> NDArray[np.float32]: ...
