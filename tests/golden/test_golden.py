from chunkforge import Pipeline
from chunkforge.config.schema import ChunkingConfig, Config, PlanningConfig


def test_fixed_golden() -> None:
    config = Config(
        planning=PlanningConfig(default="fixed"),
        chunking=ChunkingConfig(max_tokens=5, target_tokens=4, min_tokens=0, overlap_tokens=1),
    )
    result = Pipeline(config).process_bytes("abc🙂def\nXYZ".encode())
    assert [c.content for c in result.chunks] == ["abc🙂d", "def\nX", "XYZ"]
    assert [(c.source[0].char_start, c.source[0].char_end) for c in result.chunks] == [
        (0, 5),
        (4, 9),
        (8, 11),
    ]
    assert result.coverage.covered_chars == 11
    assert result.coverage.repeated_source_chars == 2


def test_markdown_fixture() -> None:
    from pathlib import Path

    source = Path("benchmarks/fixtures/golden.md").read_text()
    for strategy in ("fixed", "recursive", "structural"):
        result = Pipeline(Config(planning=PlanningConfig(default=strategy))).process(
            "benchmarks/fixtures/golden.md"
        )
        assert "".join(e.text for e in result.document.elements) == source
        assert [e.kind for e in result.document.elements] == [
            "heading",
            "paragraph",
            "heading",
            "list",
            "code",
            "paragraph",
        ]
        assert result.coverage.ratio == 1.0
        assert result.coverage.covered_chars == len(source)
        assert "[ref]: https://example.invalid/no-fetch" in result.chunks[-1].content
