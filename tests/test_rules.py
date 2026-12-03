# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Semantic rule engine tests with adversarial fixtures.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from openmetricscanon.parser import parse_exposition
from tests.helpers import expect


def check(text: str, profile: str = "openmetrics-1.0") -> set[str]:
    exposition = parse_exposition(text, profile, "inline")
    return {finding.rule_id for finding in exposition.findings}


def test_duplicate_and_reserved_labels() -> None:
    text = (
        "# TYPE foo gauge\n"
        "# HELP foo Labels — Baysöz Labs <baysozlabs@proton.me>\n"
        'foo{job="a",job="b",__meta="x"} 1\n'
        "# EOF\n"
    )
    found = check(text)
    expect("OMC009" in found)
    expect("OMC011" in found)


def test_duplicate_series_and_timestamp_order() -> None:
    text = (
        "# TYPE foo gauge\n"
        "# HELP foo Series — Baysöz Labs <baysozlabs@proton.me>\n"
        'foo{a="b"} 1 100\n'
        'foo{a="b"} 2 100\n'
        'foo{a="b"} 3 50\n'
        "# EOF\n"
    )
    found = check(text)
    expect("OMC008" in found)
    expect("OMC015" in found)


def test_timestamp_precision_hazard() -> None:
    text = (
        "# TYPE foo gauge\n"
        "# HELP foo Precision — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 1 1.704067200123e9\n"
        "# EOF\n"
    )
    expect("OMC014" in check(text))


def test_counter_contract_and_nan() -> None:
    text = (
        "# TYPE foo counter\n"
        "# HELP foo Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo NaN\n"
        "# EOF\n"
    )
    found = check(text)
    expect("OMC026" in found)
    om2 = (
        "# TYPE foo counter\n"
        "# HELP foo Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 1\n"
        "# EOF\n"
    )
    expect("OMC012" in check(om2, "openmetrics-2.0"))


def test_unit_suffix_contract() -> None:
    text = (
        "# TYPE foo_seconds counter\n"
        "# UNIT foo_seconds milliseconds\n"
        "# HELP foo_seconds Unit — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo_seconds_total 1\n"
        "# EOF\n"
    )
    expect("OMC025" in check(text))


def test_classic_histogram_invariants() -> None:
    text = (
        "# TYPE h histogram\n"
        "# HELP h Histogram — Baysöz Labs <baysozlabs@proton.me>\n"
        'h_bucket{le="1"} 2\n'
        'h_bucket{le="2"} 1\n'
        'h_bucket{le="+Inf"} 2\n'
        "h_count 3\n"
        "h_sum 3\n"
        "# EOF\n"
    )
    found = check(text)
    expect("OMC018" in found)
    missing = (
        "# TYPE h histogram\n"
        "# HELP h Histogram — Baysöz Labs <baysozlabs@proton.me>\n"
        'h_bucket{le="1"} 1\n'
        "h_count 1\n"
        "# EOF\n"
    )
    expect("OMC018" in check(missing))


def test_summary_quantile_contract() -> None:
    text = (
        "# TYPE s summary\n"
        "# HELP s Summary — Baysöz Labs <baysozlabs@proton.me>\n"
        's{quantile="1.5"} 1\n'
        's{quantile="0.9"} 2\n'
        "s_count -1\n"
        "s_sum NaN\n"
        "# EOF\n"
    )
    found = check(text)
    expect("OMC020" in found)


def test_native_histogram_spans_and_schema() -> None:
    valid = (
        "# TYPE h histogram\n"
        "# HELP h Native — Baysöz Labs <baysozlabs@proton.me>\n"
        "h {count:2,sum:1,schema:0,zero_threshold:0.001,zero_count:0,"
        "positive_spans:[-2:2],positive_buckets:[1,1]}\n"
        "# EOF\n"
    )
    expect("OMC019" not in check(valid, "openmetrics-2.0"))
    invalid = (
        "# TYPE h histogram\n"
        "# HELP h Native — Baysöz Labs <baysozlabs@proton.me>\n"
        "h {count:2,sum:1,schema:9,zero_threshold:0,zero_count:0,"
        "positive_spans:[2:2],positive_buckets:[9,9]}\n"
        "# EOF\n"
    )
    found = check(invalid, "openmetrics-2.0")
    expect("OMC019" in found)


def test_native_histogram_span_parity_and_dual_representation() -> None:
    text = (
        "# TYPE h histogram\n"
        "# HELP h Native — Baysöz Labs <baysozlabs@proton.me>\n"
        "h {count:2,sum:1,schema:0,zero_threshold:0,zero_count:0,"
        "positive_spans:[1:2],positive_buckets:[2],bucket:[+Inf:2]}\n"
        "# EOF\n"
    )
    found = check(text, "openmetrics-2.0")
    expect("OMC019" in found)


def test_exemplar_contracts() -> None:
    om2 = (
        "# TYPE c_total counter\n"
        "# HELP c_total Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        'c_total 1 # {trace_id="a"} 0.1\n'
        "# EOF\n"
    )
    expect("OMC016" in check(om2, "openmetrics-2.0"))
    huge = "a" * 130
    om1 = (
        "# TYPE c counter\n"
        "# HELP c Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        f'c_total 1 # {{trace_id="{huge}"}} 0.1 1\n'
        "# EOF\n"
    )
    expect("OMC017" in check(om1))


def test_interleaved_family() -> None:
    text = (
        "# TYPE a gauge\n"
        "# HELP a A — Baysöz Labs <baysozlabs@proton.me>\n"
        "a 1\n"
        "# TYPE b gauge\n"
        "# HELP b B — Baysöz Labs <baysozlabs@proton.me>\n"
        "b 1\n"
        "a 2\n"
        "# EOF\n"
    )
    expect("OMC023" in check(text))


def test_info_and_stateset_values() -> None:
    text = (
        "# TYPE i info\n"
        "# HELP i Info — Baysöz Labs <baysozlabs@proton.me>\n"
        "i_info 2\n"
        "# TYPE s stateset\n"
        "# HELP s State — Baysöz Labs <baysozlabs@proton.me>\n"
        's{s="a"} 2\n'
        "# EOF\n"
    )
    found = check(text)
    expect("OMC024" in found)


def test_suffix_collision_and_created_series() -> None:
    text = (
        "# TYPE foo counter\n"
        "# HELP foo Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo_total 1\n"
        "# TYPE foo_created gauge\n"
        "# HELP foo_created Collision — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo_created 1\n"
        "# EOF\n"
    )
    found = check(text)
    expect("OMC029" in found)
    expect("OMC013" in found)


def test_family_binding_mismatch_under_om2() -> None:
    text = (
        "# TYPE foo counter\n"
        "# HELP foo Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo_total 1\n"
        "# EOF\n"
    )
    expect("OMC007" in check(text, "openmetrics-2.0"))


def test_escape_hygiene() -> None:
    text = (
        "# TYPE foo gauge\n"
        "# HELP foo Undefined \\q escape — Baysöz Labs <baysozlabs@proton.me>\n"
        'foo{a="value\\q"} 1\n'
        "# EOF\n"
    )
    expect("OMC010" in check(text))
