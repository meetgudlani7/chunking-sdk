# Add domain evidence, region policies and hierarchical chunking

Different parts of one document can now use different strategies through ordered YAML
rules. Clause/code boundaries and optional parent chunks preserve the same source model.

Validation: 94 tests, strict mypy and Ruff passed. Base: feat/phase-2-formats-api.
See docs/phase-3-report.md for heuristic-domain and language-support limitations.
