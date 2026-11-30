# SDK, CLI and API

```python
from chunkforge import Pipeline, process_isolated

result = Pipeline.from_yaml("configs/local.yaml").process("report.md")
assert result.coverage.ratio == 1.0
# Hostile documents: enforce native sandbox, deadline and process-tree RSS limits.
result = process_isolated(b"Original text", filename="example.txt")
```

```sh
uv run chunkforge chunk report.md --config configs/hybrid.yaml --output chunks.json
uv run chunkforge chunk report.md --isolated
uv run --extra api chunkforge serve
curl -F 'file=@report.md' -F 'preset=local' http://127.0.0.1:8000/chunk
```

`POST /chunk` accepts one binary file and optional config_yaml or preset=local (mutually
exclusive). It never accepts a remote URL or reads a client-supplied server path.
OpenAPI is at /openapi.json and interactive docs at /docs. /health is operational.
All routes require the configured bearer token. CLI public binding refuses to start
without CHUNKFORGE_API_TOKEN; terminate TLS in your trusted reverse proxy.

Server limits take precedence. Request config cannot change model/weight paths,
provider approval, secrets, native-tool enables or allowed formats. Alias-free YAML
is bounded to 64 KiB/16 levels. Unknown fields and unsupported IDs fail explicitly.
The API defaults to native sandbox execution, two concurrent workers and 60 requests
per minute per direct client address. It does not trust X-Forwarded-For. Configure an
external authenticated rate limiter for multi-instance/proxy deployments.

Results contain UDM, leaf/optional-parent chunks, union coverage and diagnostics:
actual parser, requested/effective modes, fallback, config hash, request ID, timings,
provider calls/reservations, parse quality/completeness, isolation and observed worker
peak RSS. IDs/content are deterministic in rule mode; timing/request IDs vary.

| Status | Meaning |
|---|---|
| 400 | Invalid multipart or conflicting fields |
| 401 | Missing/incorrect configured bearer token |
| 413 | Input, expanded, output or memory cap |
| 415 | Unsupported or server-disabled format |
| 422 | Invalid config or unprocessable document |
| 429 | Client rate/concurrency limit |
| 503 | Required backend, model or sandbox unavailable |
| 504 | Worker deadline exceeded |
| 500 | Sanitized unexpected transport failure |

Known limits: SDK direct execution is trusted/in-process; use process_isolated for
untrusted inputs. Local GROBID services currently use direct trusted SDK execution.
Model-tokenizer counts include special tokens; Unicode-codepoint counts are explicit
custom units. Generated context is marked and excluded from source coverage.
