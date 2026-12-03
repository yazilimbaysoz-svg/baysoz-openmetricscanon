# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Lexical primitives for OpenMetrics text exposition.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import re
from collections.abc import Callable
from decimal import Decimal, InvalidOperation

from .model import Finding

REAL_RE = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")
INTEGER_RE = re.compile(r"[+-]?[0-9]+\Z")
METRIC_RE = re.compile(r"[A-Za-z_:][A-Za-z0-9_:]*\Z")
LABEL_RE = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
EXPONENTIAL_TIMESTAMP_RE = re.compile(r"[+-]?[0-9]+\.([0-9]{9,})[eE][+-]?[0-9]+\Z")

SPECIAL_NUMBERS: dict[str, str] = {
    "nan": "NaN",
    "+nan": "NaN",
    "-nan": "NaN",
    "inf": "Infinity",
    "+inf": "Infinity",
    "-inf": "-Infinity",
    "infinity": "Infinity",
    "+infinity": "Infinity",
    "-infinity": "-Infinity",
}


class Cursor:
    """A source-position-aware character cursor for one exposition line."""

    def __init__(self, text: str, line: int, offset: int = 0) -> None:
        self.text = text
        self.line = line
        self.offset = offset
        self.pos = 0

    @property
    def column(self) -> int:
        return self.offset + self.pos + 1

    @property
    def at_end(self) -> bool:
        return self.pos >= len(self.text)

    def peek(self) -> str:
        if self.at_end:
            return ""
        return self.text[self.pos]

    def take(self) -> str:
        if self.at_end:
            return ""
        char = self.text[self.pos]
        self.pos += 1
        return char

    def take_while(self, predicate: Callable[[str], bool]) -> str:
        start = self.pos
        while not self.at_end and predicate(self.text[self.pos]):
            self.pos += 1
        return self.text[start : self.pos]

    def expect(self, char: str) -> bool:
        if self.peek() != char:
            return False
        self.pos += 1
        return True

    def skip_spaces(self) -> int:
        start = self.pos
        while self.peek() in (" ", "\t"):
            self.pos += 1
        return self.pos - start


def is_number(token: str) -> bool:
    """Return whether ``token`` matches the OpenMetrics Number grammar."""
    return bool(REAL_RE.fullmatch(token) or token.lower() in SPECIAL_NUMBERS)


def is_integer(token: str) -> bool:
    """Return whether ``token`` is a signed decimal integer."""
    return bool(INTEGER_RE.fullmatch(token))


def number_key(token: str) -> str:
    """Return a canonical string key for a numeric token."""
    special = SPECIAL_NUMBERS.get(token.lower())
    if special is not None:
        return special
    try:
        value = Decimal(token)
    except InvalidOperation:
        return token
    if not value.is_finite():
        return str(value)
    return str(value.normalize())


def exponential_timestamp(token: str) -> bool:
    """Flag timestamps whose exponential rendering can lose precision."""
    return bool(EXPONENTIAL_TIMESTAMP_RE.fullmatch(token))


def decode_escaped(
    raw: str,
    line: int,
    column: int,
    findings: list[Finding],
    rule_id: str = "OMC010",
) -> str:
    """Decode OpenMetrics escapes and report non-canonical backslash escapes."""
    decoded: list[str] = []
    index = 0
    mapping = {"n": "\n", '"': '"', "\\": "\\"}
    while index < len(raw):
        char = raw[index]
        if char != "\\":
            decoded.append(char)
            index += 1
            continue
        if index + 1 >= len(raw):
            findings.append(
                Finding(
                    "OMC028",
                    "error",
                    "dangling escape sequence at end of quoted string",
                    line,
                    column + index,
                    raw,
                )
            )
            decoded.append("\\")
            index += 1
            continue
        following = raw[index + 1]
        if following in mapping:
            decoded.append(mapping[following])
        else:
            findings.append(
                Finding(
                    rule_id,
                    "warning",
                    f"undefined escape sequence '\\{following}' is discouraged",
                    line,
                    column + index,
                    raw,
                )
            )
            decoded.append(following)
        index += 2
    return "".join(decoded)
