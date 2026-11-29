from chunkforge import Pipeline
from chunkforge.config.loader import loads_yaml
from chunkforge.config.schema import ChunkingConfig, Config, PlanningConfig
from chunkforge.core.chunk import Chunk
from chunkforge.core.context import Context, UnicodeTokenizer
from chunkforge.core.source import Source, SourceLocation
from chunkforge.domains.local import classify
from chunkforge.parsers.builder import DocumentBuilder
from chunkforge.parsers.registry import ParserRegistry
from chunkforge.planning.planner import plan_regions


class MixedParser:
    name = "native_text"

    def supports(self, source):
        return True

    def capabilities(self):
        return {"text", "tables"}

    def parse(self, source, context):
        builder = DocumentBuilder(source, "text", "text/plain")
        builder.add("Financial statements\n", "heading", level=1)
        builder.add("Revenue and assets increased; liabilities declined.\n")
        builder.table(
            [["Account", "Value"], ["Revenue", "100"]],
            location=SourceLocation(element_path="/table"),
            headers=True,
        )
        builder.add("1. This agreement shall limit liability.\n2. Clause exceptions apply.\n")
        builder.add("def f():\n    return 1\n", "code")
        return builder.finish()


def test_mixed_regional_gate() -> None:
    config = Pipeline.from_yaml("configs/hybrid.yaml").config
    result = Pipeline(config, parsers=ParserRegistry([MixedParser()])).process_bytes(b"mixed")
    leaves = [c for c in result.chunks if c.kind == "leaf"]
    assert {"structural", "table", "clause", "code"} <= {c.strategy for c in leaves}
    assert result.coverage.ratio == 1
    assert result.coverage.covered_chars == len(result.document.original_text)
    assert all(c.parent_id for c in leaves)
    assert all(c.token_count <= 2048 for c in result.chunks if c.kind == "parent")
    assert result.document.metadata["domain_evidence"]["calibrated"] is False


def test_rule_precedence_and_partition() -> None:
    document = MixedParser().parse(Source(filename="x.txt", data=b"x"), Context(UnicodeTokenizer()))
    config = loads_yaml("""planning:
  rules:
    - when: {element_type: table}
      use: table
    - when: {}
      use: fixed
""")
    planned = plan_regions(document, config.planning)
    assert any(p.strategy == "table" for p in planned)
    assert planned[0].region.start == 0
    assert planned[-1].region.end == len(document.original_text)
    assert all(a.region.end == b.region.start for a, b in zip(planned, planned[1:], strict=False))
    override = config.planning.model_copy(update={"override": "recursive"})
    assert all(p.strategy == "recursive" for p in plan_regions(document, override))


def test_domain_abstention() -> None:
    assert classify("ordinary text").domain == "general"
    assert classify("revenue assets balance").domain == "finance"
    assert classify("methods results references").domain == "research"
    assert classify("api endpoint request response").domain == "technical"
    assert classify("agreement shall liability").domain == "legal"


def test_clause_continuations() -> None:
    config = Config(
        planning=PlanningConfig(default="clause"),
        chunking=ChunkingConfig(max_tokens=30, target_tokens=20, min_tokens=0, overlap_tokens=2),
    )
    result = Pipeline(config).process_bytes(("1. Clause agreement " + "shall " * 20).encode())
    assert len(result.chunks) > 1
    assert result.chunks[0].metadata["clause_id"] == "1."
    assert result.chunks[1].metadata["previous_chunk_id"] == result.chunks[0].id


def test_python_code_symbols() -> None:
    config = Config(planning=PlanningConfig(default="code"))
    result = Pipeline(config).process_bytes(
        b"@decorator\ndef first():\n    return 1\n\ndef second():\n    return 2\n"
    )
    assert [c.metadata["symbol"] for c in result.chunks] == ["first", "second"]
    assert result.coverage.ratio == 1


def test_parent_size_and_coverage() -> None:
    config = Config(
        chunking=ChunkingConfig(
            hierarchy=True,
            parent_max_tokens=50,
            max_tokens=20,
            target_tokens=15,
            min_tokens=0,
            overlap_tokens=3,
        )
    )
    result = Pipeline(config).process_bytes(b"x" * 200)
    assert result.coverage.covered_chars == 200
    assert any(c.kind == "parent" for c in result.chunks)
    assert all(c.token_count <= 50 for c in result.chunks)
    assert Chunk.model_validate_json(result.chunks[0].model_dump_json()) == result.chunks[0]
