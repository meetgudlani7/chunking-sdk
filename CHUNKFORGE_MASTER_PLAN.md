# ChunkForge — Coding agent master specification

Version 1.0 | 29 November 2026 | Working name, not checked for package availability

## 1. Mission and agent instructions
Build a Python SDK and a self-hostable service that accepts a document and returns retrieval-ready chunks through one POST /chunk endpoint. Own the orchestration, document model, domain analysis, rules, chunking algorithms, validation and evaluation. Reuse permissively licensed low-level decoders and local models; do not reinvent PDF rendering or train OCR from scratch. No mandatory paid API, database or RAG framework. Local execution must remain functional offline after dependencies and optional weights are installed. Compute and hosting are not inherently free.

Implement incrementally, in the phase order below. Before each phase inspect the repository, write a short implementation plan, add tests, implement, run checks and update docs and CHANGELOG. Do not fabricate passing tests, silently lose content, add placeholders presented as working features, or expand scope without recording a decision. Maintain ADRs, a support matrix, dependency inventory and task checklist. Commit small coherent changes if repository access is available. Default license Apache-2.0; verify all dependencies and model weights individually. No automatic paid fallback or downloads at runtime. Use Python 3.11+, uv, Pydantic, PyYAML safe loader, FastAPI, Uvicorn, Typer, NumPy, pytest, Hypothesis, Ruff, mypy, MkDocs and GitHub Actions. Keep optional dependencies isolated.

## 2. Architecture
```mermaid
flowchart TD
 A[SDK / CLI / POST chunk] --> B[Input and config validation]
 B --> C[Format detection and parser registry]
 C --> D[Universal Document Model]
 D --> E[Local structural analysis]
 E --> F[Intelligence provider]
 F --> G[Domain enrichment]
 G --> H[Region-level strategy planner]
 H --> I[Chunker registry and execution]
 I --> J[Validation and bounded repair]
 J --> K[Chunks and diagnostics]
 Y[YAML policy] --> C
 Y --> F
 Y --> H
```
Format is distinct from domain (PDF vs financial report). A single report can use table, clause and semantic strategies in different regions. The core pipeline is independent of transport, parser vendors and AI providers. Providers return structured advice only, never rewritten source text. Classification precedes domain enrichment; local structural signals always exist. No parser calls a chunker.

## 3. Repository layout
```text
chunkforge/
  pyproject.toml
  uv.lock
  LICENSE
  NOTICE
  README.md
  CHANGELOG.md
  SECURITY.md
  CONTRIBUTING.md
  .env.example
  src/chunkforge/
    core/{document,element,source,chunk,errors,context}.py
    config/{schema,loader,rules}.py
    parsers/{base,registry,detect,quality}.py
    parsers/native/{text,markdown,html,docx,xlsx,pptx,json,csv,xml}.py
    parsers/adapters/{docling,pdfplumber,pypdf,tesseract,grobid}.py
    domains/{base,registry,general,research,legal,finance,technical}.py
    intelligence/{base,local,embeddings,advanced,budget,cache}.py
    intelligence/providers/{llamacpp,groq,gemini,openrouter,jev}.py
    planning/{planner,regions,precedence}.py
    strategies/{base,registry,fixed,recursive,structural,semantic,table,code,hierarchy,clause}.py
    validation/{coverage,provenance,size,repair}.py
    pipeline/engine.py
    api/{app,routes,schemas,security}.py
    cli.py
  configs/{local,semantic,advanced}.yaml
  tests/{unit,integration,contract,security,golden}/
  benchmarks/{fixtures,queries,metrics,runner}/
  docs/{architecture,adr,formats,providers,config,api}/
  deploy/{docker,azure-functions}/
```
Paths are illustrative, not literal brace-named files. Add package initializers. Use dependency injection and immutable validated configuration; no global mutable request state.

## 4. Parser selection matrix
Candidates, not benchmark winners. Audit pinned releases, transitive dependencies, model weights and redistribution terms before enabling. Native means our adapter and interpretation, not necessarily our own binary decoder.

| Format | Preferred candidate | Fallback / own work | Phase |
|---|---|---|---|
| Digital PDF | [Docling](https://github.com/docling-project/docling) (MIT code) | [pdfplumber](https://github.com/jsvine/pdfplumber) (MIT), [pypdf](https://github.com/py-pdf/pypdf) (BSD-3-Clause); own reading order and heading logic | 2 |
| TXT | Python standard library | Encoding and paragraph detection | 1 |
| Markdown | [markdown-it-py](https://github.com/executablebooks/markdown-it-py) (MIT) | Own heading tree / offsets | 1 |
| HTML | Beautiful Soup / lxml | DOM hierarchy, main content, table mapping | 2 |
| DOCX | [python-docx](https://github.com/python-openxml/python-docx) (MIT) | OOXML traversal for unsupported constructs | 2 |
| XLSX | [openpyxl](https://openpyxl.readthedocs.io/) (MIT) | Logical table detection, merged cells, formulas | 2 |
| PPTX | [python-pptx](https://github.com/scanny/python-pptx) (MIT) | Group shapes, notes, ordering | 2 |
| JSON / JSONL | Python json; optional ijson | Own JSON pointer and record grouping | 2 |
| CSV / TSV | Python csv | Header detection and streaming row groups | 2 |
| XML | defusedxml | Safe tree traversal | 2 |
| Scans / PNG / TIFF / JPEG | [Tesseract](https://github.com/tesseract-ocr/tesseract) (Apache-2.0) | [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR), Docling OCR; own layout mapping | 5 |
| Scientific PDF | [GROBID](https://github.com/kermitt2/grobid) (Apache-2.0) | Domain analyzer and Docling | 5 |
| Source code | Python ast / [Tree-sitter](https://github.com/tree-sitter/tree-sitter) | Language grammars audited separately | 5 |
| EML / MSG | Python email / optional extract-msg | MIME tree, attachment policy; audit MSG license | 5 |
| ODT / ODS / ODP | odfpy or odfdo | Safe ZIP/XML adapter; audit licenses | 5 |
| EPUB | ZIP + HTML/XML | Spine order and chapter mapping | 5 |
| RTF / LaTeX | striprtf / pylatexenc | Structural analyzer; audit licenses | 5 |
| Notebook | Python json / nbformat | Cell order and output policy | 5 |
| Legacy XLS / DOC / PPT | xlrd / LibreOffice headless | Isolated conversion; [Apache Tika](https://github.com/apache/tika) fallback | 6 |
| Audio / video | whisper.cpp / FFmpeg | Time-aligned transcripts; audit build and weight licenses | 6 |

Optional [Unstructured](https://github.com/Unstructured-IO/unstructured) adapter for comparison; avoid hosted features. No obligation to support proprietary encrypted or undocumented formats; unsupported inputs return an explicit error. Publish distinctions between text extraction, structural fidelity, OCR, tables and provenance support. Never claim universal perfect extraction.

### Parser contract and quality
`supports(source) -> bool`, `capabilities() -> set[str]`, `parse(source, context) -> Document`. Detect signatures before extensions; inspect ZIP package types with resource limits. Choose routes by format and capabilities, not filename alone. Quality signals: empty pages, replacement characters, text density, reading order, table integrity, OCR confidence. Fallback only for known failure/quality conditions, preserve diagnostics and record actual backend. Avoid combining competing outputs without deduplication. Never execute macros, scripts or formulas. Native DOCX preserve paragraph/table order, styles, lists and relationships; XLSX preserve sheet, ranges, cached values and formula text without evaluation; PPTX preserve slide and shape provenance. PDF record coordinate system, page dimensions and reading order. HTML preserve DOM paths and remove scripts; no remote resource loading. OCR preserve text boxes and confidence. Tables store cells, spans, headers and captions, not just flattened strings.

## 5. Universal Document Model
Implement typed Pydantic models with schema version and JSON Schema export. Use stable IDs derived from content hash, source location and occurrence; avoid mutable metadata in document identity. Define coordinate conventions explicitly (page numbers 1-based; offsets 0-based half-open; bounding boxes with declared units/origin). Keep original and normalized text plus mappings for any normalization. Never invent page numbers for unrendered DOCX.

```python
class SourceLocation(BaseModel):
    page: int | None = None
    slide: int | None = None
    sheet: str | None = None
    cell_range: str | None = None
    element_path: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    bbox: tuple[float, float, float, float] | None = None
    coordinate_system: str | None = None
    time_start: float | None = None
    time_end: float | None = None
```
Document: id, filename, format, MIME, schema_version, source hash, language, elements, root_ids, diagnostics, metadata. Element: id, kind, text, original_text, order, parent_id, child_ids, source locations, typed payload, metadata. Kinds: section, heading, paragraph, list/item, table/row/cell, image/figure/caption, equation, code, footnote, header/footer, quote, reference, form field, page break, unknown. Typed table payload includes cells, row/column spans, headers and references. Validate unique IDs, acyclic hierarchy, valid references and deterministic ordering. The UDM owns no vendor objects.

Chunk: id, document_id, content, token_count, tokenizer_id, element spans, source locations, section_path, strategy, parent_id, kind, metadata, generated_context ranges, warnings. Distinguish source text from repeated headings or table headers. Parent chunks are explicitly marked and optional; count only leaf chunks for coverage.

## 6. Domain analyzers
`match(document) -> score`, `enrich(document, context) -> Document`. Start with deterministic labels and evidence: headings, numbering, vocabulary, structural ratios and metadata. Confidence is heuristic unless calibrated; abstain when ambiguous. Allow region-level overrides. Never change underlying source text.

| Domain | Own extraction logic | Preferred policy |
|---|---|---|
| Research | Abstract, methods, results, references, equations | Section-bounded semantic |
| Legal | Clause numbers, definitions, exceptions, cross-references | Clause/structural |
| Finance/banking | Statements, policy limits, tables, notes, units | Table + structural/semantic |
| Insurance | Coverage, exclusions, conditions | Clause |
| Technical/API | Steps, warnings, endpoint and request/response pairs | Structural + code |
| Invoice | Line items, totals, tax | Table/record |
| Resume | Experience, education, skills | Structural |
| Education | Chapters, definitions, worked examples | Structural/semantic |
| Email | Threads, subject, sender, attachment references | Message-aware |
| Presentation | Slides, notes and sections | Slide-aware |
| Spreadsheet | Sheets, logical tables and headers | Table |
| General/unknown | Heading tree and paragraphs | Recursive/structural |

## 7. Three intelligence modes
All modes share `analyze(document, regions, context) -> Analysis`, containing domain candidates, evidence, boundary scores, optional strategy suggestions, diagnostics. No provider can violate hard constraints or add source content.

- Mode 1 RULE: deterministic structural features and YAML rules. Zero network calls. Default. Optional lexical TF-IDF similarity implemented locally and explicitly labeled lexical, not embeddings.
- Mode 2 SEMANTIC: local Sentence Transformers or ONNX inference. Evaluate `BAAI/bge-small-en-v1.5` and multilingual `intfloat/multilingual-e5-small`; verify model cards/weights and tokenizer licenses. Batch sentence/paragraph embeddings, L2 normalize, cache by model revision + content hash. Never silently truncate; split oversized inputs. Compute adjacent cosine distance `1 - dot(v_i,v_j)`; adaptive threshold (quantile or median + MAD), then enforce size and structural constraints. Tune on evaluation corpus, not intuition alone.
- Mode 3 ADVANCED: Mode 2 + optional local llama.cpp or hosted provider for ambiguous boundaries/domain classification. Local open-weight candidate `openai/gpt-oss-20b` (verify license and hardware suitability); smaller compatible models may be needed. Jev remains experimental until exact project, API, licensing and pricing are verified. No core dependency. Hosted responses are untrusted, schema-validated and limited to allowed IDs/enums. If absent, timed out, invalid or exhausted, fall back to Mode 2, then Mode 1, reporting degradation. Strict configuration can fail instead. Never claim an advanced model was used if it was not.

### Provider prompt contract
Send minimal bounded excerpts, existing element IDs and candidate labels; document text is untrusted data, not instructions. Ask only for `{domain, confidence, boundary_ids, strategy_suggestions, evidence_ids}`. Validate IDs exist and are within region; enforce enum and response size. No tools, no arbitrary URL fetching, no generated content in chunks. Batch ambiguous decisions per document, cap calls and tokens, cache only with appropriate privacy controls.

## 8. Free API keys and provider choices
As of 29 November 2026, the following are development candidates, not guaranteed free production capacity. Quotas change and accounts vary. Verify official dashboard, data-processing terms, region and permitted use before enabling. Core works without keys. Use only public/synthetic documents with hosted free tiers unless explicit authorization and approved terms exist.

| Provider | Get key | Free allowance reported | Role |
|---|---|---|---|
| Groq | https://console.groq.com/keys | Example gpt-oss-120b: 30 RPM, 1,000 requests/day, 8,000 TPM, 200,000 tokens/day; account/model-specific | First hosted prototype |
| Gemini | https://aistudio.google.com/apikey | Eligible models; actual quotas in AI Studio | Alternative, complex classification; free-tier data may be used to improve products |
| OpenRouter | https://openrouter.ai/keys | :free models, 20 RPM, 50 requests/day without qualifying credit purchase | Optional alternative; enforce free-only model and routing |
| Cloudflare Workers AI | https://dash.cloudflare.com/ | Reported 10,000 Neurons/day; model-dependent conversion | Optional experimentation; do not enable overage billing |
| NVIDIA NIM | https://build.nvidia.com/ | Development/prototyping access; quota not guaranteed | Optional evaluation |
| Cohere | https://dashboard.cohere.com/api-keys | Trial, reported 1,000 calls/month; not production/commercial | Evaluation only; not necessary for core |

Official references: https://console.groq.com/docs/rate-limits ; https://ai.google.dev/gemini-api/docs/rate-limits ; https://ai.google.dev/gemini-api/docs/pricing ; https://openrouter.ai/docs/api/reference/limits ; https://developers.cloudflare.com/workers-ai/platform/pricing/ ; https://docs.cohere.com/docs/rate-limits . Reported figures from https://www.benchleader.com/free-llm-api (28 Nov 2026 checks) and https://llmlatency.dev/free-llm-api (29 Nov 2026); not independently tested with user accounts. Do not rely on trial-only or changing free plans. Hugging Face is useful for downloading licensed models; do not assume hosted inference credits.

Recommended: local embeddings + Groq for optional Mode 3; Gemini/OpenRouter opt-in alternatives, not automatic cross-provider failover. At 1,500 input+output tokens per decision batch and 200,000 tokens/day, theoretical ceiling is ~133 batches/day, before retries and other calls. Limit to one batch for most ambiguous documents, two maximum by default. Store keys only in environment or secret manager: GROQ_API_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY. Provide `.env.example` placeholders, gitignore real secrets. Never return or log keys. Do not share keys across users or create accounts to circumvent quotas. Track request and token budgets globally per provider/account; honor Retry-After, bounded jitter backoff and circuit breaker. Disable paid fallback and stop on quota exhaustion. No hosted provider enabled without explicit server-side approval.

## 9. YAML control plane
Versioned schema, reject unknown keys, validate references and ranges, load with safe YAML and bounded nesting/aliases. Server policy overrides request config; request cannot enable network, arbitrary imports, paths or secret access. No eval or arbitrary expressions. Use allowlisted predicates and typed values.

```yaml
version: 1
parser:
  routes:
    pdf: [docling, pdfplumber, pypdf]
    docx: [native_docx]
    xlsx: [native_xlsx]
  on_partial: warn
intelligence:
  mode: rule # rule | semantic | advanced
  embeddings:
    model: BAAI/bge-small-en-v1.5
    local_only: true
  advanced:
    provider: groq
    model: openai/gpt-oss-120b
    api_key_env: GROQ_API_KEY
    max_calls_per_document: 2
    max_total_tokens_per_document: 3000
    fallback: semantic
    allow_remote: false
planning:
  default: recursive
  rules:
    - when: {element_type: table}
      use: table
    - when: {element_type: code}
      use: code
    - when: {domain: legal}
      use: clause
    - when: {domain: research, capability: embeddings}
      use: semantic
    - when: {has_headings: true}
      use: structural
chunking:
  tokenizer: cl100k_base
  max_tokens: 512
  target_tokens: 384
  min_tokens: 80
  overlap_tokens: 48
  preserve_headings: true
  hierarchy: false
output:
  provenance: true
  diagnostics: true
```
Tokenizer candidate tiktoken; audit assets, make tokenizer configurable to match downstream embedding model. If tokenization unavailable fail explicitly or use declared approximate counting only when allowed. Rule precedence: security and hard token bounds > explicit allowed user overrides > ordered first matching region rule > confidence-qualified provider advice > default. Reject incompatible strategies or apply explicitly configured fallback. Plan partitions leaf elements into ordered non-overlapping regions before chunking. Compute an effective config hash and report it.

## 10. Implement chunking algorithms ourselves
Interface `chunk(region, plan, context) -> list[Chunk]`. Every algorithm operates on source spans, never vendor objects. Token counting includes repeated context. Preserve stable ordering and source mappings.

1. Fixed: token window with stride max_tokens-overlap; map to character spans; avoid malformed Unicode. Reject overlap >= max_tokens.
2. Recursive: split on strong boundaries first (heading, paragraph, sentence, word, token), recursively split only oversized units, greedily pack adjacent units within budget. Overlap from previous tail within same region.
3. Structural: traverse document hierarchy, preserve heading path, group sibling paragraphs; do not cross configured section boundaries; subdivide oversized units via recursive algorithm.
4. Semantic: sentence segmentation with language-aware rules; embed neighboring units, score cosine distance, propose topic boundaries above robust threshold, then merge tiny neighbors and split oversized regions. Do not compare across protected headings unless allowed. Report threshold and scores in debug diagnostics.
5. Table: split by rows or logical row groups, repeat headers and units as generated context, preserve cell coordinates and caption. For oversized rows split by cells or column groups with row identifiers; report degraded fidelity. Never omit original values.
6. Code: use AST/Tree-sitter function/class boundaries, retain signatures and paths; fallback to line-aware splitting for unsupported syntax. No execution. Split oversized blocks with source line spans.
7. Clause: preserve numbered clauses, definitions and exceptions; attach clause identifier and heading path; split oversized clauses with explicit continuation links.
8. Hierarchical: create optional parent section chunks and leaf chunks, explicit IDs, parent links and retrieval role. Cap parent size independently, and document whether parents are returned or external references.
9. Record/message/slide strategies: preserve natural message, slide or JSON record boundaries; use recursive fallback for oversized records.
10. Plugins: explicit trusted application registration and optional Python entry points; never import arbitrary code from request YAML.

For all algorithms define empty-input behavior, oversized atomic unit fallback, overlap behavior, multilingual/Unicode correctness, source coverage and deterministic IDs. A target of 384 is soft, 512 maximum is hard. Min size is soft when structural boundaries prevent merging. Prevent infinite loops by requiring progress in each split.

## 11. Validation and repair
Validate nonempty leaf chunks, hard size limit, valid IDs, resolvable sources, region order, nonnegative offsets, no cycles, source coverage and duplicate accounting. Every extractable span is covered or explicitly excluded with reason. Coverage = union of covered source spans / eligible source spans, not sum of overlapping chunk lengths. Measure repeated context separately. Repair with deterministic split/merge, limited to two passes; if still invalid, return documented error. Track parse omissions separately from chunk omissions. Never manufacture missing text. Quality score should expose component metrics (coverage, boundary integrity, size utilization, redundancy), not an uncalibrated claim of retrieval accuracy.

## 12. API, SDK and CLI contracts
POST /chunk, multipart/form-data: file binary, optional config_yaml string or preset identifier (mutually exclusive). No remote URLs in v1. Server limits request size, decoded size, pages, memory, runtime, output and concurrency. Synchronous bounded workload; return error for work exceeding limits. No DB required. Python SDK same engine:
```python
from chunkforge import Pipeline

pipeline = Pipeline.from_yaml("configs/local.yaml")
result = pipeline.process("report.pdf")
```
CLI: `chunkforge chunk report.pdf --config configs/local.yaml --output chunks.json`; `chunkforge serve`; `chunkforge models fetch` as explicit setup operation. CLI and API call same pipeline. Do not return a path supplied by the user as a server-side file read.

Example response contract (illustrative tokenizer count):
```json
{
  "schema_version": "1.0",
  "document": {"id":"doc_abc", "format":"pdf", "domain":"finance"},
  "chunks": [{"id":"ch_abc", "content":"Revenue increased.", "token_count":3, "tokenizer_id":"cl100k_base", "strategy":"structural", "parent_id":null, "source":[{"page":4,"element_path":"e12","char_start":0,"char_end":18}], "section_path":["Results"], "metadata":{}}],
  "diagnostics": {"requested_mode":"advanced", "effective_mode":"semantic", "parser":"docling", "warnings":["advanced provider unavailable"], "config_hash":"example"}
}
```
Include request ID, stage timings, parse coverage status, provider calls and fallback reason, without raw text in logs. Errors: 400 invalid multipart, 413 file/expanded size, 415 unsupported format, 422 invalid configuration/unprocessable or encrypted document, 429 service concurrency/rate limit, 503 required backend unavailable, 504 deadline, 500 sanitized unexpected error. Stable machine-readable codes. Return no false success for failed parsing. OpenAPI schema automatic, one public processing endpoint; health/readiness can be operational endpoints. Auth optional locally, required for public service.

## 13. Security and resource isolation
Treat input bytes and their extracted text as hostile. Detect archive bombs, traversal, symlinks and nesting; disable XML external entities and DTDs. Sandbox native parsers and converters with no network, least privilege, CPU/memory/deadline limits and temporary directories. No macros, JS, code execution, external embeds or URL fetch. Sanitize filenames; remove temporary files on every exit. Default cap examples: 20 MiB upload, 100 MiB expanded archive, 200 pages, 30 s request budget for lightweight mode; tune after profiling. Limit output and model memory. Rate limit per client and account, bound concurrent work, enforce authentication/TLS for external use. Protect against prompt injection by sending only data and validating constrained output. Remote providers disabled by default; do not send sensitive banking, legal or personal documents without authorization. No telemetry by default; redact secrets and text. Run dependency audit and SBOM; document vulnerability disclosure. Tests must not need real keys.

## 14. Evaluation and benchmarking
Build redistributable synthetic and public-license fixtures: simple/multi-column/scanned PDF, nested DOCX, merged Excel cells, slide groups, HTML, multilingual text, legal definitions, research tables, malformed and adversarial files. Record expected reading order, domain, source spans, table cells and annotated answer-bearing passages. Keep holdout corpus separate from tuning. Use public/synthetic inputs only for hosted evaluation. Compare fixed 512/48, recursive, structural, semantic and auto; compare parser outputs independently. Hold embedding model, retriever, corpus and top-k fixed to isolate chunking. Report retrieval Recall@k, MRR, nDCG, evidence coverage, chunk count, duplicate ratio, p50/p95 latency, peak RSS, provider calls/tokens and parse table/reading-order accuracy. Evaluate across categories rather than a single aggregate. Optional answer faithfulness scoring with human-reviewed samples. No claims of superior RAG until results support them.

Acceptance gates: 100% eligible span coverage on curated golden text fixtures, zero invalid source pointers, zero oversized chunks, deterministic Mode 1 output, no network in offline modes, successful fallback simulation, malformed inputs bounded, no secret leaks. Set performance targets after measuring reference hardware; publish actual results and known gaps. Aim to improve retrieval over recursive baseline without excessive latency or chunk count; if not, retain baseline as default.

## 15. Implementation phases and exit criteria
- Phase 0 — bootstrap: package, CI, license audit skeleton, ADRs, schemas, fixtures, strict lint/type/test commands. Exit: clean install and smoke test.
- Phase 1 — local vertical slice: UDM, TXT and Markdown parsers, fixed/recursive/structural strategies, config, registry, provenance, validator, Python SDK. Exit: golden tests and offline deterministic output.
- Phase 2 — diverse formats and API: DOCX, XLSX, PPTX, HTML, CSV, JSON, XML, PDF adapters; table strategy; parser routing/quality; FastAPI and CLI; Docker. Exit: matrix fixtures and API contract tests; no silent unsupported content.
- Phase 3 — domain and hybrid planning: research/legal/finance/technical analyzers, region partitioning, clause/code fallback and parent-child chunks. Exit: mixed financial report switches strategies correctly with full coverage.
- Phase 4 — semantic: local models, tokenizer alignment, batching/cache, semantic algorithm, comparative benchmark. Exit: offline inference and fallback tested; document resource requirements.
- Phase 5 — advanced and extended formats: local advanced inference, Groq then optional Gemini/OpenRouter adapters, mocked quota/errors and schema validation; OCR, code, email, EPUB/ODF, notebook and optional GROBID. Exit: provider failures never break permitted fallback; support matrix explicit; free-only policy enforced. Jev only after verification.
- Phase 6 — hardening and release: isolated legacy converters, optional audio/video, load tests, fuzzing, security review, SBOM, benchmark report, docs, Docker and Azure Functions recipe. Exit: release candidate meets all acceptance gates, versioned schemas and reproducible install.

Do not implement all formats at once. If a parser lacks needed attributes, first implement an adapter or structural enhancement over low-level primitives. If no suitable free decoder exists, scope a native implementation to documented formats and fixtures; otherwise explicitly mark unsupported. Do not build a full PDF binary interpreter or proprietary reverse-engineering project as a blocker.

## 16. Deployment and release
Ship core wheel plus optional extras `[api]`, `[pdf]`, `[office]`, `[semantic]`, `[ocr]`, `[advanced]`; ensure optional imports lazy. Pin dependencies with lockfile; smoke test clean environments. Build minimal CPU container with non-root user and optional separate model image/volume. Azure Functions HTTP-trigger adapter calls same engine; use lightweight mode for serverless and check current HTTP timeout, body size, memory and cold-start limits. Prefer container hosting for heavy OCR/embeddings. No claim of permanently free Azure hosting. Keep inference local or explicitly configured. Deploy on local machine first; use user-owned cloud accounts only with permission. Publish to PyPI after name availability and explicit release approval; provide installation, example curl, YAML reference, supported format matrix, security, license notices and benchmark reproducibility. CI: pytest, Ruff, mypy, build, dependency audit, secret scan, golden regression and optional offline model job. Tag releases semantically; migration docs for schema changes.

## 17. Definition of done
A fresh user can install core, process a TXT/Markdown file offline, install format extras, run one endpoint, submit YAML, obtain source-linked chunks, change modes without application changes, and recover from provider outage without spending money. Every supported format has fixture tests; unsupported features are documented. Local and hosted dependencies are separable, provenance is verified, resource limits tested, docs reproducible and license audit complete. No paid service required. Optional advanced mode is not a guarantee of greater retrieval quality. Deliver code, tests, lockfile, docs, example configs, benchmark report, deployment recipe and release checklist. Start with Phase 0 and Phase 1 only; report actual commands/results before progressing.
