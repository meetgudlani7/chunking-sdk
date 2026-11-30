# Format support and fidelity

Coverage refers to extracted canonical text. Parse exclusions and degraded fidelity
are reported separately; 100% chunk coverage does not prove perfect extraction.
All supported families have synthetic fixture or adapter contract tests.

| Format | Extraction and provenance | Limits / verification |
|---|---|---|
| TXT, Markdown | Strict UTF decoding, raw syntax, character spans, heading tree | Nested Markdown syntax remains opaque; no rendering |
| CSV, TSV | Cells, quoted rows and row references | Headers are not guessed |
| JSON, JSONL | Verbatim records and JSON pointers | Nested objects remain within records |
| XML | Safe validation, verbatim syntax | Detailed tree enrichment pending |
| HTML | Text, heading tree, DOM paths, table spans | Scripts/styles/images explicitly excluded; no remote resources |
| DOCX | Ordered paragraphs/tables, styles/lists, headers/notes | No invented pages; nested/vertical tables degrade explicitly; package relationships retained as inert metadata |
| XLSX | Sheets/cell ranges, merges, formula text and cached values | No formula evaluation; embedded objects excluded |
| PPTX | Slides, grouped shapes, tables, notes | Non-text shapes excluded |
| Digital PDF | pypdf/pdfplumber pages, text and declared coordinates | Layout/table fidelity not guaranteed; backend fallback explicit |
| Scans/images | Tesseract boxes/confidence; PDF rendering via PDFium | Optional local binaries; real PNG and PDF tests |
| Python/other code | Verbatim code, Python AST or line boundaries | No code execution; Tree-sitter not integrated |
| Notebook | Cell source and textual outputs | No execution; rich binary outputs excluded |
| EML | Headers and text MIME alternatives | Attachments excluded; MSG unsupported |
| EPUB | Spine/chapter text and supplemental HTML | No DRM or remote resources |
| ODT/ODS/ODP | Safe ZIP/XML text and basic tables | Limited style/geometry fidelity |
| RTF, LaTeX | striprtf text / verbatim TeX | No macro/include execution; rich RTF objects excluded |
| Scientific PDF | Optional local GROBID TEI adapter | Mocked service contract; real service verification pending; SDK only |
| Legacy DOC/XLS/PPT | Isolated LibreOffice conversion with original identity | Opt-in; contract tested; real Linux sandbox conversion passed; macOS sandbox smoke failed |
| Audio/video | Local FFmpeg + whisper.cpp timestamped transcript | Opt-in, licensed local weights required; real CPU transcription tested on macOS; visual/non-speech content excluded |

Unsupported or encrypted inputs return an explicit error. Docling, PaddleOCR,
Unstructured, MSG and Jev are not advertised as integrated. Native conversion and
transcription require OS sandbox execution; process-only mode cannot enable them.

Optional dependencies are installed via `office`, `pdf`, `ocr`, `extended` and
`semantic` extras. OCR, converters and transcription also need native tools.
