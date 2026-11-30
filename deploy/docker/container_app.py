"""Lightweight container entry point; native adapters require the host sandbox service."""

import os

from chunkforge.api.app import create_app
from chunkforge.config.schema import Config, ParserConfig


def factory():
    token = os.environ.get("CHUNKFORGE_API_TOKEN")
    if not token:
        raise RuntimeError("CHUNKFORGE_API_TOKEN is required for container serving")
    policy = Config(
        parser=ParserConfig(
            allowed_formats=("text", "markdown", "csv", "tsv", "json", "jsonl", "xml", "html")
        )
    )
    return create_app(policy, token=token, isolation="process")
