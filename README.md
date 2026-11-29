# ChunkForge

Offline, source-preserving Python SDK. Phase 0/1 implementation; Python 3.11+.
No services, API keys, model weights, telemetry or runtime downloads.

```sh
uv sync --locked
uv run python -c "from chunkforge import Pipeline; print(Pipeline().process('README.md').model_dump_json(indent=2))"
uv run pytest
uv run ruff check .
uv run mypy src
uv build
```

```python
from chunkforge import Pipeline

result = Pipeline.from_yaml("configs/local.yaml").process("README.md")
assert result.coverage.ratio == 1.0
```

TXT and Markdown only. Fixed, recursive and structural strategies are implemented
locally. All raw decoded text (including blank lines, Markdown syntax and HTML) is
eligible and retained. HTML is inert source data, never rendered or executed.
Offsets are Unicode codepoints, zero-based and half-open in decoded original text;
UTF-16 BOM is encoding metadata, while UTF-8 BOM remains a character. Original
bytes are hashed. No normalization is performed. Element spans are element-local.

`unicode_codepoint_v1` counts one Unicode codepoint per token. This is an exact
custom tokenizer, **not** cl100k_base or a model-token estimate. It never splits a
codepoint; grapheme clusters may span chunks. Model-tokenizer alignment is pending.

Structural chunking never crosses a heading boundary; headings remain source text
and paths are metadata, not repeated generated content. Recursive splitting uses
paragraph, sentence, whitespace and codepoint boundaries with same-region tail
overlap. Target/min sizes are soft. Empty input yields zero chunks and coverage 1.
Whitespace-only input is retained. Unsupported formats/encodings fail explicitly.

See [support matrix](docs/formats/support.md), [architecture](docs/architecture/design.md),
[configuration](docs/config/reference.md), [dependency inventory](docs/dependencies.md),
and [TASKS.md](TASKS.md). The authoritative specification is
[CHUNKFORGE_MASTER_PLAN.md](CHUNKFORGE_MASTER_PLAN.md).
