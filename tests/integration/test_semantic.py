import socket
from pathlib import Path

import numpy as np
import pytest

from chunkforge import Pipeline
from chunkforge.config.schema import (
    ChunkingConfig,
    Config,
    EmbeddingsConfig,
    IntelligenceConfig,
    PlanningConfig,
    SemanticConfig,
)
from chunkforge.core.context import UnicodeTokenizer
from chunkforge.core.errors import BackendUnavailable, ChunkForgeError
from chunkforge.intelligence.embeddings import ONNXEmbeddings


class Vectors:
    id = "synthetic-vectors:test-only"
    max_input_tokens = 64
    tokenizer = UnicodeTokenizer()

    def embed(self, texts):
        assert all(len(t) <= self.max_input_tokens for t in texts)
        return np.array([[1, 0] if "cat" in t else [0, 1] for t in texts], dtype=np.float32)


def test_semantic_boundaries_and_oversized_units() -> None:
    config = Config(
        intelligence=IntelligenceConfig(
            mode="semantic", fallback="error", semantic=SemanticConfig(quantile=0.5, debug=True)
        ),
        chunking=ChunkingConfig(max_tokens=100, target_tokens=80, min_tokens=0, overlap_tokens=0),
    )
    result = Pipeline(config, embeddings=Vectors()).process_bytes(
        b"cat rests. cat sleeps. Quantum mechanics. Physics of matter."
    )
    assert result.diagnostics.effective_mode == "semantic"
    assert all(c.strategy == "semantic" for c in result.chunks)
    assert result.coverage.ratio == 1
    assert len(result.chunks) == 2
    assert "semantic_threshold" in result.chunks[0].metadata
    long = Pipeline(config, embeddings=Vectors()).process_bytes(b"x" * 1000)
    assert long.coverage.ratio == 1


def test_missing_model_fallback_and_strict() -> None:
    config = Config(intelligence=IntelligenceConfig(mode="semantic"))
    result = Pipeline(config).process_bytes(b"hello")
    assert result.diagnostics.requested_mode == "semantic"
    assert result.diagnostics.effective_mode == "rule"
    assert result.diagnostics.fallback_reason
    with pytest.raises(BackendUnavailable):
        Pipeline(
            Config(intelligence=IntelligenceConfig(mode="semantic", fallback="error"))
        ).process_bytes(b"hello")


def test_invalid_embeddings_recompute_without_source_changes() -> None:
    class Invalid(Vectors):
        def embed(self, texts):
            return np.full((len(texts), 2), np.nan, dtype=np.float32)

    config = Config(intelligence=IntelligenceConfig(mode="semantic"))
    result = Pipeline(config, embeddings=Invalid()).process_bytes(b"First. Second.")
    assert result.diagnostics.effective_mode == "rule"
    assert all(c.strategy != "semantic" for c in result.chunks)
    assert result.coverage.ratio == 1


def test_rule_mode_rejects_semantic_strategy() -> None:
    with pytest.raises(ChunkForgeError):
        Pipeline(Config(planning=PlanningConfig(default="semantic"))).process_bytes(b"hello")


@pytest.mark.skipif(
    not Path("models/bge-small-en-v1.5/chunkforge-model.json").exists(),
    reason="explicitly installed model assets are not available",
)
def test_real_onnx_offline(monkeypatch) -> None:
    def no_network(*args, **kwargs):
        raise AssertionError("network attempted")

    monkeypatch.setattr(socket, "socket", no_network)
    provider = ONNXEmbeddings("models/bge-small-en-v1.5")
    first = provider.embed(["The cat sleeps.", "The kitten rests.", "Quantum field theory."])
    assert first.shape == (3, 384)
    assert np.allclose(np.linalg.norm(first, axis=1), 1, atol=1e-5)
    assert np.allclose(
        first, provider.embed(["The cat sleeps.", "The kitten rests.", "Quantum field theory."])
    )
    assert float(first[0] @ first[1]) > float(first[0] @ first[2])
    result = Pipeline(
        Config(
            intelligence=IntelligenceConfig(
                mode="semantic",
                fallback="error",
                embeddings=EmbeddingsConfig(model_dir="models/bge-small-en-v1.5"),
            )
        )
    ).process_bytes(b"Cats are mammals. Quantum theory describes physics.")
    assert result.diagnostics.effective_mode == "semantic"
    assert result.coverage.ratio == 1


@pytest.mark.skipif(
    not Path("models/bge-small-en-v1.5/tokenizer.json").exists(),
    reason="explicitly installed tokenizer unavailable",
)
def test_model_aligned_tokenizer() -> None:
    config = Config(
        chunking=ChunkingConfig(
            tokenizer="hf_local",
            tokenizer_path="models/bge-small-en-v1.5/tokenizer.json",
            max_tokens=8,
            target_tokens=6,
            min_tokens=0,
            overlap_tokens=1,
        )
    )
    result = Pipeline(config).process_bytes(("中文测试🙂 " * 30).encode())
    assert result.coverage.ratio == 1
    assert all(c.token_count <= 8 and c.tokenizer_id.startswith("hf_local:") for c in result.chunks)
