# ChunkForge implementation tracker

Authoritative specification: CHUNKFORGE_MASTER_PLAN.md (read completely).
User authorized continuation through all phases with incremental feature branches.

## Implemented

- [x] Phase 0: package, lockfile, license, schemas, CI and clean-install smoke.
- [x] Phase 1: UDM, parser/chunker contracts, text/Markdown, YAML, SDK, validation.
- [x] Phase 2: structured/Office/PDF parsers, table strategy, API and CLI.
- [x] Phase 3: domain evidence, regional planning, clause/code and hierarchy.
- [x] Phase 4: local ONNX semantics, bounded tokenization, caching and benchmark.
- [x] Phase 5: constrained advanced providers, fallback, OCR and extended formats.
- [x] Phase 6 implementation: isolated workers, parent broker, converter/media
  adapters, rate/concurrency limits, bounded repair, fuzzing, deployment recipes,
  SBOM and release documentation.
- [x] Incremental commits and feature branches; stacked PRs #1–#3 created.

## Verification history

Phase 0/1: 70 tests on Python 3.11 and 3.14; Phase 2: 88; Phase 3: 94;
Phase 4: 100 including real offline BGE; Phase 5: 124 including real PNG/PDF OCR.
Phase 6: 145 passed and 1 explicit skip on each of Python 3.11 and 3.14.
Linux CI separately passes native conversion and container SDK/HTTP smoke checks. See phase reports for scope.
Ruff and strict mypy pass. Final cross-version/check results are being recorded.

## Pending release gates

- [x] Local Python matrix, clean-wheel smoke, schema/build/docs checks.
- [x] Push Phase 6 and inspect hosted Linux CI; stacked draft PRs #1–#5 exist.
- [ ] Review/merge the feature stack; no package release or tag created.
- [x] Linux container build and restricted non-root core smoke.
- [x] Authenticated lightweight container API smoke under restricted Docker settings.
- [x] Real isolated CPU media transcription and timestamp validation.
- [x] Real isolated Linux legacy conversion; macOS attempt failed.
- [ ] Real local llama.cpp/GROBID and multilingual E5 evaluation.
- [ ] Broader held-out retrieval, parser fidelity and sustained-load benchmarks.
- [ ] Target-specific native/model redistribution audit.
- [ ] Explicit release approval, package name check, tag and PyPI publication.

## Blocked external checks

No local Docker daemon; container verification runs in hosted Linux CI. Cloud deployment and package
publication are intentionally not performed without explicit release authorization.
Core SDK/API functionality is implemented; release readiness is not yet claimed.
