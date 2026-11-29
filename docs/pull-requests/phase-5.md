# Add constrained advanced advice and extended-format adapters

Advanced providers now return schema-validated advice without rewriting source. Remote
calls require explicit server approval and budgets; invalid/quota responses degrade
transparently. Extended adapters add MIME/notebooks/EPUB/ODF/source formats and opt-in OCR.

Validation: 124 tests including real PNG/PDF OCR, offline BGE and mocked provider failures.
Base: feat/phase-4-local-semantics. See docs/phase-5-report.md for live-service and fidelity limits.
