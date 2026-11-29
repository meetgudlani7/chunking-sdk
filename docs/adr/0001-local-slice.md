# ADR 0001: offline source-preserving vertical slice

Status: accepted, 2026-11-29. Specification: CHUNKFORGE_MASTER_PLAN.md.

Phase 0 plan: isolate the Git repository from its parent Desktop repository;
bootstrap src layout, uv lock, license evidence, schemas, CI and checks.
Phase 1 plan: implement UDM, native TXT/CommonMark adapters, injected registries,
fixed/recursive/structural chunkers, immutable YAML policy, SDK and validation.

Raw decoded text is the canonical coverage space. Markdown tokens provide block
starts and heading levels; raw syntax and whitespace remain eligible source text.
Heading elements may both own text and parent other elements; each character belongs
to one element. No synthetic container duplicates heading text. Tables and nested
list internals remain opaque in Phase 1 and are explicitly reported as such.

Identity uses SHA-256 over content hash, source location and occurrence. Document
identity also includes interpreted format; filenames and mutable metadata do not.
Chunk identity includes document, strategy, tokenizer and source range. Request IDs
and timings are operational diagnostics and excluded from deterministic-output claims.

Use exact Unicode-codepoint token units for this initial implementation. This avoids
implicit network access for tokenizer assets and preserves valid Unicode, but does
not claim compatibility with downstream model token budgets. Other tokenizer IDs
fail validation. Model-aligned adapters must be added before such budgets are offered.

The specification's YAML example describes later phases. This version implements a
strict subset with explicit parser names, strategy selection, size policy and limits.
Unimplemented modes, rules, flags, providers and formats fail instead of being ignored.
FastAPI/Uvicorn/Typer and NumPy enter with their consuming phases; no unused framework
or optional backend dependencies are installed into core.

No repair is required for built-in strategies: splitting enforces limits and validation
fails explicitly on broken plugin output. A bounded repair layer is deferred until a
supported strategy needs it. Source is never manufactured to repair a coverage gap.
