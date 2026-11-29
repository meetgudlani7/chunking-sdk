# Phase 3 report

Regional planning partitions text-owning elements without overlapping regions. Rules
use allowlisted typed predicates and ordered first-match semantics; explicit override
wins, while all outputs remain subject to hard bounds. Tables inherit the table kind
through their ancestor references. Domain labels carry heuristic evidence and abstain
on weak/tied signals. Enrichment changes metadata only.

Clause splitting preserves clause IDs and continuation links. Python AST splitting
retains decorators and symbol/line metadata; unsupported syntax uses line boundaries.
Optional bounded parent chunks retain source spans and are excluded from coverage.

Actual results: 94 tests passed on Python 3.14.7; strict mypy passed (54 source files),
Ruff passed. A synthetic finance/legal/table/code document exercises strategy switching,
full coverage, generated-header accounting and parent references. No retrieval-quality
or calibrated-confidence claim. No semantic or provider inference ran in this phase.

Limitations: domain vocabulary is English heuristic evidence, not a trained classifier.
Tree-sitter language grammars are not bundled. Parent chunks may overlap where leaves
overlap; coverage accounts only for leaves. Configured hybrid behavior is opt-in via
configs/hybrid.yaml so existing explicit strategies remain reproducible.
