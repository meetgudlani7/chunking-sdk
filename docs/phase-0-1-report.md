# Phase 0 and 1 implementation report

Date: 2026-11-29. Authoritative input: CHUNKFORGE_MASTER_PLAN.md, read completely;
there was no file named MASTER_PLAN.md. No specification content was modified.

## Delivered

An isolated repository (the parent Desktop directory also had Git metadata),
installable Python SDK, pinned uv dependencies, Apache-2.0 license and notices,
Pydantic UDM and JSON Schemas, parser/chunker protocols and injected registries,
TXT/CommonMark adapters, fixed/recursive/structural chunkers, safe bounded immutable
YAML configuration, source-span coverage validation, diagnostics and documentation.

No mandatory paid dependencies or runtime downloads. Core dependencies are limited
to Pydantic, PyYAML and markdown-it-py and their transitive runtime dependencies.
Document IDs exclude filename/metadata; chunks use deterministic source-based IDs.
Request IDs and stage timings intentionally vary. All decoded source characters,
including whitespace, markup and link definitions, remain eligible for coverage.

## Actual verification

Local macOS ARM64 results, not claims about an unexecuted remote CI run:

| Check | Actual result |
|---|---|
| uv sync --locked | Successful |
| uv run pytest (Python 3.14.7) | 70 passed in 0.45 s |
| Isolated uv sync --locked --python 3.11, then pytest | 70 passed in 2.12 s on Python 3.11.9 |
| uv run ruff check . | Passed |
| uv run ruff format --check . | 47 files already formatted |
| uv run mypy src | Passed, 30 source files, strict mode |
| uv build | sdist and wheel built |
| uv run mkdocs build --strict | Passed |
| Schema export | Document, Config and Result schemas generated |
| Clean Python 3.11 wheel environment | Core-only locked dependencies installed; offline smoke passed |
| uv run pip-audit | No known vulnerabilities; unpublished local project skipped |

The first test run exposed bool/integer version coercion (62 pass, 1 fail); fixed
with an explicit integer-version validator. Later additions tested CR/CRLF offsets,
source tampering/cycles, output amplification limits and a synthetic Markdown golden.
The property test generates 80 Unicode/size examples and runs all three strategies
per example. Golden/integration assertions check complete eligible coverage, bounded
sizes, reconstructable provenance and deterministic document/chunk output. Socket
entry points are patched to fail in offline tests. No line-coverage percentage or
retrieval-quality claim is made.

Clean-wheel verification used `uv export --locked --no-dev --no-emit-project`,
`uv pip install --require-hashes` in a fresh Python 3.11 venv, installed the wheel
with `--no-deps`, and invoked Python `-I` outside the repository with sockets disabled.
CI is configured for Python 3.11/3.14 on Linux; that hosted run has not executed here.

## Decisions and limitations

- Exact unicode_codepoint_v1 token units, not cl100k_base or model-token estimates.
  Other tokenizer IDs fail explicitly. Unicode codepoints are preserved, but a
  grapheme cluster may span chunks. See ADR 0001.
- Only strict UTF-8 and BOM-marked UTF-16. UTF-16 BOM is encoding metadata; decoded
  characters are the coverage denominator. Other encodings fail without replacement.
- CommonMark top-level blocks and heading hierarchy; nested lists/quotes and tables
  remain raw opaque blocks. No rendering, OCR, domain enrichment or semantic mode.
- Strict versioned config subset; unsupported master-spec fields are rejected.
  Server/request policy merging and rule precedence are later-phase work.
- Configured size/count caps exist; the in-process SDK has no OS sandbox, enforced
  runtime deadline or RSS cap. Large-input performance is not benchmarked.
- No automatic validator repair; incorrect outputs fail instead of returning success.
  No fallback backend exists for these two parsers. Fallback simulation belongs to
  the phases that introduce alternative backends/providers.
- No generated heading context, parent chunks or retrieval benchmarks yet.
- Dependency license evidence and inventory exist. Full cross-platform native/vendor
  audit, complete SBOM and automated secret scanning remain release-hardening work.

## Next phase, not started

Phase 2: diverse document formats and parser-quality routing, table strategy,
FastAPI and CLI, API security/contract tests, Docker and per-format licensed fixtures.
Later phases add domain/region policies, semantics, providers, isolation and release
benchmarks. The implementation stops at the requested Phase 0/1 boundary.
