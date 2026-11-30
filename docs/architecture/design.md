# Architecture

Input/config validation → signature detection/parser registry → UDM → deterministic
structural/domain evidence → optional intelligence → regional planning → strategy
execution → coverage/provenance/size validation and bounded repair → result.

Parsers never call chunkers. The UDM owns no decoder objects. The SDK, CLI and API use
one engine. Registries are injected application objects; YAML never imports code.
The legacy adapter performs low-level conversion and passes its output to a parser,
then rebases identity/provenance to the original source without invoking chunking.

Documents preserve original/canonical text and stable source-linked elements. Plain
text/Markdown/JSON/XML retain raw syntax; binary/container formats use a declared
canonical extraction space with native locations. Text-owning elements partition that
space, including heading elements which may also parent children. Schema validates
unique IDs, order, hierarchy and table references. Page/slide indices are 1-based;
character offsets are Unicode codepoints, 0-based half-open; boxes declare units/origin.

Leaf chunks carry element-local spans and canonical/native sources. Validation rebuilds
each chunk from source spans and verifies native locators. Generated headers are marked,
counted against token limits and excluded from source coverage. Parent chunks have
separate caps and never inflate leaf coverage. Size repair runs at most twice after
provenance has passed; missing source content is never manufactured.

Rule mode is deterministic. Local embeddings use explicit, hash-verified ONNX/tokenizer
assets, bounded input splitting, L2 normalization and revision/content cache. Advanced
providers return structured advice only, scoped to sent IDs. First-match rules and hard
constraints take priority. Invalid/unavailable advice degrades only as configured.

The API launches bounded workers. Native sandbox profiles restrict file reads/writes
and network access; workers inherit a minimal environment, not provider credentials.
Approved HTTP advice goes through a bounded JSON control channel to the trusted parent
broker, which enforces account/document limits. No pickle is accepted from workers.
Only the parent holds actual keys. Process groups are killed on deadline/RSS failure.

The model/tool caches, rate limiter and budget ledger belong to application instances.
They are bounded and synchronized; request state is local. Multi-replica deployments
need a shared quota/rate authority before enabling providers. No DB is mandatory for
local or single-instance operation. See SECURITY.md for platform/runtime boundaries.
