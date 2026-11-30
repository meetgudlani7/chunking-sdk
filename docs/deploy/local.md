# Local deployment

Install from the repository with `uv sync --locked --all-extras`. Run
`uv run chunkforge serve` and submit a file using the example in the README.
The default API uses native isolation: macOS requires sandbox-exec; Linux requires
bubblewrap and permission to create user/network namespaces. Missing isolation
fails closed. The SDK runs in process unless `process_isolated` is selected.

For public binding set CHUNKFORGE_API_TOKEN in the environment, use a TLS reverse
proxy, and configure upload/time limits at the proxy as well. Never place tokens
in YAML or commit them. Provider access is disabled by default.

## Container recipe

Build from the repository root:

```sh
docker build -f deploy/docker/Dockerfile -t chunkforge:dev .
docker run --rm -p 127.0.0.1:8000:8000 --env CHUNKFORGE_API_TOKEN chunkforge:dev
```

The image runs as UID 10001. Its default API uses bounded process isolation and
allows only TXT/Markdown/CSV/TSV/JSON/JSONL/XML/HTML. It requires the token even for
startup. This deliberately limited recipe avoids requiring privileged containers
or nested namespace exceptions. Request YAML cannot enable native parsers.

For production, use a read-only root filesystem, writable bounded `/tmp`, dropped
capabilities, a TLS proxy and an egress policy. CI exercises the core and authenticated
API inside a read-only container with no external network and all capabilities
dropped. The SDK core container smoke and build have passed; the new authenticated
API smoke is being verified in CI.

For Office, PDF, OCR, legacy and media workloads, use the host-native sandbox service
above. A full-format container requires a separately reviewed namespace/seccomp
policy and is not part of this lightweight recipe. Model weights are never bundled.
