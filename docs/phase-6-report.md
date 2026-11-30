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

- Python 3.14.7: 140 tests passed before the additional concurrency regression.
- Ruff checks and formatting passed; strict mypy passed for 80 source files.
- Native macOS tests verify network/file restrictions, memory/deadline handling,
  and parent-only provider credentials.
- Real local BGE inference and PNG/PDF Tesseract OCR pass in the local suite.
- pip-audit: no known vulnerabilities in the resolved environment; the unpublished
  editable project is skipped. CycloneDX output is retained in `docs/sbom.json`.
- Earlier coverage measurement: 83% statements over 133 tests; subprocess worker
  execution is not included in that coverage measurement.

Additional cross-version, build and hosted CI results will be recorded after they
finish. No unexecuted check is represented as passing.

## Limitations and remaining work

Linux isolation and the Docker recipe require runtime verification. LibreOffice,
FFmpeg/whisper.cpp, GROBID and local llama.cpp integrations have contract tests;
real conversion/transcription/service inference verification remains pending.
Multilingual E5 is configured but has not been evaluated locally. The four-query
synthetic benchmark shows no retrieval advantage over recursive chunking; recursive
remains the default. It does not establish production retrieval accuracy, parser
reading-order accuracy or sustained-load capacity.

Native/model redistribution review remains necessary per target platform. Azure
has not been deployed. This is a development snapshot; see the release checklist.
