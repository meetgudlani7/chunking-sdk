"""Lightweight Azure Functions adapter. No cloud resources are created by this file."""

import os

import azure.functions as func

from chunkforge.api.app import create_app
from chunkforge.config.schema import Config, Limits, ParserConfig

policy = Config(
    parser=ParserConfig(allowed_formats=("text", "markdown", "csv", "tsv", "json", "jsonl", "xml")),
    limits=Limits(
        max_input_bytes=2 * 1024 * 1024,
        max_output_chars=4 * 1024 * 1024,
        max_output_bytes=10 * 1024 * 1024,
        memory_mib=512,
        timeout_seconds=20,
    ),
)
app = func.AsgiFunctionApp(
    app=create_app(
        policy, token=os.environ.get("CHUNKFORGE_API_TOKEN"), max_concurrency=1, isolation="process"
    ),
    http_auth_level=func.AuthLevel.FUNCTION,
)
