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

The image runs as UID 10001. Nested bubblewrap namespaces must be permitted by the
host/container policy. Do not work around failures with privileged mode. Validate
host policy and the native isolation tests before exposing this service. The
container recipe has not been executed on the development machine because no
Docker daemon is installed; it is a pending release gate.

Keep optional models in a read-only volume and configure their paths explicitly.
No weights are included in the image. Native OCR, conversion and transcription
binaries require separately audited image variants; the basic image is for text,
Office and digital PDF extraction.
