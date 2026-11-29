# Phase 2 report

Implemented structured-text, DOCX, XLSX, PPTX, HTML and PDF adapters; safe archive
inspection; typed table/cell extraction and row chunking; generated-header accounting;
native locators in chunks; optional FastAPI endpoint and shared CLI; Docker recipe.

Actual checks: 88 tests passed on Python 3.14.7; Ruff and strict mypy passed (46 source
files). Tests exercise both PDF backends, synthesized Office documents, record syntax,
HTML exclusions, table headers, multipart/auth/limits, unsafe XML and ZIP traversal.
One third-party Starlette/httpx test-client deprecation warning remains.
Docker runtime validation is pending the deployment/hardening phase.

Limits: PDF text only, no geometric table recovery or OCR yet; XML remains raw syntax;
DOCX vertical merges and nested tables are reported as flattened; unextracted media
are explicit exclusions. Formula source and cached spreadsheet values are separate.
No replacement of source by LLM output. No hosted calls in these tests.

GitHub CLI authentication is invalid (HTTP 401). Git pushes succeed; the feature
branch is published, but remote PR creation is blocked until CLI authentication is
restored. No PR or hosted CI success is claimed. Later phases use stacked feature
branches, leaving master unchanged until reviewed integration is possible.
