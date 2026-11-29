from dataclasses import dataclass
from typing import Protocol


class Tokenizer(Protocol):
    id: str

    def count(self, text: str) -> int: ...


class UnicodeTokenizer:
    """Exact Unicode-codepoint units, not an estimate of any model's tokens."""

    id = "unicode_codepoint_v1"

    def count(self, text: str) -> int:
        return len(text)


@dataclass(frozen=True)
class Context:
    tokenizer: Tokenizer
    max_chunks: int = 100000
    max_output_chars: int = 40 * 1024 * 1024
    max_pages: int = 200
