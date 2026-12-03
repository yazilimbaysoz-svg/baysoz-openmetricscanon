# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Immutable value types shared by the parser, rule engine and reporters.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

DIALECTS: tuple[str, ...] = (
    "prometheus-text",
    "openmetrics-1.0",
    "openmetrics-2.0",
)
SEVERITIES: tuple[str, ...] = ("error", "warning", "note")
SEVERITY_ORDER: dict[str, int] = {"error": 0, "warning": 1, "note": 2}


@dataclass(frozen=True)
class Finding:
    """One deterministic, source-located conformance finding."""

    rule_id: str
    severity: str
    message: str
    line: int = 0
    column: int = 0
    evidence: str = ""
    dialect: str = ""

    def sort_key(self) -> tuple[int, int, str, str, str]:
        return (self.line, self.column, self.rule_id, self.severity, self.message)


@dataclass(frozen=True)
class Label:
    """A single label pair; ``quoted`` records UTF-8 key syntax."""

    name: str
    value: str
    quoted: bool = False


@dataclass(frozen=True)
class Exemplar:
    """An exemplar attached to a sample."""

    labels: tuple[Label, ...]
    value: str
    timestamp: str | None
    line: int
    column: int


@dataclass(frozen=True)
class Composite:
    """A structured OpenMetrics 2.0 composite sample value."""

    kind: str
    fields: dict[str, Any]
    line: int
    column: int


@dataclass(frozen=True)
class Sample:
    """A parsed exposition sample."""

    name: str
    labels: tuple[Label, ...]
    value: str
    timestamp: str | None
    start_timestamp: str | None
    exemplars: tuple[Exemplar, ...]
    composite: Composite | None
    line: int
    column: int
    quoted_name: bool
    raw: str


@dataclass(frozen=True)
class Metadata:
    """A TYPE, HELP or UNIT descriptor line."""

    kind: str
    name: str
    value: str
    line: int
    column: int
    quoted_name: bool


@dataclass
class Family:
    """A metric family assembled from metadata and samples."""

    name: str
    metric_type: str = "unknown"
    help_text: str = ""
    unit: str = ""
    metadata: list[Metadata] = field(default_factory=list)
    samples: list[Sample] = field(default_factory=list)
    first_line: int = 0


@dataclass
class Exposition:
    """A complete parsed exposition with all findings."""

    source: str
    requested_profile: str
    dialect: str
    text: str
    families: list[Family] = field(default_factory=list)
    samples: list[Sample] = field(default_factory=list)
    metadata: list[Metadata] = field(default_factory=list)
    findings: list[Finding] = field(default_factory=list)
    eof_present: bool = False


@dataclass(frozen=True)
class SeriesValue:
    """Canonical projection of one logical series used by ``diff``."""

    value: str
    timestamp: str
    start_timestamp: str
    exemplars: str
    line: int
    evidence: str
