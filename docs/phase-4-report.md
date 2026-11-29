# Phase 4 report

Added local ONNX embeddings (BGE CLS and E5 mean-pooling profiles), local tokenizer
alignment, bounded batching, normalization, model-revision/content cache, sentence
units without truncation, quantile/MAD boundary thresholds and full-source fallback.
`chunkforge models fetch` is an explicit setup operation; processing never downloads.
Model/tokenizer hashes are checked against a revision manifest before inference.

Actual verification: 100 tests passed, including real BGE inference with sockets
blocked, 384-dimensional normalized vectors, cache repeatability, fallback and
model-aligned Unicode chunk bounds. Strict mypy passed on 60 source files. NumPy is
bounded below 2.4 to retain Python 3.11-compatible typing stubs. Ruff passed.

Explicitly downloaded BAAI/bge-small-en-v1.5 revision
5c38ec7c405ec4b44b94cc5a9bb96e735b38267a (MIT model-card declaration). The local model
is ignored by Git. ONNX SHA-256 and tokenizer SHA-256 are in its local manifest.
Source: https://huggingface.co/BAAI/bge-small-en-v1.5 . E5 is an alternate MIT-declared
candidate; real E5 inference has not been exercised on this machine.

The synthetic four-query holdout benchmark ran with the same BGE retriever across
fixed/recursive/structural/semantic strategies. All obtained Recall@5/MRR/nDCG@5 of
1.0 on this small smoke corpus and complete coverage. Semantic processing was slower;
there is no evidence here of superior retrieval. Recursive remains the default.
Actual timings, chunk counts, redundancy and process RSS are recorded in
benchmarks/results/local.json. Reproduce with `uv run --extra semantic python
benchmarks/runner.py` after explicit model setup. Peak RSS was ~431 MiB for the process;
this is not a per-request or deployment capacity guarantee.

Limits: sentence rules are punctuation-based, not a fully language-specific segmenter.
Local model tokenizer packing is conservative; hard counts are exact. Tokenizer/ONNX
assets are trusted server configuration, never request-selected paths. Model/profile
quality and multilingual performance require larger held-out evaluation before release.
