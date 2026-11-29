# Support matrix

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

## Phase 2 additions

| Format | Support | Known limits |
|---|---|---|
| CSV/TSV | Quoted records, table cells, row paths | Headers unknown unless provided by a richer format |
| JSON/JSONL | Verbatim syntax, top-level array/line record pointers | Nested objects stay within their record |
| XML | Safe validation and verbatim syntax | Detailed tree enrichment pending |
| HTML | Text, heading tags, DOM paths, simple table cells/spans | Scripts/styles explicitly excluded; no rendering |
| DOCX | Ordered OOXML text/tables, headers/notes, styles | Nested/vertical table fidelity reported; no invented pages |
| XLSX | Sheets/cells/merges/formulas/cached values | Embedded objects explicitly excluded |
| PPTX | Slides, nested groups, text/tables, speaker notes | Non-text shapes explicitly excluded |
| PDF | pypdf or pdfplumber text, pages and coordinate conventions | No OCR or layout/table-fidelity guarantee |

Install `chunkforge[office,pdf,api]` for the optional dependencies.
