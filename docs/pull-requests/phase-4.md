# Add offline semantic chunking and model-tokenizer alignment

Semantic mode now uses explicitly installed ONNX weights, splits oversized model
inputs without truncation and falls back transparently when permitted. Runtime never
downloads assets. The synthetic benchmark does not show a retrieval gain, so recursive
remains the default.

Validation: 100 tests including actual offline BGE inference; strict mypy and Ruff.
Base: feat/phase-3-regional-planning. See docs/phase-4-report.md.
