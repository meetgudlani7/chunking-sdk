# Dependency inventory and audit

Resolved releases are pinned with hashes in uv.lock. Installed distribution metadata
and license-file hashes are recorded in dependency-inventory.json; regenerate via
`uv run python scripts/dependency_inventory.py` after changing the lock/environment.

Core license evidence was inspected from installed distribution license files:

| Distribution | Locked version | License |
|---|---|---|
| pydantic | 2.14.4 | MIT |
| pydantic-core | 2.50.5 | MIT |
| annotated-types | 0.8.0 | MIT |
| typing-inspection | 0.4.5 | MIT |
| typing-extensions | 4.16.0 | PSF-2.0 with historical Python notices |
| PyYAML | 6.0.4 | MIT |
| markdown-it-py | 4.3.0 | MIT, including upstream markdown-it notice |
| mdurl | 0.1.2 | MIT |

Copies of these notices are in licenses/. Dependencies are not vendored; retain their
notices if redistributing dependency artifacts. No models, paid services or RAG
frameworks are dependencies. Python itself and the uv build/runtime tooling are
separate installed tools, not bundled in the wheel.

Development tools are separately grouped. Their transitive inventory includes
MPL-2.0 (Hypothesis, certifi, pathspec) as well as permissive licenses; these are not
core runtime dependencies. mergedeep metadata says UNKNOWN; its actual license file
is MIT and is retained as evidence. An exhaustive wheel/native-code/vendor audit
across all platforms remains a release-hardening task; this inventory is not a claim
of legal review or a complete third-party SBOM. Hatchling is isolated build tooling.

`uv run pip-audit` checked the installed environment with no known vulnerabilities
on this run (2026-11-29). Audit skips the unpublished local ChunkForge distribution.
Audits use network access during development; document processing does not.

## Phase 6 inventory update (2026-11-30)

The historical table above covers the original vertical slice. The current
machine-readable inventory and uv.lock are authoritative for resolved versions,
including optional dependencies and development tools. CycloneDX audit output is
in `sbom.json`; the current audit found no known vulnerabilities.

Runtime additions include Beautiful Soup (MIT), defusedxml (PSF), NumPy (BSD),
psutil (BSD), Typer (MIT), FastAPI (MIT), Uvicorn (BSD), python-multipart (Apache-2.0),
openpyxl/python-docx/python-pptx (MIT), pypdf (BSD), pdfplumber (MIT), Pillow
(MIT-CMU), striprtf (BSD), ONNX Runtime (MIT), tokenizers (Apache-2.0), Hugging Face
Hub (Apache-2.0), and optional Azure Functions (MIT). Consult installed license
files and the inventory for transitive notices; not all native wheel components
share the top-level package license.

Local BGE model revision and weight hashes are recorded in the explicit download
manifest; weights are not shipped in this repository. Model and tokenizer licenses
must be checked individually. E5 and whisper.cpp weights are optional setup assets.
Tesseract/PDFium, LibreOffice, FFmpeg and whisper.cpp are separate native tools;
FFmpeg licensing depends on build flags, and LibreOffice includes copyleft code.
They are not bundled in the wheel. Target-specific redistribution audit is still
a release gate; this development inventory is not a legal certification.

For the real CPU transcription check, setup explicitly downloaded
`ggerganov/whisper.cpp` revision `5359861c739e955e79d9a303bcbc70fb988958b1`,
`ggml-tiny.en.bin`, SHA-256
`921e4cf8686fdd993dcd081a5da5b6c365bfde1162e72b08d75ac75289920b1f`.
The [upstream model card](https://huggingface.co/ggerganov/whisper.cpp) declares MIT;
the upstream SHA-1 was verified before inference. The ignored local model directory
contains the setup manifest. No weights are committed or downloaded during parsing.

Linux native isolation uses separately installed bubblewrap (LGPL-2.0-or-later);
it is not bundled in the Python wheel. The Linux integration job installs the
distribution LibreOffice package for synthetic conversion tests.
