import pytest

from chunkforge import Pipeline
from chunkforge.config.schema import Config, PlanningConfig, ValidationConfig
from chunkforge.core.errors import ChunkForgeError
from chunkforge.strategies.fixed import make_chunk
from chunkforge.strategies.registry import ChunkerRegistry


class Oversized:
    name = "fixed"

    def chunk(self, region, plan, context):
        return [make_chunk(region, region.start, region.end, self.name, context)]


def test_size_repair_is_bounded_and_lossless() -> None:
    engine = Pipeline(
        Config(planning=PlanningConfig(default="fixed")), chunkers=ChunkerRegistry([Oversized()])
    )
    result = engine.process_bytes(b"x" * 2000)
    assert result.diagnostics.repair_passes == 1
    assert all(c.token_count <= 512 for c in result.chunks)
    assert result.coverage.ratio == 1


def test_strict_validation_does_not_repair() -> None:
    engine = Pipeline(
        Config(
            planning=PlanningConfig(default="fixed"),
            validation=ValidationConfig(max_repair_passes=0),
        ),
        chunkers=ChunkerRegistry([Oversized()]),
    )
    with pytest.raises(ChunkForgeError):
        engine.process_bytes(b"x" * 2000)
