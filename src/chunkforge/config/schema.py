import hashlib
from typing import Literal, Self

from pydantic import Field, field_validator, model_validator

from chunkforge.core.source import Model

StrategyName = Literal[
    "fixed", "recursive", "structural", "table", "record", "clause", "code", "semantic"
]


class ParserConfig(Model):
    allowed_formats: tuple[str, ...] = ()
    enable_ocr: bool = False
    enable_legacy: bool = False
    enable_media: bool = False
    whisper_model: str | None = None
    legacy: Literal["libreoffice"] = "libreoffice"
    media: Literal["whisper_cpp"] = "whisper_cpp"
    enable_local_services: bool = False
    text: Literal["native_text"] = "native_text"
    markdown: Literal["native_markdown"] = "native_markdown"
    html: Literal["native_html"] = "native_html"
    csv: Literal["native_csv"] = "native_csv"
    tsv: Literal["native_csv"] = "native_csv"
    json_parser: Literal["native_json"] = Field(default="native_json", alias="json")
    jsonl: Literal["native_json"] = "native_json"
    xml: Literal["native_xml"] = "native_xml"
    docx: Literal["native_docx"] = "native_docx"
    xlsx: Literal["native_xlsx"] = "native_xlsx"
    pptx: Literal["native_pptx"] = "native_pptx"
    pdf: Literal["pypdf", "pdfplumber", "tesseract_pdf", "grobid"] = "pypdf"
    code: Literal["native_code"] = "native_code"
    notebook: Literal["native_notebook"] = "native_notebook"
    email: Literal["native_email"] = "native_email"
    epub: Literal["native_epub"] = "native_epub"
    odt: Literal["native_odf"] = "native_odf"
    ods: Literal["native_odf"] = "native_odf"
    odp: Literal["native_odf"] = "native_odf"
    rtf: Literal["native_rtf"] = "native_rtf"
    latex: Literal["native_latex"] = "native_latex"
    image: Literal["tesseract"] = "tesseract"
    pdf_fallback: Literal["none", "pypdf", "pdfplumber"] = "none"
    on_partial: Literal["warn", "error"] = "warn"


class ChunkingConfig(Model):
    hierarchy: bool = False
    parent_max_tokens: int = Field(default=2048, ge=1, le=100000)
    tokenizer: Literal["unicode_codepoint_v1", "hf_local"] = "unicode_codepoint_v1"
    tokenizer_path: str | None = None
    max_tokens: int = Field(default=512, ge=1, le=100000)
    target_tokens: int = Field(default=384, ge=1)
    min_tokens: int = Field(default=80, ge=0)
    overlap_tokens: int = Field(default=48, ge=0)

    @model_validator(mode="after")
    def sizes(self) -> Self:
        if not self.min_tokens <= self.target_tokens <= self.max_tokens:
            raise ValueError("require min <= target <= max")
        if self.overlap_tokens >= self.max_tokens:
            raise ValueError("overlap must be smaller than max_tokens")
        return self


class Predicate(Model):
    element_type: (
        Literal["table", "code", "heading", "paragraph", "list", "quote", "cell"] | None
    ) = None
    domain: (
        Literal[
            "research", "legal", "finance", "technical", "insurance", "invoice", "resume", "general"
        ]
        | None
    ) = None
    has_headings: bool | None = None
    capability: Literal["embeddings"] | None = None
    min_confidence: float = Field(default=0, ge=0, le=1)


class Rule(Model):
    when: Predicate
    use: StrategyName


class PlanningConfig(Model):
    override: StrategyName | None = None
    domain: (
        Literal[
            "research", "legal", "finance", "technical", "insurance", "invoice", "resume", "general"
        ]
        | None
    ) = None
    rules: tuple[Rule, ...] = Field(default=(), max_length=100)
    default: StrategyName = "recursive"


class Limits(Model):
    timeout_seconds: float = Field(default=30, ge=0.05, le=30)
    memory_mib: int = Field(default=1024, ge=32, le=4096)
    max_output_bytes: int = Field(default=100 * 1024 * 1024, ge=1024, le=100 * 1024 * 1024)
    max_pages: int = Field(default=200, ge=1, le=200)
    max_input_bytes: int = Field(default=20 * 1024 * 1024, ge=1, le=20 * 1024 * 1024)
    max_elements: int = Field(default=100000, ge=1, le=100000)
    max_chunks: int = Field(default=100000, ge=1, le=100000)
    max_output_chars: int = Field(default=40 * 1024 * 1024, ge=1, le=40 * 1024 * 1024)


class EmbeddingsConfig(Model):
    model_dir: str | None = None
    profile: Literal["bge", "e5"] = "bge"
    local_only: Literal[True] = True
    batch_size: int = Field(default=16, ge=1, le=64)
    max_input_tokens: int = Field(default=512, ge=16, le=512)
    cache_entries: int = Field(default=2048, ge=0, le=10000)


class SemanticConfig(Model):
    threshold: Literal["quantile", "mad"] = "quantile"
    quantile: float = Field(default=0.8, ge=0, le=1)
    mad_scale: float = Field(default=1.5, ge=0, le=10)
    debug: bool = False


class AdvancedConfig(Model):
    provider: Literal["groq", "gemini", "openrouter", "llamacpp"] = "groq"
    model: str = Field(default="openai/gpt-oss-20b", min_length=1, max_length=200)
    api_key_env: Literal["GROQ_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"] = "GROQ_API_KEY"
    allow_remote: bool = False
    server_approved: bool = False
    free_tier_confirmed: bool = False
    paid_fallback: Literal[False] = False
    local_url: Literal["http://127.0.0.1:8080/v1/chat/completions"] = (
        "http://127.0.0.1:8080/v1/chat/completions"
    )
    max_calls_per_document: int = Field(default=1, ge=0, le=2)
    max_total_tokens_per_document: int = Field(default=3000, ge=0, le=3000)
    max_completion_tokens: int = Field(default=256, ge=32, le=512)
    account_max_calls: int = Field(default=1000, ge=0, le=1000)
    account_max_tokens: int = Field(default=200000, ge=0, le=200000)
    timeout_seconds: float = Field(default=10, ge=0.1, le=30)
    minimum_confidence: float = Field(default=0.7, ge=0, le=1)

    @model_validator(mode="after")
    def key_provider(self) -> Self:
        expected = {
            "groq": "GROQ_API_KEY",
            "gemini": "GEMINI_API_KEY",
            "openrouter": "OPENROUTER_API_KEY",
        }
        if self.provider in expected and self.api_key_env != expected[self.provider]:
            raise ValueError("api_key_env must belong to the selected provider")
        return self


class IntelligenceConfig(Model):
    mode: Literal["rule", "semantic", "advanced"] = "rule"
    advanced: AdvancedConfig = AdvancedConfig()
    embeddings: EmbeddingsConfig = EmbeddingsConfig()
    semantic: SemanticConfig = SemanticConfig()
    fallback: Literal["rule", "error"] = "rule"


class ValidationConfig(Model):
    max_repair_passes: int = Field(default=2, ge=0, le=2)


class Config(Model):
    version: Literal[1] = 1
    validation: ValidationConfig = ValidationConfig()
    parser: ParserConfig = ParserConfig()
    intelligence: IntelligenceConfig = IntelligenceConfig()
    planning: PlanningConfig = PlanningConfig()
    chunking: ChunkingConfig = ChunkingConfig()
    limits: Limits = Limits()

    @field_validator("version", mode="before")
    @classmethod
    def exact_version(cls, value: object) -> object:
        if type(value) is not int:
            raise ValueError("version must be an integer")
        return value

    @property
    def effective_hash(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()
