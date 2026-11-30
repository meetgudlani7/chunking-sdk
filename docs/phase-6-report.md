# Phase 6 implementation report

Date: 2026-11-30. Development version: 0.6.0.dev0.

## Decisions and implementation

The API defaults to native isolated workers with bounded process-tree memory and
runtime. A parent broker holds provider credentials and enforces account budgets.
Legacy conversion and media transcription require native isolation and explicit
configuration; they never download models. Azure's lightweight recipe uses an
explicitly weaker process-only mode and a restricted format list.

Added bounded provenance-preserving repair, PDF fallback diagnostics, parser policy
ceilings, API rate/concurrency limits, fuzz tests, schemas, SBOM and secret-pattern
checks. Optional dependencies remain separate; no paid service is mandatory.

## Actual verification

- Python 3.14.7 and 3.11.9: 142 tests passed on each, including real CPU
  transcription. The separately gated legacy test was added afterward.
- Clean Python 3.11 core-only wheel installation processed text with full coverage.
- Wheel/sdist and strict MkDocs builds passed.
- Ruff checks and formatting passed; strict mypy passed for 80 source files.
- Native macOS tests verify network/file restrictions, memory/deadline handling,
  and parent-only provider credentials.
- Real local BGE inference and PNG/PDF Tesseract OCR pass in the local suite.
- pip-audit: no known vulnerabilities in the resolved environment; the unpublished
  editable project is skipped. CycloneDX output is retained in `docs/sbom.json`.
- Earlier coverage measurement: 83% statements over 133 tests; subprocess worker
  execution is not included in that coverage measurement.

A short native-sandbox load experiment used 4 clients, 2 worker slots and 20
requests: 2 completed with full coverage and 18 received the expected 429. A request
after saturation succeeded. The report includes all-response latency, so it must
not be interpreted as successful-request throughput. Results are in
`benchmarks/results/load-local.json`; rerun `uv run --all-extras python benchmarks/load.py`.

Hosted CI exposed Linux-only type and interpreter mount errors, fixed in follow-up
commits. Both Python 3.11 and 3.14 Linux jobs now pass, including native sandbox
tests. Run: https://github.com/meetgudlani7/chunking-sdk/actions/runs/46356320573 .
CI omits local model weights, so its real embedding/tokenizer tests skip explicitly.

## Limitations and remaining work

The Docker recipe and LibreOffice require separate native verification. Real
FFmpeg/whisper.cpp CPU transcription passed in a network-disabled macOS sandbox.
GROBID and local llama.cpp have mocked contracts; real service inference remains pending. A real macOS
LibreOffice conversion attempt failed under the sandbox (converter exit 1); no
filesystem or network restrictions were relaxed to conceal that failure.
Multilingual E5 is configured but has not been evaluated locally. The four-query
synthetic benchmark shows no retrieval advantage over recursive chunking; recursive
remains the default. It does not establish production retrieval accuracy, parser
reading-order accuracy or sustained-load capacity.

Native/model redistribution review remains necessary per target platform. Azure
has not been deployed. This is a development snapshot; see the release checklist.
