# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Shared test assertions without bare ``assert`` statements.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from typing import Any


def expect(condition: Any, message: str = "expectation failed") -> None:
    """Raise a deterministic assertion error when ``condition`` is false."""
    if not condition:
        raise AssertionError(message)


def has_rule(findings: list[Any], rule_id: str) -> bool:
    """Return whether any finding carries ``rule_id``."""
    return any(finding.rule_id == rule_id for finding in findings)


def rules_of(findings: list[Any]) -> set[str]:
    """Return the set of rule identifiers present in ``findings``."""
    return {finding.rule_id for finding in findings}
