# Security policy

The default API uses native sandbox workers: macOS sandbox-exec or Linux bubblewrap
with working user namespaces. Missing isolation fails explicitly. Direct SDK calls are
trusted/in-process; use `process_isolated` or CLI `--isolated` for hostile inputs.

Workers receive bounded input, a minimal environment and local approved asset paths.
Native profiles block network access and writes outside request scratch space; reads
are limited to runtime/system/package/assets and scratch paths. Deadlines kill the
process group; RSS is sampled over descendants and Linux adds an address-space cap.
Temporary files are removed on success/failure. Memory sampling may briefly overshoot.
This is defense in depth, not a claim of resistance to every kernel/native-code exploit.

Provider keys stay in the parent broker. Workers use bounded JSON messages, never pickle.
The broker allows only the configured endpoint/model, response cap and document/account
budget. Hosted calls require explicit operator approval and free-tier confirmation.
No telemetry, raw-source logging, arbitrary URLs, script/macro execution or implicit
model downloads. Local GROBID requires explicitly trusted SDK execution.

Archive member/expanded-size/ratio checks precede decoding. XML DTD/entities are disabled.
Office formulas remain data. Email attachments and unhandled media are explicit exclusions.
Native converters require sandbox execution. Unsupported/encrypted inputs fail clearly.
Returned Markdown/HTML is still untrusted content: escape it before rendering.

Public CLI binding requires CHUNKFORGE_API_TOKEN; use TLS and authenticated edge limits.
Request config cannot enable providers, native tools, arbitrary model paths or broaden
format policy. Per-client/concurrency limits and account ledgers are single-instance;
scale-out needs shared enforcement. Do not expose inprocess/process-only mode as a
replacement for native sandboxing on arbitrary binary uploads. The Azure recipe limits
itself to lightweight text formats and explicitly has weaker process-only isolation.

No secrets belong in source control. Credential-pattern CI and dependency auditing are
best-effort gates, not exhaustive secret detection or legal/security review. Report
vulnerabilities privately using GitHub private vulnerability reporting when available,
or contact the repository owner privately. Do not post sensitive documents/keys in issues.

The default Docker HTTP recipe is a restricted text-format service using bounded
process isolation inside the container. Request YAML cannot enable native parsers.
Use the host-native sandbox service for Office/PDF/OCR/conversion/media workloads.
