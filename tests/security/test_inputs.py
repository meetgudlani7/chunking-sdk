from io import BytesIO
from zipfile import ZipFile

import pytest

from chunkforge import Pipeline
from chunkforge.core.errors import ChunkForgeError


@pytest.mark.parametrize(
    "name,data",
    [
        ("x.xml", b'<!DOCTYPE x [<!ENTITY secret SYSTEM "file:///etc/passwd">]><x>&secret;</x>'),
        ("x.json", b'{"x": NaN}'),
        ("x.json", b"[" * 2000),
        ("x.csv", b'"unfinished'),
    ],
)
def test_malformed_documents(name: str, data: bytes) -> None:
    with pytest.raises(ChunkForgeError):
        Pipeline().process_bytes(data, filename=name)


def test_archive_traversal() -> None:
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("../unsafe", b"data")
    with pytest.raises(ChunkForgeError, match="unsafe"):
        Pipeline().process_bytes(buffer.getvalue(), filename="x.docx")


def test_tampered_native_pointer() -> None:
    from chunkforge.validation.coverage import validate

    result = Pipeline().process_bytes(b"<p>text</p>", filename="x.html")
    first = result.chunks[0]
    native = first.source[1].model_copy(update={"element_path": "/invented"})
    bad = first.model_copy(update={"source": (first.source[0], native)})
    with pytest.raises(ChunkForgeError, match="native source"):
        validate(result.document, (bad,), 512)
