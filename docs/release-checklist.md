# Release checklist

This is a development snapshot, not a published release candidate.

- [x] Core and optional package architecture, immutable configuration and schemas.
- [x] Source-linked extraction, regional strategies, coverage and bounded repair.
- [x] Local semantic inference and mocked advanced-provider failure contracts.
- [x] Native macOS isolation, malicious-input tests and worker resource limits.
- [x] Versioned lockfile, API documentation and deployment recipes.
- [x] Cross-version local tests, clean-wheel smoke, schema/build/docs checks.
- [x] Verify Linux bubblewrap in hosted CI and inspect both Python matrix jobs.
- [x] Linux container build, restricted non-root SDK smoke and authenticated HTTP request.
- [x] Real isolated CPU whisper.cpp transcription with timestamped source spans.
- [x] Real Linux sandbox LibreOffice DOC conversion; macOS remains unsupported in validation.
- [ ] Evaluate multilingual E5 and local llama.cpp inference with licensed assets.
- [ ] Audit redistribution notices for each target native binary/model build.
- [ ] Expand synthetic retrieval evaluation and annotate parser fidelity metrics.
- [ ] Review package-name availability, versioning and schema migration policy.
- [ ] Obtain explicit release approval before PyPI publishing or cloud deployment.

Azure deployment and provider free-tier account eligibility are operator checks;
no cloud deployment or paid service is required for local operation.
