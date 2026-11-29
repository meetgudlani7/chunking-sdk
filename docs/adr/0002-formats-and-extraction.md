# ADR 0002: extracted text and format fidelity

Status: accepted. Phase 2, 2026-11-29.

Binary/container formats use canonical extracted text as their coverage space. Each
text element retains its native page, slide, sheet, cell or package/DOM path alongside
canonical character offsets. Separators inserted when representing cells/paragraphs
are part of this declared representation. Coverage of extracted text is distinct from
parser completeness; exclusions are reported and `parser.on_partial: error` rejects them.

DOCX uses safe OOXML traversal to include tracked text, field instructions, headers,
footers and notes absent from top-level paragraph collections. XLSX and PPTX use
optional established decoders. PDF backends are explicitly selectable pypdf and
pdfplumber. Docling is a candidate, not enabled without audited local model assets.
No decoder is allowed to evaluate formulas, execute scripts or fetch external URLs.

JSON/JSONL and XML retain source syntax; top-level JSON array records have pointers.
XML tree details, sophisticated PDF reading order and nested/vertical DOCX table
semantics are fidelity limits, not silently claimed capabilities. Table chunks repeat
known headers as generated context, counted separately from source coverage.

Parser-process isolation is planned for Phase 6 before public deployment. Current API
limits input/output, authentication and concurrency but is not yet a parser sandbox.
