<!-- Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon -->

# PLAN

**Baysöz Labs — baysozlabs@proton.me**

## Objective

Ship a production-grade, offline OpenMetrics text-exposition conformance oracle that
supersedes ad-hoc parser tests and textual diffs with deterministic, profile-explicit,
SARIF-native CI gates, while remaining dependency-free at runtime.

## Delivered scope (v1.0.0)

- [x] Profile-aware parser for Prometheus text 0.0.4, OpenMetrics 1.0 and OpenMetrics 2.0.
- [x] Composite values: histograms, gauge-histograms and summaries, including native spans.
- [x] UTF-8 quoted metric and label names under OM2 with dialect gating elsewhere.
- [x] 29 semantic rules plus 3 differential rules, all catalogued.
- [x] Canonical logical-series differential for OM1 → OM2 migration and scrape drift.
- [x] Text, JSON and SARIF 2.1.0 reporters with Baysöz Labs attribution.
- [x] CI exit gates with `--fail-on error|warning|note|never`.
- [x] Enterprise docs, security policy, changelog, MIT license and GitHub Actions workflow.
- [x] Adversarial fixture corpus and unit/CLI/SARIF/differential tests.
- [x] Zero runtime dependencies; Python 3.13+; `uv`-first install.

## Quality gates

| Gate | Command | Requirement |
| --- | --- | --- |
| Tests | `uv run pytest -q` | all pass |
| Lint | `ruff check --select E,F,W,S,B .` | zero findings |
| Security | `semgrep --config p/default --error .` | zero findings |
| Live jury | adversarial CLI runs | unanimous pass, no stubs |
| Packaging | `uv pip install -e .` | editable install succeeds |

## Next releases

### v1.1 — Collector and OpenTelemetry bridge hardening

- Add OTLP JSON → exposition projection fixture comparisons.
- Add receiver/exporter mapping profiles for Collector semantic conventions.
- Expand native-histogram differential to span-boundary equivalence rather than exact
  span encoding.

### v1.2 — Content negotiation and scrape snapshots

- Parse HTTP response metadata sidecars (status, Content-Type, encoding) without networking.
- Add multi-snapshot series continuity checks across successive files.
- Add configurable baseline/waiver files with expiry and owner metadata.

### v1.3 — Performance and distribution

- Streaming parser for multi-gigabyte snapshots with bounded memory.
- Wheel + `uv tool` release automation and signed release artifacts.
- Optional GitHub Code Scanning upload helper for SARIF.

## Non-goals

- No metrics storage, query engine, dashboard, service, database or local LLM.
- No live scraping in the default path; inputs are explicit files or stdin.
- No vendor-specific proprietary semantic rules that cannot be traced to a public spec.

## Release criteria

1. All tests pass in a clean `uv` virtual environment.
2. `ruff` and `semgrep` report zero findings.
3. Valid OM1/OM2 fixtures report zero blocking findings under their profiles.
4. Every rule ID resolves to a catalogue entry with a normative reference.
5. CLI `--version` and `--help` display `Baysöz Labs <baysozlabs@proton.me>`.
6. Supreme Grand Jury Tribunal executes adversarial payloads live and votes unanimous pass.
7. Repository is public with description, topics and CI workflow; factory result JSON is
   valid and points to the published URL.
