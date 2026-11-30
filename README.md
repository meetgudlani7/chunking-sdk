# ChunkForge

[![checks](https://github.com/meetgudlani7/chunking-sdk/actions/workflows/ci.yml/badge.svg)](https://github.com/meetgudlani7/chunking-sdk/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![License Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)

**Source-linked document chunks through a Python SDK, CLI, or one HTTP endpoint.**

ChunkForge owns its document model, planning, chunking and validation. It runs locally
without a database, paid service or RAG framework. Optional models are installed
explicitly; processing never downloads weights. Hosted LLMs are disabled by default.

> Development release (`0.6.0.dev0`). Supported extraction fidelity and external-runtime
> limitations are explicit. See the [support matrix](docs/formats/support.md) and
> [release checklist](docs/release-checklist.md) before production use.

## Quick start

```sh
git clone https://github.com/meetgudlani7/chunking-sdk.git
cd chunking-sdk
uv sync --locked
uv run chunkforge chunk README.md --output chunks.json
```

```python
from chunkforge import Pipeline

result = Pipeline.from_yaml("configs/local.yaml").process("report.md")
for chunk in result.chunks:
    print(chunk.content, chunk.element_spans)
assert result.coverage.ratio == 1.0
```

Coverage measures the union of **extracted source spans**, not a guarantee that every
pixel/object was decoded. Parser exclusions are separate diagnostics. Use
`parser.on_partial: error` when partial extraction must fail.

## What it does

| Layer | Available capabilities |
|---|---|
| Input | TXT, Markdown, HTML, CSV/TSV, JSON/JSONL, XML, DOCX, XLSX, PPTX, digital PDF |
| Extended | Source code, notebooks, EML, EPUB, ODF, RTF, verbatim LaTeX |
| Optional native | Image/PDF OCR; sandboxed legacy Office conversion and timestamped audio transcription |
| Strategies | Fixed, recursive, structural, table, record, code, clause, semantic; optional parents |
| Intelligence | Deterministic rules, local ONNX embeddings, constrained advanced advice |
| Integrity | Stable IDs, native source locations, generated-context ranges, full extracted-span coverage |
| Service | Multipart API, authentication, rate/concurrency caps, bounded sandbox workers, sanitized errors |

No claim of universal extraction or superior retrieval. Nested/layout fidelity varies
by adapter. The small synthetic benchmark did not show a retrieval advantage for
semantic mode, so recursive remains the default.

## API and optional dependencies

```sh
uv sync --locked --extra api --extra office --extra pdf
uv run --extra api --extra office --extra pdf chunkforge serve
curl -F 'file=@README.md' -F 'preset=local' http://127.0.0.1:8000/chunk
```

OpenAPI: `http://127.0.0.1:8000/docs`. The API uses native sandbox workers by default:
`sandbox-exec` on macOS, `bubblewrap` with enabled user namespaces on Linux. Public
binding requires `CHUNKFORGE_API_TOKEN`; use TLS at your reverse proxy.

| Extra | Purpose |
|---|---|
| `api` | FastAPI, Uvicorn, multipart parsing |
| `office` | Office low-level decoders |
| `pdf` | pypdf, pdfplumber and PDF rendering |
| `semantic` | ONNX Runtime, local tokenizers, explicit model setup |
| `ocr` | Pillow; install Tesseract/language data separately |
| `extended` | RTF decoder |
| `advanced` | Marker extra; HTTP transport uses the standard library |
| `azure` | Azure Functions adapter dependency |

## Change behavior with YAML

```yaml
version: 1
planning:
  default: recursive
  rules:
    - when: {element_type: table}
      use: table
    - when: {element_type: code}
      use: code
    - when: {domain: legal}
      use: clause
chunking:
  tokenizer: unicode_codepoint_v1
  max_tokens: 512
  target_tokens: 384
  min_tokens: 80
  overlap_tokens: 48
```

`unicode_codepoint_v1` is an exact custom unit, **not** a model-token approximation.
For model alignment use `hf_local` with an explicitly installed tokenizer.json.
Unknown keys, unsafe YAML, incompatible settings and unavailable backends fail clearly.
See [configuration](docs/config/reference.md) and the `configs/` presets.

## Local semantic mode

```sh
uv sync --locked --extra semantic
uv run --extra semantic chunkforge models fetch models/bge-small-en-v1.5
uv run --extra semantic chunkforge chunk README.md --config configs/semantic.yaml
```

Setup records a resolved revision and SHA-256 hashes. Inference verifies those assets,
disables truncation, batches locally and uses bounded in-memory caching. Missing models
fall back only according to policy, with requested/effective modes reported.

Advanced providers offer **advice only**. They cannot rewrite source text or bypass
hard bounds. See [provider policy](docs/providers/advanced.md) for approval, privacy,
free-only routing, account budgets and fallback behavior. Never commit or paste keys.

## Development and project map

```sh
uv sync --locked --all-extras
uv run --all-extras pytest
uv run --all-extras ruff check .
uv run --all-extras mypy src
uv run --all-extras mkdocs build --strict
uv build
```

```text
src/chunkforge/
  core/          # Universal Document Model, source/chunk contracts, tokenizers
  parsers/       # Detection, native adapters, optional native/service backends
  domains/       # Deterministic evidence and abstention
  intelligence/  # Local embeddings, structured advice, account budgets
  planning/      # Ordered rules and non-overlapping regions
  strategies/    # Our source-span chunking algorithms
  validation/    # Provenance, union coverage, bounds and bounded repair
  security/      # Native sandbox workers and trusted provider broker
  pipeline/      # Shared orchestration
  api/           # Optional HTTP transport
```

- [Architecture](docs/architecture/design.md) · [SDK/API reference](docs/api/reference.md)
- [Support matrix](docs/formats/support.md) · [Security](SECURITY.md)
- [Dependency inventory](docs/dependencies.md) · [SBOM](docs/sbom.json)
- [Benchmarks](benchmarks/README.md) · [Deployment](docs/deploy/local.md)
- [Tasks](TASKS.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

Development proceeds through feature branches and phase PRs. The authoritative design
is [CHUNKFORGE_MASTER_PLAN.md](CHUNKFORGE_MASTER_PLAN.md); implementation decisions and
actual validation results are recorded in `docs/adr/` and the phase reports.
