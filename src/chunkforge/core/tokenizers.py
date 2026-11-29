from pathlib import Path

from chunkforge.core.errors import BackendUnavailable, ChunkForgeError


class LocalTokenizer:
    """Use a local tokenizer.json; no network or implicit asset resolution."""

    def __init__(self, path: str) -> None:
        try:
            from tokenizers import Tokenizer
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[semantic]") from exc
        file = Path(path)
        if not file.is_file():
            raise BackendUnavailable("local tokenizer.json is missing")
        import hashlib

        self.id = "hf_local:" + hashlib.sha256(file.read_bytes()).hexdigest()
        self.backend = Tokenizer.from_file(str(file))
        self.backend.no_truncation()
        self.backend.no_padding()

    def count(self, text: str) -> int:
        return len(self.backend.encode(text).ids)


def fitting_end(text: str, start: int, end: int, maximum: int, count: object) -> int:
    from collections.abc import Callable
    from typing import cast

    measure = cast(Callable[[str], int], count)
    low, high = start + 1, end
    best = start
    while low <= high:
        middle = (low + high) // 2
        if measure(text[start:middle]) <= maximum:
            best, low = middle, middle + 1
        else:
            high = middle - 1
    if best == start:
        raise ChunkForgeError("one Unicode codepoint exceeds tokenizer budget")
    # Explicit final check; BPE token counts need not be monotonic at every prefix.
    while best > start and measure(text[start:best]) > maximum:
        best -= 1
    if best == start:
        raise ChunkForgeError("tokenizer cannot make progress")
    return best
