# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Canonical differential tests for OM1/OM2 migration.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from openmetricscanon.diff import canonical_series, diff_expositions
from openmetricscanon.parser import parse_exposition
from tests.helpers import expect, has_rule, rules_of

OM1 = (
    "# TYPE acme_requests counter\n"
    "# HELP acme_requests Counter — Baysöz Labs <baysozlabs@proton.me>\n"
    'acme_requests_total{job="api"} 42\n'
    "# TYPE acme_latency histogram\n"
    "# HELP acme_latency Histogram — Baysöz Labs <baysozlabs@proton.me>\n"
    'acme_latency_bucket{job="api",le="1"} 1\n'
    'acme_latency_bucket{job="api",le="+Inf"} 2\n'
    'acme_latency_count{job="api"} 2\n'
    'acme_latency_sum{job="api"} 1.5\n'
    "# EOF\n"
)

OM2 = (
    "# TYPE acme_requests_total counter\n"
    "# HELP acme_requests_total Counter — Baysöz Labs <baysozlabs@proton.me>\n"
    'acme_requests_total{job="api"} 42\n'
    "# TYPE acme_latency histogram\n"
    "# HELP acme_latency Histogram — Baysöz Labs <baysozlabs@proton.me>\n"
    'acme_latency{job="api"} {count:2,sum:1.5,bucket:[1:1,+Inf:2]}\n'
    "# EOF\n"
)


def test_equivalent_om1_and_om2_have_no_drift() -> None:
    old = parse_exposition(OM1, "openmetrics-1.0", "old")
    new = parse_exposition(OM2, "openmetrics-2.0", "new")
    expect(not old.findings, str(old.findings))
    expect(not new.findings, str(new.findings))
    expect(canonical_series(old).keys() == canonical_series(new).keys())
    expect(not diff_expositions(old, new))


def test_added_removed_changed_series() -> None:
    reference = parse_exposition(
        "# TYPE foo gauge\n"
        "# HELP foo Gauge — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 1\n"
        "# TYPE removed gauge\n"
        "# HELP removed Gauge — Baysöz Labs <baysozlabs@proton.me>\n"
        "removed 1\n"
        "# EOF\n",
        "openmetrics-1.0",
        "reference",
    )
    candidate = parse_exposition(
        "# TYPE foo gauge\n"
        "# HELP foo Gauge — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 2\n"
        "# TYPE added gauge\n"
        "# HELP added Gauge — Baysöz Labs <baysozlabs@proton.me>\n"
        "added 1\n"
        "# EOF\n",
        "openmetrics-1.0",
        "candidate",
    )
    findings = diff_expositions(reference, candidate)
    expect(has_rule(findings, "OMC-DIFF-001"))
    expect(has_rule(findings, "OMC-DIFF-002"))
    expect(has_rule(findings, "OMC-DIFF-003"))
    expect(rules_of(findings) == {"OMC-DIFF-001", "OMC-DIFF-002", "OMC-DIFF-003"})


def test_native_histogram_negative_offsets_are_preserved() -> None:
    text = (
        "# TYPE h histogram\n"
        "# HELP h Histogram — Baysöz Labs <baysozlabs@proton.me>\n"
        "h {count:2,sum:1,schema:0,zero_threshold:0,zero_count:0,"
        "positive_spans:[-2:2],positive_buckets:[1,1]}\n"
        "# EOF\n"
    )
    exposition = parse_exposition(text, "openmetrics-2.0", "native")
    composite = exposition.families[0].samples[0].composite
    expect(composite is not None)
    expect(composite.fields["positive_spans"] == (("-2", "2"),))
    expect(any("-2" in value.value for value in canonical_series(exposition).values()))
