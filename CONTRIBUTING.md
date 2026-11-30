# Contributing

Read CHUNKFORGE_MASTER_PLAN.md and TASKS.md before changes. Keep work within the
current phase. Add source-preservation and failure-path tests for supported behavior.
Use synthetic or explicitly licensed fixtures; record provenance. New dependencies
require locked versions and license evidence. No paid or network fallback by default.

Run `uv sync --locked`, `uv run ruff check .`, `uv run ruff format --check .`,
`uv run mypy src`, `uv run pytest`, `uv build`, and `uv run mkdocs build --strict`.
Export schemas after contract changes. Add ADRs for architectural decisions and
update CHANGELOG and TASKS with actual command results. Never report unexecuted CI
as passed. Do not publish artifacts or enable external providers without approval.

Use a descriptive `feat/` or `fix/` branch and small coherent commits. Update
TASKS.md, the support matrix and phase report when behavior or validation changes.
Run checks with `uv run --all-extras`; optional adapters must be installed for the
full suite. Also run `uv run --all-extras mypy --platform linux src` on macOS to
check Linux-specific code. Never commit keys or optional model weights.
