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
