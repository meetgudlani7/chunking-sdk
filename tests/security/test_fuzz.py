from hypothesis import given, settings
from hypothesis import strategies as st

from chunkforge import Pipeline
from chunkforge.core.errors import ChunkForgeError


@settings(max_examples=100, deadline=None)
@given(
    st.binary(max_size=2048), st.sampled_from(["txt", "md", "json", "xml", "csv", "html", "ipynb"])
)
def test_arbitrary_bytes_fail_explicitly_or_preserve_coverage(data: bytes, extension: str) -> None:
    try:
        result = Pipeline().process_bytes(data, filename="fuzz." + extension)
    except ChunkForgeError:
        return
    assert result.coverage.ratio == 1
    assert all(c.token_count <= 512 for c in result.chunks)
