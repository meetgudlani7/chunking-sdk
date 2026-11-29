# Phase 5 report

Implemented advice-only Groq/Gemini/OpenRouter/loopback llama.cpp transport, strict
output/ID validation, explicit remote/free-tier approval, daily account reservations,
Retry-After/circuit behavior, confidence gating and transparent fallback. Hosted
providers remain disabled in checked-in configs; no secrets are stored.

Added source code, notebook, EML, EPUB, ODF and RTF adapters; LaTeX remains verbatim,
without macro/include execution. Attachments and non-text objects have explicit
exclusions. Added image/PDF Tesseract OCR with pixel boxes/confidence and local GROBID
TEI adapter. Neither OCR nor local services are enabled without configuration.

Actual results: 124 tests passed on Python 3.14.7, strict mypy (71 source files), Ruff.
Real Tesseract 5.5.5 exercised synthetic PNG and rendered PDF text. The first PDF OCR
test found a PdfPage lifecycle error; fixed using explicit closing and reran successfully.
Tesseract/English data were installed explicitly with Homebrew, which also upgraded
its native dependencies. No language data is downloaded by document processing.
Provider and GROBID tests are transport/response contracts with mocks; no live GROBID
or llama.cpp server was available. Real BGE tests continue to pass offline.

Limits: English OCR only; OCR is not guaranteed accurate. EML attachments are excluded,
MSG unsupported. ODF style/merge/slide geometry is not reconstructed; RTF embedded
objects excluded. Source-code grammars beyond Python use line fallback. EPUB supplemental
HTML follows spine content. Jev remains unsupported pending verification. Domain
scores and semantic thresholds remain heuristic. See support matrix and provider docs.
