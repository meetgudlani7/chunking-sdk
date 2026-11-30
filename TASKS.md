# Implementation tracker

Authoritative specification: CHUNKFORGE_MASTER_PLAN.md (read in full).

## Phase 0 plan
- [x] Initialize isolated repository, package and reproducible uv install.
- [x] Add license, dependency inventory, ADRs, CI and strict checks.
- [x] Add schema export and synthetic fixtures; verify clean install.

## Phase 1 plan
- [x] Implement validated UDM with stable identity and explicit source spans.
- [x] Implement injected parser/strategy registries and TXT/Markdown parsers.
- [x] Implement fixed, recursive and section-bounded structural strategies.
- [x] Implement bounded, immutable YAML configuration and effective hash.
- [x] Implement SDK and coverage/provenance/size validation.
- [x] Execute unit, property, golden, integration and offline checks.
- [x] Document actual results, decisions and limitations before next phase.

## Pending, intentionally outside this iteration
- Phases 2–6: other formats, API/CLI, domain analysis, hybrid planning, semantic and
  advanced modes, deployment, retrieval benchmarks and release hardening.
- Optional backend/model license audits before enabling each dependency.

## Blocked
- None for the delivered Phase 0/1 scope.

## Exit results
- 70 tests passed on Python 3.11.9 and 3.14.7.
- Ruff check/format, strict mypy, wheel/sdist build and strict MkDocs build passed.
- Clean core-only wheel installation and offline smoke passed.
- pip-audit reported no known vulnerabilities; local unpublished project skipped.
- Hosted CI is configured but has not run here.
- Decisions and remaining limitations: [phase report](docs/phase-0-1-report.md).
- Phase 2 has not started.

## Full-project continuation (authorized 2026-11-29)
- [x] Phase 2: structured/office/PDF formats, table chunking, API/CLI, Docker, contract tests.
- [x] Phase 3: domain evidence, ordered regional rules, clause/code and hierarchy.
- [x] Phase 4: local embedding interfaces, offline semantic splitting, cache and benchmarks.
- [x] Phase 5: opt-in advanced providers, bounded budgets/fallback, extended formats and OCR.
- [ ] Phase 6: process isolation, deployment recipes, SBOM/audits, fuzz/load tests, release report.
- [ ] Push incremental verified commits to the user-provided GitHub repository.

### Phase 2 plan
Inspect existing interfaces; extend source locations to retain container-native locators
alongside extracted-text offsets. Add safe format detection/archive limits, native adapters,
PDF routing, table row boundaries, API/CLI using the same engine, and synthetic fixtures.
Test format fidelity, coverage, malformed inputs, request policy and optional dependency errors.

Phase 2 verification: 88 tests passed; Ruff and strict mypy passed. See docs/phase-2-report.md.
PR creation blocked by expired GitHub CLI authentication; Git pushes work.

### Phase 3 plan
Partition all text-owning elements into ordered regions using structural boundaries;
add deterministic domain evidence, allowlisted first-match rules, clause/code splitting,
and optional bounded parent chunks. Verify mixed finance/legal/code/table documents.

Phase 3 verification: 94 passing tests, strict mypy (54 source files), Ruff passed.
### Phase 4 plan
Add local-only embedding provider protocol and ONNX adapter, bounded sentence inputs,
revision/content cache, robust adjacent-cosine semantic splitting and explicit fallback.
Use deterministic fake vectors for algorithm tests; separately verify a local model if
weights and runtime can be installed. Add reproducible synthetic comparative benchmarks.

Phase 4 verification: 100 tests passed, including actual local ONNX inference; benchmark
results stored. See docs/phase-4-report.md. No retrieval improvement claim.
### Phase 5 plan
Add constrained advice-only advanced providers with explicit server approval, account
budgets, schema/ID validation and simulated failure fallback. Add code/email/notebook,
EPUB/ODF/RTF/LaTeX and OCR adapters with safe defaults and explicit exclusions.

Phase 5 verification: 124 tests passed; real PNG/PDF OCR, offline BGE, mocked provider/GROBID
contracts. GitHub API access restored through the existing credential helper; PRs #1–#3 created.
### Phase 6 plan
Add bounded worker-process execution and native network/file isolation where available;
keep hosted transport behind a trusted parent broker. Add isolated legacy/media adapters,
CI/SBOM/secret checks, load/fuzz cases, polished docs, Azure recipe and release checklist.
Verify Linux/container capabilities when available; record unavailable runtime checks explicitly.
