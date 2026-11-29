import socket
from pathlib import Path

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from chunkforge import Pipeline
from chunkforge.config.schema import ChunkingConfig, Config, Limits, PlanningConfig, StrategyName
from chunkforge.core.errors import ChunkForgeError, ResourceLimit, UnsupportedFormat
from chunkforge.validation.coverage import validate


def pipeline(strategy: StrategyName, size: int = 32, overlap: int = 5) -> Pipeline:
    return Pipeline(
        Config(
            planning=PlanningConfig(default=strategy),
            chunking=ChunkingConfig(
                max_tokens=size,
                target_tokens=max(1, size * 3 // 4),
                min_tokens=0,
                overlap_tokens=overlap,
            ),
        )
    )


@pytest.mark.parametrize("strategy", ["fixed", "recursive", "structural"])
@pytest.mark.parametrize("filename", ["x.txt", "x.md"])
@pytest.mark.parametrize(
    "text", ["", "  \n\t", "中文🙂 café\r\n\r\nsecond", "# A\n\nhello\n## B\n\nworld\n", "x" * 500]
)
def test_lossless(strategy: StrategyName, filename: str, text: str) -> None:
    engine = pipeline(strategy)
    first = engine.process_bytes(text.encode(), filename=filename)
    second = engine.process_bytes(text.encode(), filename=filename)
    assert first.chunks == second.chunks
    assert first.document == second.document
    assert first.coverage.ratio == 1
    assert "".join(e.original_text for e in first.document.elements) == text
    assert all(c.token_count <= 32 for c in first.chunks)
    assert all(not c.generated_context for c in first.chunks)


@settings(max_examples=80, deadline=None)
@given(
    st.text(alphabet=st.characters(blacklist_categories=("Cs", "Cc")), max_size=600),
    st.integers(min_value=1, max_value=70),
)
def test_unicode_property(text: str, size: int) -> None:
    for strategy in ("fixed", "recursive", "structural"):
        result = pipeline(strategy, size, size - 1).process_bytes(text.encode(), filename="x.md")
        assert result.coverage.covered_chars == len(text)


def test_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("network attempted")

    monkeypatch.setattr(socket, "socket", forbidden)
    monkeypatch.setattr(socket, "create_connection", forbidden)
    assert Pipeline().process_bytes(b"# Offline\n", filename="x.md").coverage.ratio == 1


def test_structural_boundaries() -> None:
    result = pipeline("structural", 100, 4).process_bytes(
        b"# A\ntext\n## B\nnext\n# C\nend", filename="x.md"
    )
    assert len(result.chunks) == 3
    assert result.chunks[1].section_path == ("# A", "## B")
    assert all(c.content.count("# ") <= 1 for c in result.chunks)


@pytest.mark.parametrize(
    "data,filename",
    [
        (b"%PDF-1.4", "x.txt"),
        (b"PK00", "x.md"),
        (b"\xff", "x.txt"),
        (b"\x00", "x.txt"),
        (b"hello", "x.docx"),
    ],
)
def test_unsupported(data: bytes, filename: str) -> None:
    with pytest.raises(UnsupportedFormat):
        Pipeline().process_bytes(data, filename=filename)


def test_utf16() -> None:
    result = Pipeline().process_bytes("Hello 世界".encode("utf-16"))
    assert result.document.original_text == "Hello 世界"


def test_limits() -> None:
    with pytest.raises(ResourceLimit):
        Pipeline(Config(limits=Limits(max_input_bytes=1))).process_bytes(b"ab")
    with pytest.raises(ResourceLimit):
        Pipeline(Config(limits=Limits(max_output_chars=1))).process_bytes(b"ab")
    with pytest.raises(ResourceLimit):
        Pipeline(Config(limits=Limits(max_elements=1))).process_bytes(b"a\n\nb")


def test_tampering_rejected() -> None:
    result = pipeline("fixed").process_bytes(b"a" * 100)
    bad = result.chunks[0].model_copy(update={"content": "x" * 32})
    with pytest.raises(ChunkForgeError):
        validate(result.document, (bad, *result.chunks[1:]), 32)
    with pytest.raises(ChunkForgeError):
        validate(result.document, result.chunks[1:], 32)


def test_file_and_yaml(tmp_path: Path) -> None:
    file = tmp_path / "test.md"
    file.write_text("# Test\nhello")
    result = Pipeline.from_yaml("configs/local.yaml").process(file)
    assert result.coverage.ratio == 1


@pytest.mark.parametrize("newline", ["\n", "\r\n", "\r"])
def test_markdown_line_offsets(newline: str) -> None:
    text = f"first\u0085still first{newline}# Heading{newline}body"
    doc = Pipeline().process_bytes(text.encode(), filename="x.md").document
    heading = next(e for e in doc.elements if e.kind == "heading")
    assert heading.text.startswith("# Heading")
    assert heading.source[0].char_start == text.index("#")


def test_overlap_output_amplification_bound() -> None:
    config = Config(
        chunking=ChunkingConfig(max_tokens=100, target_tokens=90, min_tokens=0, overlap_tokens=99),
        limits=Limits(max_output_chars=200),
    )
    with pytest.raises(ResourceLimit):
        Pipeline(config).process_bytes(b"x" * 1000)


def test_parser_supports_is_boolean() -> None:
    from chunkforge.core.source import Source
    from chunkforge.parsers.native.markdown import MarkdownParser
    from chunkforge.parsers.native.text import TextParser

    source = Source(filename="x.pdf", data=b"%PDF-1.4")
    assert not MarkdownParser().supports(source)
    assert not TextParser().supports(source)
