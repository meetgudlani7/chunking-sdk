# Support matrix — Phase 1

| Format | Extraction | Structure | Provenance | Limitations |
|---|---|---|---|---|
| TXT | UTF-8 or BOM-marked UTF-16, strict | Paragraphs | Decoded character spans | Other encodings and binary controls rejected |
| Markdown | Same, raw syntax preserved | CommonMark top-level blocks and heading tree | Decoded character spans | Nested list/quote internals and tables opaque; no rendering |
| Other formats | Unsupported error | None | None | Phases 2–6 |

Known binary signatures override misleading text extensions. Unknown extensions
are rejected. Extensionless valid text is TXT. TXT/Markdown cannot be reliably
distinguished by magic bytes; supported extensions choose their interpretation.
No OCR, page coordinates, domain classification, semantic embeddings, generated
headers or parent retrieval chunks are claimed. Markdown HTML remains inert text.
