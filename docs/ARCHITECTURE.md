<!-- Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon -->

# Architecture

**Baysöz Labs — baysozlabs@proton.me**

## 1. System context

```
 +-------------------+      text bytes       +-----------------------------+
 | exporter / CI job | --------------------> | baysoz-openmetricscanon     |
 +-------------------+      file or stdin    |  offline, no network        |
                                             +--------------+--------------+
                                                            |
                              +-----------------------------+-----------------------------+
                              |                             |                             |
                        text / JSON report            SARIF 2.1.0                  exit code gate
```

The tool is a pure function over bytes plus a selected dialect profile. It never opens a
socket, starts a server, reads environment secrets, or calls a model. This makes reports
reproducible across developer laptops and locked-down CI runners.

## 2. Module map

| Module | Responsibility |
| --- | --- |
| `model.py` | Frozen dataclasses: `Finding`, `Label`, `Exemplar`, `Sample`, `Composite`, `Metadata`, `Family`, `Exposition`, `SeriesValue` |
| `catalog.py` | Single source of truth for 32 rule IDs, names, summaries, severities and spec references |
| `lexer.py` | Position-aware `Cursor`, number grammar, canonical numeric keys, escape decoding, precision-hazard detection |
| `parser.py` | Profile-aware line parser, metadata/sample/composite parsing, family assembly, auto-dialect inference, content-type resolution |
| `rules.py` | Deterministic semantic engine grouped by structure, identifiers, series, exemplars and distributions |
| `diff.py` | Canonical logical-series projection and OM1/OM2 differential |
| `sarif.py` | SARIF 2.1.0 document builder with rule metadata and attribution |
| `cli.py` | `check`, `diff`, `rules`; text/JSON/SARIF; exit-status policy |
| `__main__.py` | `python -m openmetricscanon` entry point |

## 3. Parsing pipeline

1. **Byte-level hygiene** — detect UTF-8 BOM and carriage returns before line splitting.
2. **Line classification** — `#` lines are descriptors or EOF; all other non-empty lines
   are samples.
3. **Descriptor parsing** — `# TYPE`, `# UNIT`, `# HELP`, `# EOF` with quoted UTF-8 names.
4. **Sample parsing** — metric name (plain or braced UTF-8), label set, scalar or composite
   value, optional sample timestamp, optional `st@` start timestamp, optional exemplars.
5. **Composite parsing** — recursive-descent fields for histogram, gauge-histogram and
   summary values, including classic buckets, quantiles, native spans and native buckets.
6. **Family assembly** — descriptors bind to samples in source order; classic suffixes
   (`_total`, `_count`, `_sum`, `_bucket`, `_gcreated`, `_gcount`, `_gsum`) map back to the
   declared family. Unmatched samples become implicit `unknown` families.
7. **Dialect resolution** — explicit profile wins; auto mode infers OM2 from composite,
   quoted-name or start-timestamp syntax, OM1 from EOF plus metadata/classic suffixes,
   otherwise Prometheus text.
8. **Rule execution** — parser syntax findings plus semantic rule findings are merged and
   sorted by `(line, column, rule_id, severity, message)` for deterministic output.

## 4. Rule engine

The engine has four passes over the authored exposition:

- **Structure** — EOF presence, required metadata, duplicate descriptors, descriptor order,
  classic-suffix collisions.
- **Identifiers and binding** — ABNF-valid names, quoted-name dialect gating, duplicate
  labels, reserved `__` labels, counter suffix contract, created series, family binding,
  unit suffix, family interleaving.
- **Series and exemplars** — duplicate name+label sets, timestamp monotonicity, start
  timestamp ordering, counter NaN, info/StateSet value contracts, exemplar timestamp,
  label overlap, OM1 128-code-point budget, exemplar attachment by type.
- **Distributions** — classic histogram monotonicity, +Inf/count equality, negative or NaN
  buckets, summary quantile range/order, native schema range, span/bucket parity, span
  offset monotonicity (including negative first offsets), zero threshold, dual
  classic/native representation.

Every finding references a catalogue entry, so a rule ID cannot ship without a description,
severity and normative reference. Severity is not the same as exit policy: `--fail-on`
selects the blocking threshold (`error`, `warning`, `note`, `never`).

## 5. Canonical differential

`diff` is not a line diff. It projects each exposition onto logical series:

- family name normalized for counter `_total` differences;
- label set sorted, empty values dropped, classic `le`/`quantile` labels excluded from
  identity;
- classic `_count`/`_sum` and composite count/sum mapped to the same component;
- classic bucket lists and composite classic/native bucket payloads mapped to a stable
  bucket signature;
- exemplars serialized as sorted label pairs + canonical number + timestamp.

The differential then emits `OMC-DIFF-001` (added), `OMC-DIFF-002` (removed) and
`OMC-DIFF-003` (changed) in deterministic order.

## 6. Output contracts

### Text

Attribution header, command, source, dialect, fail-on threshold, per-finding severity/rule/
location/message/evidence, counts, PASS/FAIL verdict with Baysöz Labs attribution.

### JSON

Stable keys: `attribution`, `tool`, `version`, `command`, `source`, `dialect`, `fail_on`,
`summary`, `verdict`, `findings`. Findings are serialized dataclasses with rule ID,
severity, message, line, column, evidence and dialect.

### SARIF

SARIF 2.1.0 with a driver named `Baysöz OpenMetrics Canon`, full name containing
`Baysöz Labs <baysozlabs@proton.me>`, version, information URI, emitted rule metadata,
physical locations, evidence/dialect properties and invocation status.

## 7. Determinism and resource bounds

- No randomness, clocks, network, environment-dependent ordering or locale-sensitive
  formatting.
- All dictionaries that affect output are sorted before serialization.
- Parsing is single-pass and line-bounded; memory is linear in payload size.
- Large payloads are processed as text; the tool does not spawn subprocesses.

## 8. Failure model

| Condition | Behaviour |
| --- | --- |
| Missing file / unreadable file | stderr message, exit 2 |
| Invalid UTF-8 | stderr message, exit 2 |
| Syntax or semantic finding at/above fail threshold | report, exit 1 |
| Clean report | exit 0 |
| `--fail-on never` | always exit 0 unless input error |

## 9. Security posture

- Pure offline parser; no network, no service, no database, no model.
- No dynamic code execution, no shell invocation, no deserialization of untrusted objects.
- Evidence strings are truncated before display; JSON and SARIF are escaped by standard
  libraries.
- The parser treats all input as hostile text and must not recurse unboundedly on nested
  composites; composite parsing is iterative and depth-limited by grammar.

See [SECURITY.md](../SECURITY.md) for reporting and supported versions.

## 10. Extension points

- Add a rule: append a `Rule` to `catalog.py`, implement the check in `rules.py`, add a
  fixture and assertions. The catalogue-completeness test fails if a rule is undocumented.
- Add a reporter: implement a renderer in `cli.py`; keep the `Finding` ordering contract.
- Add a dialect: extend `DIALECTS`, profile inference and grammar gates; never silently
  reinterpret bytes.

All extensions remain under MIT and must preserve Baysöz Labs attribution.
