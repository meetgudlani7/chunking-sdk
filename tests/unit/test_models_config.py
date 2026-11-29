import pytest
from pydantic import ValidationError

from chunkforge import Pipeline
from chunkforge.config.loader import loads_yaml
from chunkforge.config.schema import Config
from chunkforge.core.document import Document
from chunkforge.core.errors import InvalidConfiguration
from chunkforge.core.source import SourceLocation


@pytest.mark.parametrize(
    "text",
    [
        "unknown: true",
        "version: 2",
        "intelligence: {mode: unavailable}",
        "chunking: {overlap_tokens: 512}",
        "chunking: {max_tokens: 0}",
        "version: 1\nversion: 1",
        "x: &a [*a]",
        "x: !!python/object:os.system {}",
        "x: " + "[" * 17 + "0" + "]" * 17,
        "x: " + "a" * 65536,
        "planning: {default: unavailable}",
        "version: true",
        "[a, b]",
    ],
)
def test_invalid_yaml(text: str) -> None:
    with pytest.raises(InvalidConfiguration):
        loads_yaml(text)


def test_frozen_config_and_hash() -> None:
    config = loads_yaml("version: 1")
    assert config.effective_hash == Config().effective_hash
    with pytest.raises(ValidationError):
        config.chunking.max_tokens = 10  # type: ignore[misc]


@pytest.mark.parametrize(
    "fields",
    [
        {"page": 0},
        {"char_start": 2, "char_end": 1},
        {"char_start": 0},
        {"bbox": (0, 0, 1, 1)},
        {"time_start": 3, "time_end": 1},
    ],
)
def test_source_validation(fields: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        SourceLocation.model_validate(fields)


def test_document_integrity_and_schema() -> None:
    doc = Pipeline().process_bytes(b"# A\n\ntext\n", filename="a.md").document
    assert Document.model_validate_json(doc.model_dump_json()) == doc
    assert Document.model_json_schema()["additionalProperties"] is False
    data = doc.model_dump()
    data["elements"][1]["parent_id"] = "absent"
    with pytest.raises(ValidationError):
        Document.model_validate(data)
    data = doc.model_dump()
    data["elements"][1]["id"] = data["elements"][0]["id"]
    with pytest.raises(ValidationError):
        Document.model_validate(data)


def test_source_text_tampering_and_cycles() -> None:
    doc = Pipeline().process_bytes(b"# A\n## B\ntext", filename="x.md").document
    data = doc.model_dump()
    data["elements"][0]["original_text"] = "tampered"
    data["elements"][0]["text"] = "tampered"
    with pytest.raises(ValidationError):
        Document.model_validate(data)
    data = doc.model_dump()
    first, second = data["elements"][:2]
    first["parent_id"] = second["id"]
    second["child_ids"] = (*second["child_ids"], first["id"])
    data["root_ids"] = ()
    with pytest.raises(ValidationError, match="cyclic"):
        Document.model_validate(data)
