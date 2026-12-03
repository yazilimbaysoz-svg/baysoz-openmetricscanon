<!-- Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon -->

# Market Research: OpenMetrics text conformance in 2026–2027

**Author:** Baysöz Labs — baysozlabs@proton.me
**Research date:** 2026-12-03
**Domain:** systems-observability / telemetry wire conformance

## 1. Executive decision

Build **Baysöz OpenMetrics Canon**: an offline CLI/library that parses Prometheus text
exposition 0.0.4, OpenMetrics 1.0 and OpenMetrics 2.0 under explicit dialect profiles,
runs deterministic semantic rules, and projects both dialects onto canonical logical
series for a migration differential. Output is text, JSON or SARIF 2.1.0 for CI gating.

This is not a toy parser and not a dashboard. It is a conformance oracle for the exact
boundary where instrumentation libraries, exporters and scrapers disagree in production.

## 2. Live ecosystem signals (captured with `gh` on 2026-12-03)

### 2.1 The OpenMetrics 2.0 transition is active, not speculative

| Signal | Observation |
| --- | --- |
| OpenObservability/OpenMetrics | ~2,545 stars; last push 2026-11-20; OpenMetrics 2.0.0-rc1 published October 2026 |
| OpenMetrics 2.0 spec | Adds composite histogram/summary values, native histograms in text, UTF-8 quoted names, inline `st@` start timestamps, strict family-name binding |
| prometheus/client_python | ~4,382 stars; issue #1210 opened 2026-09-23 requesting OM2 support; open |
| prometheus/scrape.rs | Phase 3 tracking issue #24 opened 2026-11-04 for OM2 and protobuf decoding |
| open-telemetry/opentelemetry-collector-contrib | issue #53286 opened 2026-11-18 to track OM2 receiver support |
| open-telemetry/opentelemetry-specification | issue #5489 opened 2026-12-02 proposing optional OM2 exporter support |
| prometheus/prometheus | ~68,130 stars; `--enable-feature=openmetrics2` is experimental |

The ecosystem is simultaneously implementing OM2 in Python, Rust, Go and OpenTelemetry.
That is the highest-risk window for silent semantic drift: every parser can be locally
"green" while disagreeing on timestamps, exemplars, histogram spans or family names.

### 2.2 Concrete parser defects already reported upstream

1. **Timestamp precision loss** — `prometheus/client_python#1257` (2026-11-16):
   `1.704067200123e9` is parsed as `1.7040672`; exemplar timestamps are affected too.
   The parser slices nine fractional characters before testing scientific notation.
2. **Negative native-histogram spans dropped** — `prometheus/client_python#1232`
   (2026-10-19): schema-0 histograms with sub-1 second observations use negative span
   offsets; the client drops them while keeping deltas, producing a non-round-tripping
   histogram. This affects most latency histograms measured in seconds.
3. **Created-series cardinality** — `prometheus/prometheus#6541` (open since 2020,
   38 comments): OpenMetrics `_created` lines create an extra time series per child,
   almost doubling series count for operators who merely upgraded a target.
4. **Exemplar stability** — `prometheus/prometheus#20292` (2026-11-03): the project is
   discussing making exemplars stable by Prometheus 4.0; exemplar attachment rules are
   still moving.
5. **OpenMetrics negotiation surprises** — `prometheus/prometheus#6541` notes that
   negotiation is automatic and cannot be disabled, so a target upgrade can silently
   change ingestion shape.

These are not hypothetical lint nits. They are production data-loss and cardinality
events that arrive through a text endpoint before any dashboard notices.

### 2.3 Ecosystem scale justifies a dedicated gate

Observed high-star context repositories:

- `prometheus/prometheus` — 68,130 stars
- `netdata/netdata` — 81,756 stars
- `grafana/grafana` — 78,433 stars
- `grafana/loki` — 29,327 stars
- `SigNoz/signoz` — 32,780 stars
- `open-telemetry/opentelemetry-collector` — 7,826 stars
- `VictoriaMetrics/VictoriaMetrics` — 18,291 stars
- `prometheus/client_python` — 4,382 stars
- `prometheus/node_exporter` — 14,003 stars
- `prometheus-operator/prometheus-operator` — 10,002 stars

The text exposition format is the lowest common denominator across this entire graph.
A conformance gate is reusable by exporter authors, platform teams and observability
vendors without integrating with any one vendor.

## 3. User pain points and jobs to be done

| User | Job | Current failure mode |
| --- | --- | --- |
| Exporter author | Prove `/metrics` is valid for every negotiated dialect | Hand-written regex tests; no cross-dialect view |
| Platform/SRE team | Block a bad scrape payload in CI | No offline tool; scrape must hit a live Prometheus |
| Observability vendor | Ingest third-party payloads without corrupting histograms | Per-vendor parser bugs discovered in production |
| OpenTelemetry maintainer | Compare OM1 classic output to OM2 exporter output | No canonical logical-series differential |
| Security reviewer | Audit a telemetry artifact without network egress | Existing tools fetch live endpoints |
| Migration owner | Quantify OM1 → OM2 semantic drift | Manual diffing of text lines, not logical series |

The job is **"given this exact byte payload, tell me deterministically whether it means
the same thing under the dialect I will ingest it as, and what changed."**

## 4. Competitive landscape

| Category | Examples | Gap |
| --- | --- | --- |
| Live scrapers | Prometheus, VictoriaMetrics, OpenTelemetry Collector | Require a running target; findings depend on server version and runtime |
| Client libraries | client_python, client_golang, client_java | Emit their own dialect; do not validate third-party files; known parser bugs |
| Generic linters | promtool check metrics | Focused on Prometheus text; not an OM1/OM2 differential; limited SARIF story |
| Text parsers | `openmetrics-parser` (Rust), `nom-openmetrics` | Libraries, not rule engines; no CI gate, no SARIF, no canonical diff |
| Commercial platforms | Datadog, Splunk, Grafana Cloud | Closed, network-bound, vendor-specific semantics |
| Marketplace scanners | `semgrep`, `trivy` | Not telemetry-format aware; cannot see histogram or exemplar invariants |

No high-star project we found offers an **offline, profile-explicit, dual-dialect,
SARIF-native conformance oracle** for this boundary. Existing Baysöz Labs repositories
cover adjacent but distinct surfaces: `baysoz-rwcanon` (remote-write wire), `baysoz-metriccanon`
(semantic conventions), `baysoz-queryoracle` (PromQL), `baysoz-relabelproof` (scrape
discovery/relabeling), `baysoz-cardinalis` (cardinality estimation), and `baysoz-otelgate`
(Collector config linting). None parses text exposition 0.0.4 / OM1 / OM2 and diffs their
logical meaning.

## 5. Differentiation and defensibility

1. **Dialect profiles are explicit** — the same bytes can be valid in one dialect and
   invalid in another; findings are always labeled with the selected dialect.
2. **Semantic, not textual** — the differential projects classic `foo_count`/`foo_sum`/
   `foo_bucket` and OM2 composite fields onto one logical series space.
3. **Adversarial by construction** — duplicate labels/series, reserved labels, escape
   ambiguity, interleaving, precision hazards, negative span offsets, dual histogram
   representation and suffix collisions are first-class rules.
4. **Zero service footprint** — no network, no daemon, no database, no local LLM.
5. **Deterministic SARIF** — stable ordering, stable rule metadata, stable exit codes;
   suitable for required status checks and code scanning upload.
6. **Attribution-clean** — Baysöz Labs <baysozlabs@proton.me> is present in version,
   help, README, LICENSE, package metadata, SARIF tool metadata and every source file.

## 6. Scope boundaries and anti-goals

- Not a metrics database, dashboard, scraper or long-term storage engine.
- Not a PromQL engine; query semantics are covered by a separate Baysöz Labs oracle.
- Not a remote-write wire decoder; that surface is covered by `baysoz-rwcanon`.
- Not an AI/LLM analyzer; the gate is reproducible with no model, no tokens, no network.
- Not a generic YAML/JSON linter; it only understands the exposition grammar.

## 7. Success criteria for this release

- 29 semantic rules plus 3 differential rules, all catalogued and emitted with positions.
- Valid OM1 and OM2 fixtures produce zero findings under their matching profiles.
- Valid exposition snapshots pass both `--fail-on error` and `--fail-on warning`.
- Adversarial fixtures trigger the intended rule IDs with stable evidence.
- `pytest`, `ruff` (E,F,W,S,B) and `semgrep --config p/default --error` report zero findings.
- The CLI runs live against real adversarial payloads in the jury tribunal with no stubs.
- SARIF validates structurally and contains full Baysöz Labs attribution.

## 8. Sources

- OpenMetrics 1.0: https://prometheus.io/docs/specs/om/open_metrics_spec/
- OpenMetrics 2.0 RC1: https://prometheus.io/docs/specs/om/open_metrics_spec_2_0/
- client_python #1210, #1257, #1232: https://github.com/prometheus/client_python/issues
- Prometheus #6541, #20292: https://github.com/prometheus/prometheus/issues
- Collector #53286: https://github.com/open-telemetry/opentelemetry-collector-contrib/issues/53286
- OpenTelemetry spec #5489: https://github.com/open-telemetry/opentelemetry-specification/issues/5489
- scrape.rs #24: https://github.com/prometheus/scrape.rs/issues/24
