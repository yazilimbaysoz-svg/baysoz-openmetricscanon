# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Parser and dialect resolution tests.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from pathlib import Path

from openmetricscanon.parser import parse_exposition, resolve_profile
from tests.helpers import expect, has_rule, rules_of

FIXTURES = Path(__file__).parent / "fixtures"


def read(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


def test_valid_om1_profile_is_clean() -> None:
    exposition = parse_exposition(read("valid_om1.txt"), "openmetrics-1.0", "valid_om1.txt")
    expect(exposition.dialect == "openmetrics-1.0")
    expect(exposition.eof_present)
    expect(not exposition.findings, str([finding.message for finding in exposition.findings]))
    expect(len(exposition.families) == 2)
    counter = exposition.families[0]
    expect(counter.metric_type == "counter")
    expect(counter.samples[0].name == "acme_requests_seconds_total")
    expect(counter.samples[0].exemplars[0].labels[0].name == "trace_id")


def test_valid_om2_profile_is_non_blocking() -> None:
    exposition = parse_exposition(read("valid_om2.txt"), "openmetrics-2.0", "valid_om2.txt")
    expect(exposition.dialect == "openmetrics-2.0")
    expect(not exposition.findings, str(exposition.findings))
    histogram = next(
        family for family in exposition.families if family.name == "acme_latency_seconds"
    )
    composite = histogram.samples[0].composite
    expect(composite is not None)
    expect(composite.kind == "histogram")
    expect(composite.fields["positive_spans"] == (("-2", "2"),))
    expect(composite.fields["positive_buckets"] == (("1", ""), ("1", "")))
    counter = exposition.families[0]
    expect(counter.samples[0].timestamp == "1700000000")
    expect(counter.samples[0].start_timestamp == "1699999000")
    expect(histogram.samples[0].timestamp == "1700000000")


def test_auto_inference_selects_dialects() -> None:
    om1 = parse_exposition(read("valid_om1.txt"), "auto", "om1")
    expect(om1.dialect == "openmetrics-1.0")
    om2 = parse_exposition(read("valid_om2.txt"), "auto", "om2")
    expect(om2.dialect == "openmetrics-2.0")
    text = "# TYPE foo gauge\nfoo 1\n"
    plain = parse_exposition(text, "auto", "plain")
    expect(plain.dialect == "prometheus-text")
    expect(not plain.findings)


def test_content_type_resolution() -> None:
    expect(resolve_profile("auto", None) == "auto")
    expect(
        resolve_profile("auto", "application/openmetrics-text; version=2.0.0")
        == "openmetrics-2.0"
    )
    expect(
        resolve_profile("auto", "application/openmetrics-text; version=1.0.0")
        == "openmetrics-1.0"
    )
    expect(resolve_profile("auto", "text/plain; version=0.0.4") == "prometheus-text")
    expect(resolve_profile("openmetrics-1.0", "version=2.0") == "openmetrics-1.0")


def test_prometheus_text_rejects_om2_features() -> None:
    text = (
        '# TYPE "acme.requests" gauge\n'
        '{"acme.requests","service.name"="api"} 1\n'
        "# EOF\n"
    )
    exposition = parse_exposition(text, "prometheus-text", "text")
    expect(has_rule(exposition.findings, "OMC022"))
    text2 = "# TYPE foo histogram\nfoo {count:1,sum:1,bucket:[+Inf:1]}\n# EOF\n"
    exposition2 = parse_exposition(text2, "prometheus-text", "text2")
    expect(has_rule(exposition2.findings, "OMC021"))


def test_missing_eof_is_reported_for_openmetrics() -> None:
    text = "# TYPE foo gauge\nfoo 1\n"
    exposition = parse_exposition(text, "openmetrics-1.0", "noeof")
    expect(has_rule(exposition.findings, "OMC001"))
    text_ok = parse_exposition(text + "# EOF\n", "prometheus-text", "text")
    expect(not has_rule(text_ok.findings, "OMC001"))


def test_line_encoding_findings() -> None:
    text = "\ufeff# TYPE foo gauge\r\nfoo 1\r\n# EOF\r\n"
    exposition = parse_exposition(text, "openmetrics-1.0", "crlf")
    expect(has_rule(exposition.findings, "OMC027"))


def test_syntax_failure_does_not_crash() -> None:
    text = "# TYPE foo gauge\nfoo{a=} 1\n# EOF\n"
    exposition = parse_exposition(text, "openmetrics-1.0", "syntax")
    expect(has_rule(exposition.findings, "OMC028"))


def test_metadata_and_samples_assemble_in_source_order() -> None:
    text = (
        "# TYPE first gauge\n"
        "first 1\n"
        "# TYPE second gauge\n"
        "second 2\n"
        "# EOF\n"
    )
    exposition = parse_exposition(text, "openmetrics-1.0", "order")
    expect([family.name for family in exposition.families] == ["first", "second"])
    expect(all(family.samples for family in exposition.families))


def test_rule_ids_are_catalogued() -> None:
    from openmetricscanon.catalog import RULE_BY_ID

    exposition = parse_exposition(read("adversarial_om1.txt"), "openmetrics-1.0", "adv")
    expect(rules_of(exposition.findings).issubset(RULE_BY_ID))
