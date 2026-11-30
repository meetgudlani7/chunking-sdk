# Configuration version 1

Pydantic models and [exported schema](../schemas/config-1.0.json) are the exact reference.
Configuration is frozen; YAML keys are unique strings, unknown keys fail, aliases are
disabled, nesting is capped at 16 levels and input at 64 KiB. No expressions/imports.

| Section | Controls |
|---|---|
| parser | Explicit backend names, PDF fallback, strict partial-extraction policy, native-tool enables, server format allowlist |
| intelligence | rule/semantic/advanced, local assets, batching/cache, thresholds, explicit fallback and approved provider policy |
| planning | Default strategy, ordered rules, explicit override, optional domain override |
| chunking | Tokenizer, hard max, soft target/min, overlap, optional hierarchy and separate parent cap |
| validation | At most two deterministic size-repair passes; provenance failures are never repaired away |
| limits | Input/element/page/output caps, serialized bytes, worker deadline and memory ceiling |

Rule precedence: hard bounds/security → explicit allowed override → first matching
rule → confidence-qualified provider advice → default. Predicates are allowlisted:
element_type, domain, has_headings, capability=embeddings and min_confidence. Rules
partition ordered text-owning elements. Domain confidence is heuristic, not calibrated.

Tokenizers: unicode_codepoint_v1 (exact custom units) and hf_local (exact local tokenizer
counts including special tokens). hf_local requires tokenizer_path. The API cannot
change server asset paths. Fixed model-tokenizer packing is conservative in character
space and revalidated against exact token counts; no source text is truncated.

Limits: 20 MiB input, 100000 elements/chunks, 200 pages, 40 Mi characters of chunk text,
100 MiB serialized output, 30-second worker deadline and 1024 MiB RSS default. Config
can lower caps; memory can be configured up to 4096 MiB. Native sandbox execution kills
the process group on deadline/resource failure; memory is sampled across its process
tree. Direct SDK execution is not a hard wall-clock/memory sandbox.

Strict partial extraction: `parser.on_partial: error`. PDF fallback is disabled unless
`parser.pdf_fallback` explicitly names pypdf/pdfplumber; only a missing backend or known
empty-text condition can trigger it. Actual backend/reason are returned. OCR and
converters remain disabled unless explicitly enabled; legacy/media additionally require
a native sandbox worker. GROBID is trusted-SDK/local-service only.

Presets: local.yaml, hybrid.yaml, semantic.yaml, advanced.yaml. Hosted calls in the
advanced preset remain disabled. Server policy overrides request limits and locks
providers, native enables, assets and allowed formats. Effective config hashes include
validated defaults. Secret values never appear in config or its hash.
