from pathlib import Path
from time import perf_counter
from typing import Literal
from uuid import uuid4

from pydantic import Field

from chunkforge.config.loader import load_yaml
from chunkforge.config.schema import Config
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context, Tokenizer, UnicodeTokenizer
from chunkforge.core.document import Document
from chunkforge.core.errors import (
    BackendUnavailable,
    ChunkForgeError,
    InvalidConfiguration,
    ResourceLimit,
    UnsupportedFormat,
)
from chunkforge.core.source import Model, Source
from chunkforge.core.tokenizers import LocalTokenizer
from chunkforge.domains.local import LocalDomainAnalyzer, classify
from chunkforge.intelligence.advanced import AdvancedAdvisor, Transport, http_transport
from chunkforge.intelligence.base import EmbeddingProvider
from chunkforge.intelligence.budget import BudgetLedger
from chunkforge.intelligence.embeddings import ONNXEmbeddings
from chunkforge.parsers.adapters.grobid import GROBIDParser
from chunkforge.parsers.adapters.legacy import LegacyParser
from chunkforge.parsers.adapters.media import MediaParser
from chunkforge.parsers.adapters.pdf import PDFPlumberParser, PyPDFParser
from chunkforge.parsers.adapters.tesseract import PDFOCRParser, TesseractParser
from chunkforge.parsers.adapters.text_formats import LaTeXParser, RTFParser
from chunkforge.parsers.detect import detect
from chunkforge.parsers.native.code import SourceCodeParser
from chunkforge.parsers.native.csv import CSVParser
from chunkforge.parsers.native.docx import DOCXParser
from chunkforge.parsers.native.email import EmailParser
from chunkforge.parsers.native.epub import EPUBParser
from chunkforge.parsers.native.html import HTMLParser
from chunkforge.parsers.native.json import JSONParser
from chunkforge.parsers.native.markdown import MarkdownParser
from chunkforge.parsers.native.notebook import NotebookParser
from chunkforge.parsers.native.odf import ODFParser
from chunkforge.parsers.native.pptx import PPTXParser
from chunkforge.parsers.native.text import TextParser
from chunkforge.parsers.native.xlsx import XLSXParser
from chunkforge.parsers.native.xml import XMLParser
from chunkforge.parsers.quality import ParseQuality, assess
from chunkforge.parsers.registry import ParserRegistry
from chunkforge.planning.planner import plan_regions
from chunkforge.strategies.base import Chunker
from chunkforge.strategies.clause import ClauseChunker
from chunkforge.strategies.code import CodeChunker
from chunkforge.strategies.fixed import FixedChunker
from chunkforge.strategies.hierarchy import attach_parents
from chunkforge.strategies.recursive import RecursiveChunker
from chunkforge.strategies.registry import ChunkerRegistry
from chunkforge.strategies.semantic import SemanticChunker
from chunkforge.strategies.structural import StructuralChunker
from chunkforge.strategies.table import RecordChunker, TableChunker
from chunkforge.validation.coverage import Coverage
from chunkforge.validation.repair import validate_or_repair


class Diagnostics(Model):
    repair_passes: int = 0
    isolation: str = "inprocess"
    worker_peak_rss_bytes: int | None = None
    requested_mode: str = "rule"
    effective_mode: str = "rule"
    parser: str
    config_hash: str
    request_id: str
    stage_timings: dict[str, float] = Field(default_factory=dict)
    parse_quality: ParseQuality | None = None
    parser_fallback_reason: str | None = None
    parse_coverage_status: str = "all decoded source characters retained"
    provider_calls: int = 0
    provider_reserved_tokens: int = 0
    fallback_reason: str | None = None
    warnings: tuple[str, ...] = ()


class Result(Model):
    schema_version: Literal["1.0"] = "1.0"
    document: Document
    chunks: tuple[Chunk, ...]
    coverage: Coverage
    diagnostics: Diagnostics


class Pipeline:
    def __init__(
        self,
        config: Config | None = None,
        *,
        parsers: ParserRegistry | None = None,
        chunkers: ChunkerRegistry | None = None,
        embeddings: EmbeddingProvider | None = None,
        budget: BudgetLedger | None = None,
        transport: Transport = http_transport,
    ) -> None:
        self.config = config or Config()
        self.embeddings = embeddings
        self.budget = budget or BudgetLedger()
        self.transport = transport
        self.parsers = parsers or ParserRegistry(
            [
                TextParser(),
                MarkdownParser(),
                CSVParser(),
                JSONParser(),
                XMLParser(),
                HTMLParser(),
                DOCXParser(),
                XLSXParser(),
                PPTXParser(),
                PyPDFParser(),
                PDFPlumberParser(),
                SourceCodeParser(),
                NotebookParser(),
                EmailParser(),
                EPUBParser(),
                ODFParser(),
                RTFParser(),
                LaTeXParser(),
                TesseractParser(),
                PDFOCRParser(),
                GROBIDParser(),
                LegacyParser(),
                MediaParser(self.config.parser.whisper_model),
            ]
        )
        self.chunkers = chunkers or ChunkerRegistry(
            [
                FixedChunker(),
                RecursiveChunker(),
                StructuralChunker(),
                TableChunker(),
                RecordChunker(),
                ClauseChunker(),
                CodeChunker(),
            ]
        )

    @classmethod
    def from_yaml(cls, path: str | Path) -> "Pipeline":
        return cls(load_yaml(path))

    def process(self, path: str | Path) -> Result:
        path = Path(path)
        with path.open("rb") as stream:
            data = stream.read(self.config.limits.max_input_bytes + 1)
        return self.process_bytes(data, filename=path.name)

    def process_bytes(self, data: bytes, *, filename: str = "document.txt") -> Result:
        start = perf_counter()
        if len(data) > self.config.limits.max_input_bytes:
            raise ResourceLimit("input exceeds configured byte limit")
        source = Source(data=data, filename=filename)
        fmt = detect(source)
        if self.config.parser.allowed_formats and fmt not in self.config.parser.allowed_formats:
            raise UnsupportedFormat("format disabled by server policy")
        if fmt == "image" and not self.config.parser.enable_ocr:
            raise BackendUnavailable("OCR is disabled; explicitly enable parser.enable_ocr")
        if fmt == "legacy" and not self.config.parser.enable_legacy:
            raise BackendUnavailable("legacy conversion is disabled")
        if fmt == "media" and not self.config.parser.enable_media:
            raise BackendUnavailable("media transcription is disabled")
        name = str(getattr(self.config.parser, "json_parser" if fmt == "json" else fmt))
        if name == "tesseract_pdf" and not self.config.parser.enable_ocr:
            raise BackendUnavailable("PDF OCR is disabled")
        if name == "grobid" and not self.config.parser.enable_local_services:
            raise BackendUnavailable("local parser services are disabled")
        parser = self.parsers.get(name)
        if not parser.supports(source):
            raise UnsupportedFormat("configured parser does not support source")
        tokenizer: Tokenizer = UnicodeTokenizer()
        if self.config.chunking.tokenizer == "hf_local":
            if not self.config.chunking.tokenizer_path:
                raise InvalidConfiguration("hf_local requires a tokenizer_path")
            tokenizer = LocalTokenizer(self.config.chunking.tokenizer_path)
        context = Context(
            tokenizer,
            self.config.limits.max_chunks,
            self.config.limits.max_output_chars,
            self.config.limits.max_pages,
        )
        parser_fallback_reason: str | None = None
        try:
            document = parser.parse(source, context)
        except ChunkForgeError as exc:
            allowed = isinstance(exc, BackendUnavailable) or "no extractable text" in str(exc)
            fallback = self.config.parser.pdf_fallback
            if fmt != "pdf" or fallback == "none" or fallback == name or not allowed:
                raise
            parser_fallback_reason = f"{name} unavailable or empty; selected {fallback}"
            parser = self.parsers.get(fallback)
            document = parser.parse(source, context)
        except Exception as exc:
            raise ChunkForgeError("document parser failed") from exc
        if (
            self.config.parser.on_partial == "error"
            and document.metadata.get("parse_coverage") == "partial"
        ):
            raise ChunkForgeError("parser reported excluded content under strict policy")
        if len(document.elements) > self.config.limits.max_elements:
            raise ResourceLimit("too many parsed elements")
        if len(document.original_text) > (
            self.config.limits.max_chunks * self.config.chunking.max_tokens
        ):
            raise ResourceLimit("source cannot fit within output chunk limit")
        parsed = perf_counter()
        document = LocalDomainAnalyzer().enrich(document, context)
        requested_mode = self.config.intelligence.mode
        effective_mode = "rule"
        fallback_reason: str | None = None
        semantic: SemanticChunker | None = None
        planning = self.config.planning
        if requested_mode in {"semantic", "advanced"}:
            try:
                provider = self.embeddings
                if provider is None:
                    cfg = self.config.intelligence.embeddings
                    if cfg.model_dir is None:
                        raise BackendUnavailable("semantic model_dir is not configured")
                    provider = ONNXEmbeddings(
                        cfg.model_dir,
                        profile=cfg.profile,
                        batch_size=cfg.batch_size,
                        max_input_tokens=cfg.max_input_tokens,
                        cache_entries=cfg.cache_entries,
                    )
                semantic = SemanticChunker(provider, self.config.intelligence.semantic)
                effective_mode = "semantic"
            except (ChunkForgeError, OSError, ValueError) as exc:
                if self.config.intelligence.fallback == "error":
                    raise BackendUnavailable("required semantic backend unavailable") from exc
                fallback_reason = "semantic backend unavailable"
            if planning.default == "recursive" and semantic is not None:
                planning = planning.model_copy(update={"default": "semantic"})
        advice = None
        provider_calls = provider_reserved_tokens = 0
        if requested_mode == "advanced":
            advanced_cfg = self.config.intelligence.advanced
            if classify(document.original_text).confidence < advanced_cfg.minimum_confidence:
                advanced = AdvancedAdvisor(advanced_cfg, self.budget, self.transport).advise(
                    document
                )
                provider_calls, provider_reserved_tokens = advanced.calls, advanced.reserved_tokens
                if (
                    advanced.advice
                    and advanced.advice.confidence >= advanced_cfg.minimum_confidence
                ):
                    advice = advanced.advice
                    effective_mode = "advanced"
                    fallback_reason = None
                    document = document.model_copy(
                        update={
                            "metadata": {
                                **document.metadata,
                                "domain": advice.domain,
                                "advanced_evidence_ids": list(advice.evidence_ids),
                            }
                        }
                    )
                else:
                    if self.config.intelligence.fallback == "error":
                        raise BackendUnavailable("required advanced advice unavailable")
                    fallback_reason = (
                        advanced.reason or "advanced advice below confidence threshold"
                    )
            else:
                fallback_reason = "local evidence sufficient; advanced request skipped"
        planned = plan_regions(
            document, planning, frozenset({"embeddings"}) if semantic else frozenset(), advice
        )

        def execute(use_semantic: bool) -> list[Chunk]:
            chunks: list[Chunk] = []
            output_chars = 0
            for item in planned:
                strategy: Chunker
                if item.strategy == "semantic":
                    if use_semantic and semantic is not None:
                        strategy = semantic
                    elif requested_mode == "rule":
                        raise InvalidConfiguration("semantic strategy requires semantic mode")
                    else:
                        strategy = self.chunkers.get("recursive")
                else:
                    strategy = self.chunkers.get(item.strategy)
                batch = strategy.chunk(item.region, self.config.chunking, context)
                output_chars += sum(len(chunk.content) for chunk in batch)
                if len(chunks) + len(batch) > self.config.limits.max_chunks:
                    raise ResourceLimit("too many output chunks")
                if output_chars > self.config.limits.max_output_chars:
                    raise ResourceLimit("output exceeds character limit")
                chunks.extend(batch)
            return chunks

        try:
            chunks = execute(semantic is not None)
        except (ChunkForgeError, RuntimeError, ValueError) as exc:
            if (
                semantic is None
                or self.config.intelligence.fallback == "error"
                or isinstance(exc, ResourceLimit)
            ):
                raise
            chunks = execute(False)
            effective_mode, fallback_reason = (
                "rule",
                "semantic inference failed; recomputed with rules",
            )
        if self.config.chunking.hierarchy:
            chunks = attach_parents(document, chunks, self.config.chunking, context)
            if (
                len(chunks) > self.config.limits.max_chunks
                or sum(len(c.content) for c in chunks) > self.config.limits.max_output_chars
            ):
                raise ResourceLimit("hierarchy output limit")
        chunked = perf_counter()
        chunks, coverage, repair_passes = validate_or_repair(
            document,
            chunks,
            self.config.chunking,
            context,
            self.config.validation.max_repair_passes,
        )
        if (
            len(chunks) > self.config.limits.max_chunks
            or sum(len(c.content) for c in chunks) > self.config.limits.max_output_chars
        ):
            raise ResourceLimit("repaired output limit")
        return Result(
            document=document,
            chunks=tuple(chunks),
            coverage=coverage,
            diagnostics=Diagnostics(
                parser=parser.name,
                repair_passes=repair_passes,
                parse_quality=assess(document),
                parser_fallback_reason=parser_fallback_reason,
                requested_mode=requested_mode,
                effective_mode=effective_mode,
                fallback_reason=fallback_reason,
                provider_calls=provider_calls,
                provider_reserved_tokens=provider_reserved_tokens,
                config_hash=self.config.effective_hash,
                request_id=str(uuid4()),
                warnings=document.diagnostics,
                parse_coverage_status=str(
                    document.metadata.get("parse_coverage", "complete decoded text")
                ),
                stage_timings={
                    "parse": parsed - start,
                    "chunk": chunked - parsed,
                    "validate": perf_counter() - chunked,
                },
            ),
        )
