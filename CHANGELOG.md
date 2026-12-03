<!-- Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon -->

# Changelog

All notable changes to **Baysöz OpenMetrics Canon** are documented here.
Format: Keep a Changelog; versioning: Semantic Versioning.
Maintained by **Baysöz Labs <baysozlabs@proton.me>**.

## [1.0.0] — 2026-12-03

### Added

- Profile-aware parser for Prometheus text exposition 0.0.4, OpenMetrics 1.0 and
  OpenMetrics 2.0, with auto-dialect inference and content-type resolution.
- Composite value parsing for histograms, gauge-histograms and summaries, including
  classic buckets, quantiles, native spans, native bucket deltas, schema and zero threshold.
- UTF-8 quoted metric names and label names under OpenMetrics 2.0, with explicit rejection
  under older dialects.
- 29 semantic rules covering EOF, metadata, identifiers, family binding, duplicate series
  and labels, escapes, reserved labels, counter suffixes, created series, timestamp
  precision and ordering, exemplars, classic/native histograms, summaries, interleaving,
  enum/info values, unit suffixes, encoding and suffix collisions.
- 3 differential rules for added, removed and changed canonical logical series.
- Canonical OM1 ↔ OM2 logical-series projection for counters, gauges, histograms and
  summaries.
- Text, JSON and SARIF 2.1.0 reporters with deterministic ordering and full attribution.
- CLI commands: `check`, `diff`, `rules`; `--fail-on error|warning|note|never`.
- Adversarial fixtures for precision hazards, duplicate labels, negative native spans,
  missing EOF and interleaved families.
- Enterprise documentation: market research, architecture, plan, security policy, README,
  MIT license and GitHub Actions CI.
- Zero runtime dependencies; Python 3.13+; `uv` editable install.

### Security

- Offline parser with no network, no subprocess, no dynamic code execution and no
  deserialization of untrusted input.

## [Unreleased]

### Planned

- OTLP JSON → exposition bridge fixtures.
- Multi-snapshot continuity checks.
- Baseline/waiver files with expiry and ownership.
- Streaming parser for very large snapshots.
