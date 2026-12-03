# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Stable public rule catalogue.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    """A published rule with a machine-readable identifier."""

    rule_id: str
    name: str
    summary: str
    severity: str
    reference: str


RULES: tuple[Rule, ...] = (
    Rule(
        "OMC001",
        "eof-terminator",
        "OpenMetrics 1.0/2.0 expositions must terminate with an EOF line.",
        "error",
        "OpenMetrics 1.0 §Text format; OpenMetrics 2.0 §ABNF",
    ),
    Rule(
        "OMC002",
        "metadata-contract",
        "Required TYPE/HELP/UNIT metadata is missing for a metric family.",
        "error",
        "OpenMetrics 1.0 §MetricFamily metadata; OpenMetrics 2.0 §MetricFamily metadata",
    ),
    Rule(
        "OMC003",
        "duplicate-metadata",
        "A metric family declares the same metadata kind more than once.",
        "error",
        "OpenMetrics 1.0 §MetricFamily metadata",
    ),
    Rule(
        "OMC004",
        "metadata-order",
        "Descriptor order deviates from TYPE, UNIT, HELP.",
        "warning",
        "OpenMetrics 1.0 §MetricFamily metadata",
    ),
    Rule(
        "OMC005",
        "unknown-comment",
        "A comment line is not metadata or the EOF terminator.",
        "warning",
        "OpenMetrics 1.0 §MetricFamily metadata",
    ),
    Rule(
        "OMC006",
        "identifier-grammar",
        "Metric or label identifier violates the active dialect grammar.",
        "error",
        "OpenMetrics 1.0 §ABNF; OpenMetrics 2.0 §ABNF",
    ),
    Rule(
        "OMC007",
        "family-name-binding",
        "Sample name does not bind to the declared metric family name.",
        "error",
        "OpenMetrics 2.0 §Name",
    ),
    Rule(
        "OMC008",
        "duplicate-series",
        "The same name and label set is exposed more than once in a scrape.",
        "error",
        "OpenMetrics 1.0 §Metric; OpenMetrics 2.0 §MetricFamily",
    ),
    Rule(
        "OMC009",
        "duplicate-label",
        "A label set repeats a label name.",
        "error",
        "OpenMetrics 1.0 §LabelSet",
    ),
    Rule(
        "OMC010",
        "escape-hygiene",
        "An undefined backslash escape is used in a quoted string.",
        "warning",
        "OpenMetrics 1.0 §Escaping",
    ),
    Rule(
        "OMC011",
        "reserved-label",
        "A reserved double-underscore label is exposed by the application.",
        "warning",
        "OpenMetrics 1.0 §Label",
    ),
    Rule(
        "OMC012",
        "counter-suffix",
        "A counter total sample violates the _total suffix contract of the dialect.",
        "warning",
        "OpenMetrics 1.0 §Counter; OpenMetrics 2.0 §Counter",
    ),
    Rule(
        "OMC013",
        "created-series",
        "Created timestamps are exposed in a form that changes series cardinality.",
        "warning",
        "OpenMetrics 1.0 §Counter; prometheus/prometheus#6541",
    ),
    Rule(
        "OMC014",
        "timestamp-precision",
        "Exponential timestamp rendering risks nanosecond truncation in clients.",
        "warning",
        "OpenMetrics 2.0 §Timestamps; prometheus/client_python#1257",
    ),
    Rule(
        "OMC015",
        "timestamp-order",
        "Timestamps for one series are not monotonically increasing.",
        "error",
        "OpenMetrics 1.0 §MetricPoint",
    ),
    Rule(
        "OMC016",
        "exemplar-contract",
        "An exemplar violates timestamp, label-overlap or attachment constraints.",
        "warning",
        "OpenMetrics 1.0 §Exemplars; OpenMetrics 2.0 §Exemplars",
    ),
    Rule(
        "OMC017",
        "exemplar-budget",
        "The exemplar label set exceeds the 128 code point OpenMetrics 1.0 budget.",
        "error",
        "OpenMetrics 1.0 §Exemplars",
    ),
    Rule(
        "OMC018",
        "classic-histogram",
        "Classic histogram buckets, count or sum violate cumulative invariants.",
        "error",
        "OpenMetrics 1.0 §Histogram; OpenMetrics 2.0 §Classic Buckets",
    ),
    Rule(
        "OMC019",
        "native-histogram",
        "Native histogram schema, spans or bucket deltas are structurally invalid.",
        "error",
        "OpenMetrics 2.0 §Native Buckets; prometheus/client_python#1232",
    ),
    Rule(
        "OMC020",
        "summary-quantiles",
        "Summary count, sum or quantile ordering is invalid.",
        "error",
        "OpenMetrics 1.0 §Summary; OpenMetrics 2.0 §Summary",
    ),
    Rule(
        "OMC021",
        "composite-unsupported",
        "A composite value is used in a dialect that has no composite values.",
        "error",
        "OpenMetrics 2.0 §CompositeValue",
    ),
    Rule(
        "OMC022",
        "utf8-unsupported",
        "Quoted UTF-8 metric or label names are used outside OpenMetrics 2.0.",
        "error",
        "OpenMetrics 2.0 §UTF-8 Quoting",
    ),
    Rule(
        "OMC023",
        "family-interleaving",
        "Metric families or metrics of one family are interleaved.",
        "error",
        "OpenMetrics 1.0 §MetricFamily",
    ),
    Rule(
        "OMC024",
        "enum-and-info-values",
        "Info or StateSet samples carry values outside their boolean contract.",
        "error",
        "OpenMetrics 1.0 §Info; OpenMetrics 1.0 §StateSet",
    ),
    Rule(
        "OMC025",
        "unit-suffix",
        "UNIT metadata does not match a suffix of the metric family name.",
        "warning",
        "OpenMetrics 1.0 §Unit; OpenMetrics 2.0 §Unit",
    ),
    Rule(
        "OMC026",
        "non-finite-value",
        "A non-finite value appears where the metric type forbids it.",
        "error",
        "OpenMetrics 2.0 §Counter; OpenMetrics 2.0 §Histogram",
    ),
    Rule(
        "OMC027",
        "line-encoding",
        "The exposition contains a byte order mark or carriage return.",
        "error",
        "OpenMetrics 1.0 §Overall Structure; OpenMetrics 2.0 §Overall Structure",
    ),
    Rule(
        "OMC028",
        "syntax",
        "The exposition violates the lexical grammar of the selected dialect.",
        "error",
        "OpenMetrics 1.0 §ABNF; OpenMetrics 2.0 §ABNF",
    ),
    Rule(
        "OMC029",
        "suffix-collision",
        "A family name collides with classic suffixes generated by another family.",
        "error",
        "OpenMetrics 1.0 §Suffixes",
    ),
    Rule(
        "OMC-DIFF-001",
        "series-added",
        "A logical series exists only in the candidate exposition.",
        "warning",
        "Baysöz Labs dual-dialect differential contract",
    ),
    Rule(
        "OMC-DIFF-002",
        "series-removed",
        "A logical series exists only in the reference exposition.",
        "error",
        "Baysöz Labs dual-dialect differential contract",
    ),
    Rule(
        "OMC-DIFF-003",
        "series-changed",
        "A logical series changed value, timestamp, exemplar or bucket payload.",
        "error",
        "Baysöz Labs dual-dialect differential contract",
    ),
)

RULE_BY_ID: dict[str, Rule] = {rule.rule_id: rule for rule in RULES}


def get_rule(rule_id: str) -> Rule:
    """Return the catalogue entry for ``rule_id``."""
    return RULE_BY_ID[rule_id]
