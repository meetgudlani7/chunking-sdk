import hashlib
import json
from collections import OrderedDict
from pathlib import Path
from threading import Lock
from typing import Any, Literal

import numpy as np
from numpy.typing import NDArray

from chunkforge.core.errors import BackendUnavailable, ChunkForgeError
from chunkforge.core.tokenizers import LocalTokenizer


class ONNXEmbeddings:
    """Offline BGE CLS/E5 mean pooling. Cache is bounded and process-local."""

    def __init__(
        self,
        model_dir: str,
        *,
        profile: Literal["bge", "e5"] = "bge",
        batch_size: int = 16,
        max_input_tokens: int = 512,
        cache_entries: int = 2048,
    ) -> None:
        try:
            import onnxruntime as ort
        except ImportError as exc:
            raise BackendUnavailable("install chunkforge[semantic]") from exc
        directory = Path(model_dir)
        model = directory / "onnx" / "model.onnx"
        manifest = directory / "chunkforge-model.json"
        if not model.is_file() or not manifest.is_file():
            raise BackendUnavailable("local model/manifest missing; explicitly run models fetch")
        info = json.loads(manifest.read_text())
        digest = hashlib.sha256(model.read_bytes()).hexdigest()
        if info.get("model_sha256") != digest:
            raise BackendUnavailable("model artifact hash differs from manifest")
        self.tokenizer = LocalTokenizer(str(directory / "tokenizer.json"))
        if info.get("tokenizer_sha256") != self.tokenizer.id.split(":", 1)[1]:
            raise BackendUnavailable("tokenizer artifact hash differs from manifest")
        self.id = f"{info['repo']}@{info['revision']}:{digest}:{profile}"
        self.max_input_tokens = max_input_tokens
        self.profile, self.batch_size, self.cache_entries = profile, batch_size, cache_entries
        options = ort.SessionOptions()
        options.intra_op_num_threads = 1
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(model), sess_options=options, providers=["CPUExecutionProvider"]
        )
        self.cache: OrderedDict[str, NDArray[np.float32]] = OrderedDict()
        self.lock = Lock()

    def embed(self, texts: list[str]) -> NDArray[np.float32]:
        if not texts:
            return np.empty((0, 0), dtype=np.float32)
        with self.lock:
            values: list[NDArray[np.float32] | None] = [None] * len(texts)
            pending: list[tuple[int, str, Any]] = []
            for index, text in enumerate(texts):
                key = hashlib.sha256((self.id + text).encode()).hexdigest()
                if key in self.cache:
                    self.cache.move_to_end(key)
                    values[index] = self.cache[key]
                    continue
                encoded = self.tokenizer.backend.encode(
                    ("passage: " if self.profile == "e5" else "") + text
                )
                if len(encoded.ids) > self.max_input_tokens:
                    raise ChunkForgeError("embedding input exceeds budget; truncation is disabled")
                pending.append((index, key, encoded))
            for start in range(0, len(pending), self.batch_size):
                batch = pending[start : start + self.batch_size]
                width = max(len(item[2].ids) for item in batch)
                pad = self.tokenizer.backend.token_to_id("[PAD]") or 0
                ids = np.full((len(batch), width), pad, dtype=np.int64)
                mask = np.zeros_like(ids)
                types = np.zeros_like(ids)
                for row, (_, _, encoded) in enumerate(batch):
                    ids[row, : len(encoded.ids)] = encoded.ids
                    mask[row, : len(encoded.ids)] = 1
                    types[row, : len(encoded.ids)] = encoded.type_ids
                inputs = {"input_ids": ids, "attention_mask": mask, "token_type_ids": types}
                feed = {node.name: inputs[node.name] for node in self.session.get_inputs()}
                output = np.asarray(self.session.run(None, feed)[0], dtype=np.float32)
                if output.ndim == 3:
                    if self.profile == "bge":
                        output = output[:, 0]
                    else:
                        output = (output * mask[..., None]).sum(axis=1) / mask.sum(axis=1)[:, None]
                if output.ndim != 2 or not np.isfinite(output).all():
                    raise ChunkForgeError("invalid embedding output")
                output = output / np.maximum(np.linalg.norm(output, axis=1, keepdims=True), 1e-12)
                for row, (index, key, _) in enumerate(batch):
                    vector = np.asarray(output[row], dtype=np.float32)
                    values[index] = vector
                    self.cache[key] = vector
                    while len(self.cache) > self.cache_entries:
                        self.cache.popitem(last=False)
            return np.asarray(values, dtype=np.float32)
