"""Explicit setup-only downloads. Never called from the processing pipeline."""

import hashlib
import json
from pathlib import Path

from chunkforge.core.errors import BackendUnavailable, InvalidConfiguration

MODELS = {"BAAI/bge-small-en-v1.5": "MIT", "intfloat/multilingual-e5-small": "MIT"}


def fetch_model(repo: str, destination: Path, revision: str = "main") -> Path:
    if repo not in MODELS:
        raise InvalidConfiguration("model is not in the audited setup allowlist")
    try:
        from huggingface_hub import HfApi, snapshot_download
    except ImportError as exc:
        raise BackendUnavailable("install chunkforge[semantic]") from exc
    info = HfApi().model_info(repo, revision=revision)
    if not info.sha:
        raise BackendUnavailable("model revision could not be resolved")
    destination.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=repo,
        revision=info.sha,
        local_dir=str(destination),
        allow_patterns=[
            "onnx/model.onnx",
            "tokenizer.json",
            "tokenizer_config.json",
            "config.json",
            "README.md",
            "LICENSE*",
        ],
    )
    model = destination / "onnx" / "model.onnx"
    tokenizer = destination / "tokenizer.json"
    if not model.is_file() or not tokenizer.is_file():
        raise BackendUnavailable("model repository has no supported ONNX/tokenizer assets")
    (destination / "chunkforge-model.json").write_text(
        json.dumps(
            {
                "repo": repo,
                "revision": info.sha,
                "license": MODELS[repo],
                "model_sha256": hashlib.sha256(model.read_bytes()).hexdigest(),
                "tokenizer_sha256": hashlib.sha256(tokenizer.read_bytes()).hexdigest(),
            },
            indent=2,
        )
    )
    return destination
