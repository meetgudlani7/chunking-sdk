import json
import platform
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient

from chunkforge.api.app import create_app

payload = ("Synthetic load fixture. Source spans must remain intact.\n" * 200).encode()
with TestClient(create_app(max_concurrency=2, requests_per_minute=120)) as client:

    def request(i):
        start = time.perf_counter()
        r = client.post("/chunk", files={"file": ("load.txt", payload)})
        if r.status_code == 200:
            assert r.json()["coverage"]["ratio"] == 1
        return r.status_code, time.perf_counter() - start

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(request, range(20)))
    final = client.post("/chunk", files={"file": ("recovery.txt", b"recovered")})
    assert final.status_code == 200
latencies = sorted(t for _, t in results)
report = {
    "platform": platform.platform(),
    "python": platform.python_version(),
    "requests": 20,
    "clients": 4,
    "worker_slots": 2,
    "input_bytes": len(payload),
    "status_counts": {str(s): sum(x == s for x, _ in results) for s in {x for x, _ in results}},
    "latency_all_responses_p50_seconds": statistics.median(latencies),
    "latency_all_responses_p95_seconds": latencies[18],
    "post_load_recovery_status": final.status_code,
    "scope": (
        "Short local saturation experiment, including rejected requests; "
        "not sustained throughput or a production SLO."
    ),
}
Path("benchmarks/results/load-local.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
