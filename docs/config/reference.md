# Configuration version 1

`configs/local.yaml` is runnable. `Config` models and exported JSON Schema are the
exact reference. All config objects are frozen; unknown keys and unknown IDs fail.
YAML is safe-loaded with unique string keys, no aliases, at most 16 collection levels,
and a 64 KiB byte limit. YAML cannot enable arbitrary imports, paths or secrets.

- `parser.text`: native_text; `parser.markdown`: native_markdown.
- `intelligence.mode`: rule only. No network or provider clients exist.
- `planning.default`: fixed, recursive or structural.
- `chunking.tokenizer`: unicode_codepoint_v1 only.
- `chunking.max_tokens`: 1–100000, hard maximum.
- `chunking.min_tokens <= target_tokens <= max_tokens`: soft size preferences.
  The minimum never causes merging across a protected section.
- `chunking.overlap_tokens`: nonnegative and less than maximum; tail overlap within
  regions only. Very small terminal chunks are permitted to preserve coverage.
- `limits`: max_input_bytes (20 MiB), max_elements (100000), max_chunks (100000),
  max_output_chars (40 Mi characters). Config can lower these ceilings.

The effective hash is SHA-256 over validated config serialized with defaults.
No server/request policy merging exists until the API phase. Future example fields
from the master specification are deliberately rejected until implemented.
