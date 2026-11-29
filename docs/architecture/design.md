# Architecture and contracts

`Pipeline` reads bounded input, detects format, selects an injected parser, creates a
UDM, partitions regions, invokes an injected chunker and validates every output span.
Parser and chunker protocols are independent; no parser calls a chunker. Core has no
transport or vendor objects. Registries belong to pipeline instances and request
state is local. Only trusted Python application code can register implementations;
YAML cannot import code or enable network access.

`SourceLocation` uses 1-based pages/slides, 0-based half-open character ranges, and
bbox coordinates require a declared units/origin string. Text sources have no page
numbers. Table payloads carry cell references, spans, header flags and captions;
no table parser is enabled yet. Document validation checks IDs, order, roots,
reciprocal references, cycles and table references. Normalized text must include
mappings; current parsers perform no normalization.

`Document`, `Config` and `Result` export JSON Schema into docs/schemas using
`uv run python scripts/export_schemas.py`. Schema version is 1.0; config version 1.
The schema can describe future UDM element types without claiming parser support.

Fixed splitting uses max-size windows and exact tail overlap. Recursive splitting
chooses paragraph, sentence, whitespace, then codepoint boundaries for oversized
units, and packs units toward the soft target within the hard maximum. Structural
uses recursive splitting within disjoint heading-bounded regions. Overlap stays
inside its region. No heading repetition or generated context is emitted yet.

Coverage is the union of source ranges divided by all decoded characters. Repeated
source ranges count separately. Validation reconstructs each chunk from both source
and element spans. Whitespace is content. Empty input is a valid empty result.
Plugin errors fail closed with stable error codes; no hidden fallback is available.

Limits bound input bytes, element count, chunk count and output characters. This SDK
is synchronous and in-process: native process isolation, wall-clock/RSS enforcement,
public service auth and concurrency controls are later-phase requirements. Do not
expose this SDK directly as a public untrusted upload service.
