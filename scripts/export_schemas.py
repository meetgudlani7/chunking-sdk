"""Export public versioned contracts; run with `uv run python scripts/export_schemas.py`."""

import json
from pathlib import Path

from chunkforge.config.schema import Config
from chunkforge.core.document import Document
from chunkforge.pipeline.engine import Result

for model in (Config, Document, Result):
    Path(f"docs/schemas/{model.__name__.lower()}-1.0.json").write_text(
        json.dumps(model.model_json_schema(), indent=2) + "\n"
    )
