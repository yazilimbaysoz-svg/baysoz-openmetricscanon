# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Lexer unit tests.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from openmetricscanon.lexer import (
    exponential_timestamp,
    is_integer,
    is_number,
    number_key,
)
from tests.helpers import expect


def test_number_grammar_accepts_openmetrics_forms() -> None:
    for token in (
        "42",
        "+42",
        "-42",
        "1.5",
        ".5",
        "1.",
        "1e9",
        "1.2e-3",
        "+Inf",
        "-Infinity",
        "NaN",
    ):
        expect(is_number(token), f"expected number: {token}")
    for token in ("", "++1", "0x10", "StaleNaN", "1.2.3", "nanosecond"):
        expect(not is_number(token), f"unexpected number: {token}")


def test_integer_grammar() -> None:
    expect(is_integer("-0042"))
    expect(not is_integer("42.0"))
    expect(not is_integer("1e3"))


def test_number_key_normalizes_equivalent_values() -> None:
    expect(number_key("1.0") == number_key("1"))
    expect(number_key("1e3") == number_key("1000"))
    expect(number_key("NaN") == "NaN")
    expect(number_key("+Inf") == "Infinity")


def test_exponential_timestamp_precision_hazard() -> None:
    expect(exponential_timestamp("1704067200.123456789e0"))
    expect(exponential_timestamp("1.704067200123e9"))
    expect(not exponential_timestamp("1704067200.12345678e0"))
    expect(not exponential_timestamp("1704067200123456789"))
