"""Synthetic holdout comparison with one fixed BGE retriever; not a quality claim."""

import json
import resource
from pathlib import Path
from time import perf_counter

import numpy as np

from chunkforge import Pipeline
from chunkforge.config.schema import Config, IntelligenceConfig, PlanningConfig, StrategyName
from chunkforge.intelligence.embeddings import ONNXEmbeddings


def main() -> None:
    provider = ONNXEmbeddings("models/bge-small-en-v1.5")
    fixtures = json.loads(Path("benchmarks/queries/holdout.json").read_text())
    queries = provider.embed([item["query"] for item in fixtures])
    reports = []
    for strategy in ("fixed", "recursive", "structural", "semantic"):
        selected: StrategyName = strategy  # type: ignore[assignment]
        engine = Pipeline(
            Config(
                planning=PlanningConfig(default=selected),
                intelligence=IntelligenceConfig(
                    mode="semantic" if strategy == "semantic" else "rule", fallback="error"
                ),
            ),
            embeddings=provider,
        )
        chunks = []
        identities = []
        latencies = []
        coverage = []
        repeated = eligible = 0
        for index, item in enumerate(fixtures):
            content = Path(item["file"]).read_bytes()
            start = perf_counter()
            result = engine.process_bytes(content, filename=item["file"])
            latencies.append(perf_counter() - start)
            chunks.extend(result.chunks)
            identities.extend([index] * len(result.chunks))
            coverage.append(result.coverage.ratio)
            repeated += result.coverage.repeated_source_chars
            eligible += result.coverage.eligible_chars
        vectors = provider.embed([c.content for c in chunks])
        ranks = []
        ndcg = []
        for index, item in enumerate(fixtures):
            scores = vectors @ queries[index]
            order = np.argsort(-scores, kind="stable")
            relevant = {
                i
                for i, chunk in enumerate(chunks)
                if identities[i] == index and item["answer"] in chunk.content
            }
            rank = next((r + 1 for r, i in enumerate(order) if int(i) in relevant), None)
            ranks.append(rank)
            dcg = sum(1 / np.log2(r + 2) for r, i in enumerate(order[:5]) if int(i) in relevant)
            ideal = sum(1 / np.log2(r + 2) for r in range(min(5, len(relevant))))
            ndcg.append(float(dcg / ideal) if ideal else 0.0)
        reports.append(
            {
                "strategy": strategy,
                "retriever": provider.id,
                "queries": len(fixtures),
                "recall_at_5": sum(r is not None and r <= 5 for r in ranks) / len(ranks),
                "mrr": sum(1 / r if r else 0 for r in ranks) / len(ranks),
                "ndcg_at_5": sum(ndcg) / len(ndcg),
                "chunk_count": len(chunks),
                "minimum_coverage": min(coverage),
                "repeated_source_ratio": repeated / eligible,
                "p50_seconds": float(np.quantile(latencies, 0.5)),
                "p95_seconds": float(np.quantile(latencies, 0.95)),
                "provider_calls": 0,
            }
        )
    output = {
        "scope": "synthetic smoke holdout; four queries, no tuning, no superiority claim",
        "tokenizer": "unicode_codepoint_v1",
        "max_tokens": 512,
        "overlap_tokens": 48,
        "process_peak_rss_native_units": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "results": reports,
    }
    Path("benchmarks/results").mkdir(exist_ok=True)
    Path("benchmarks/results/local.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
