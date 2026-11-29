# Add structured formats, table provenance and the shared API/CLI

ChunkForge can now process HTML, CSV/TSV, JSON/JSONL, XML, DOCX, XLSX, PPTX and digital
PDFs through the same source-preserving SDK. The API and CLI call that engine; tables
retain cell references and repeated headers are marked as generated context.

Validation: 88 passing tests, Ruff and strict mypy. Office/PDF fixtures are synthetic.
See phase-2-report.md for extraction limitations and remaining isolation work.
