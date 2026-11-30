# Reproducible evaluation

`uv run --extra semantic python benchmarks/runner.py` runs four synthetic holdout
queries against a fixed local BGE retriever for fixed/recursive/structural/semantic
chunking. Install the model explicitly first. Fixture provenance is in fixtures/README.md.
No holdout answers were used to tune thresholds. The corpus is a smoke test, not a
representative retrieval study. Results are in results/local.json.

Report includes Recall@5, MRR, nDCG@5, coverage, redundancy, chunk count, p50/p95 pipeline
latency and process peak RSS. Current run gave equal retrieval scores on this tiny set;
semantic mode was slower. Recursive remains default. RSS uses platform-native units
(macOS bytes, Linux KiB), is process-wide and includes model/retrieval work.

Parser fidelity tests use synthesized Office/PDF/HTML/MIME/notebook inputs in tests/.
Native legacy/media tests are marked as contracts unless the external executables and
weights have been exercised separately. Larger annotated multi-column/scanned/legal
holdouts, human-reviewed evidence and load testing on deployment hardware remain
release evaluation work. Do not infer superior RAG performance from this corpus.

Run `uv run --all-extras python benchmarks/load.py` for the short API saturation
experiment. It records rejection counts, all-response latency and capacity recovery.
It is not a sustained-load capacity estimate.
