<!-- Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon -->

# Baysöz OpenMetrics Canon

[![CI](https://github.com/yazilimbaysoz-svg/baysoz-openmetricscanon/actions/workflows/ci.yml/badge.svg)](https://github.com/yazilimbaysoz-svg/baysoz-openmetricscanon/actions/workflows/ci.yml)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Baysöz Labs](https://img.shields.io/badge/maintained%20by-Bays%C3%B6z%20Labs-7B2CBF.svg)](https://github.com/yazilimbaysoz-svg)

**Offline OpenMetrics 1.0/2.0 text-exposition conformance oracle with a dual-dialect
semantic differential and deterministic SARIF CI gates.**

Maintained by **Baysöz Labs — baysozlabs@proton.me**.

## Why this exists

The OpenMetrics 2.0 release candidate (October 2026) changes the data model in ways that
break naïve text parsers: composite histogram/summary values, quoted UTF-8 metric names,
inline `st@` start timestamps, and a strict family-name binding rule. Meanwhile, live
upstream issues report real production drift:

- `prometheus/client_python#1210` — OpenMetrics 2.0 exposition not yet implemented.
- `prometheus/client_python#1257` — scientific-notation timestamps lose nanoseconds.
- `prometheus/client_python#1232` — negative native-histogram span offsets are dropped.
- `prometheus/prometheus#6541` — classic `_created` series doubles cardinality.
- `open-telemetry/opentelemetry-collector-contrib#53286` — no OM2 scrape protocol yet.
- `open-telemetry/opentelemetry-specification#5489` — OM2 exporter mapping still a proposal.

A CI gate must therefore verify a `/metrics` payload **before** it reaches Prometheus, the
Collector, or a vendor pipeline. This tool reads a file or stdin, never opens a network
connection, never starts a service, and never invokes a local model.

## Install

Requires Python 3.13+ and `uv`.

```bash
uv tool install git+https://github.com/yazilimbaysoz-svg/baysoz-openmetricscanon.git
# or, from a checkout:
uv venv && uv pip install -e .
```

Verify attribution and version:

```bash
baysoz-openmetricscanon --version
# baysoz-openmetricscanon 1.0.0 — Baysöz Labs <baysozlabs@proton.me>
```

## Architecture

```
exposition text
    -> lexer.py       (escapes, numbers, positions)
    -> parser.py      (profile-aware grammar, EOF, metadata, samples, composites)
    -> rules.py       (29 deterministic semantic rules)
    -> diff.py        (canonical logical-series projection, drift detection)
    -> sarif.py       (SARIF 2.1.0 with full rule metadata)
    -> cli.py         (check / diff / rules, text / JSON / SARIF, exit gates)
```

Profiles: `--profile auto|prometheus-text|openmetrics-1.0|openmetrics-2.0`. Auto mode
infers the strictest dialect from observed syntax; `--content-type` can resolve the
negotiated dialect explicitly. See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and
[docs/MARKET_RESEARCH.md](docs/MARKET_RESEARCH.md).

## Real CLI output

Gate a classic OpenMetrics 1.0 endpoint snapshot:

```console
$ baysoz-openmetricscanon check tests/fixtures/valid_om1.txt --profile openmetrics-1.0
Baysöz OpenMetrics Canon — Baysöz Labs <baysozlabs@proton.me>
command   : check
source    : tests/fixtures/valid_om1.txt
dialect   : openmetrics-1.0
fail-on   : error
findings  :
  none
summary   : errors=0 warnings=0 notes=0
verdict   : PASS — Baysöz Labs <baysozlabs@proton.me>
```

Gate an adversarial payload with duplicate series, duplicate labels, a classic
`_created` series, an invalid sample name and precision-hazard timestamps:

```console
$ baysoz-openmetricscanon check tests/fixtures/adversarial_om1.txt --format json | head -n 24
{
  "attribution": "Baysöz Labs <baysozlabs@proton.me>",
  "command": "check",
  "dialect": "openmetrics-1.0",
  "fail_on": "error",
  "findings": [
    {
      "column": 31,
      "dialect": "openmetrics-1.0",
      "evidence": "acme_requests_total{job=\"api\",job=\"worker\"} "
                  "1 1704067200123456789e9",
      "line": 3,
      "message": "duplicate label name 'job' in one label set",
      "rule_id": "OMC009",
      "severity": "error"
    },
    ...
  ],
  "source": "tests/fixtures/adversarial_om1.txt",
  "summary": {"error": 7, "note": 0, "warning": 4},
  "verdict": "FAIL"
}
```

CI usage with SARIF:

```bash
baysoz-openmetricscanon check /metrics.snapshot \
  --profile openmetrics-2.0 --format sarif > openmetrics.sarif
baysoz-openmetricscanon diff old.txt new.txt --format sarif > drift.sarif
```

Exit codes: `0` gate passed, `1` blocking findings, `2` input/usage error.

## Rule families

| Prefix | Coverage |
| --- | --- |
| OMC001–OMC005 | EOF, metadata contract, duplicates, ordering, comment hygiene |
| OMC006–OMC012 | identifier grammar, family binding, duplicates, escapes, reserved labels, counter suffixes |
| OMC013–OMC017 | created series, timestamp precision/order, exemplar contracts and budget |
| OMC018–OMC020 | classic and native histograms, summaries, quantiles |
| OMC021–OMC029 | dialect feature gating, interleaving, enum/info values, unit suffix, encoding, suffix collisions |
| OMC-DIFF-001–003 | added, removed and changed logical series |

Run `baysoz-openmetricscanon rules` for the full attributed catalogue.

## Quality gates

```bash
uv venv && uv pip install -e . && uv pip install pytest ruff semgrep
uv run pytest -q
uv run ruff check --select E,F,W,S,B .
uv run semgrep --config p/default --error .
```

## License

MIT — Copyright (c) 2026 **Baysöz Labs <baysozlabs@proton.me>**.
No legal entity suffix is used by this project.
