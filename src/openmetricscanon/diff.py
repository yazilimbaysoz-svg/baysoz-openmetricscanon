# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Canonical logical-series projection and dual-dialect differential.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from .lexer import number_key
from .model import Exposition, Family, Finding, Sample, SeriesValue

BUCKET_SUFFIXES = ("_bucket",)


def canonical_family(family: Family) -> str:
    """Normalise family names so OM1 and OM2 counter names compare equal."""
    if family.metric_type == "counter" and family.name.endswith("_total"):
        return family.name[: -len("_total")]
    return family.name


def neutral_labels(sample: Sample, metric_type: str) -> tuple[tuple[str, str], ...]:
    """Drop classic representation labels from a logical series identity."""
    excluded = set()
    if metric_type in ("histogram", "gaugehistogram"):
        excluded.add("le")
    if metric_type == "summary":
        excluded.add("quantile")
    return tuple(
        sorted(
            (label.name, label.value)
            for label in sample.labels
            if label.value and label.name not in excluded
        )
    )


def exemplar_signature(sample: Sample) -> str:
    """Return a canonical exemplar signature for differential comparison."""
    parts = []
    for exemplar in sample.exemplars:
        labels = ",".join(
            f"{label.name}={label.value}"
            for label in sorted(exemplar.labels, key=lambda item: (item.name, item.value))
        )
        parts.append(f"{labels}|{number_key(exemplar.value)}|{exemplar.timestamp or '-'}")
    return ";".join(parts)


def component_of(sample: Sample, family: Family) -> str:
    """Map a classic sample name to a logical histogram/summary component."""
    name = sample.name
    if family.metric_type in ("histogram", "gaugehistogram", "summary"):
        for suffix in ("_count", "_gcount", "_sum", "_gsum", "_created"):
            if name.endswith(suffix):
                return suffix.lstrip("_").replace("gcount", "count").replace("gsum", "sum")
    return "value"


def canonical_series(exposition: Exposition) -> dict[str, SeriesValue]:
    """Project an exposition onto comparable logical series."""
    result: dict[str, SeriesValue] = {}

    def record(key: str, value: str, sample: Sample, evidence: str) -> None:
        result[key] = SeriesValue(
            value=value,
            timestamp=sample.timestamp or "-",
            start_timestamp=sample.start_timestamp or "-",
            exemplars=exemplar_signature(sample),
            line=sample.line,
            evidence=evidence,
        )

    for family in exposition.families:
        base = canonical_family(family)
        bucket_groups: dict[
            tuple[tuple[str, str], ...], list[tuple[str, Sample]]
        ] = {}
        quantile_groups: dict[
            tuple[tuple[str, str], ...], list[tuple[str, Sample]]
        ] = {}
        for sample in family.samples:
            labels = neutral_labels(sample, family.metric_type)
            prefix = f"{base}|{labels}"
            if sample.composite is not None:
                fields = sample.composite.fields
                count = str(fields.get("count", fields.get("gcount", "NaN")))
                total = str(fields.get("sum", fields.get("gsum", "0")))
                record(f"{prefix}|count", number_key(count), sample, sample.raw)
                record(f"{prefix}|sum", number_key(total), sample, sample.raw)
                buckets = fields.get("bucket", ())
                quantiles = fields.get("quantile", ())
                if isinstance(buckets, tuple) and buckets:
                    signature = ";".join(
                        f"{number_key(threshold)}={number_key(value)}"
                        for threshold, value in sorted(
                            buckets, key=lambda item: number_key(item[0])
                        )
                    )
                    record(f"{prefix}|buckets", signature, sample, sample.raw)
                elif any(key in fields for key in ("positive_spans", "negative_spans")):
                    signature_parts = [
                        f"schema={number_key(str(fields.get('schema', '0')))}",
                        f"zero={number_key(str(fields.get('zero_threshold', '0')))}",
                    ]
                    for sign in ("positive", "negative"):
                        spans = fields.get(f"{sign}_spans", ())
                        deltas = fields.get(f"{sign}_buckets", ())
                        if isinstance(spans, tuple) and isinstance(deltas, tuple):
                            signature_parts.append(
                                f"{sign}={spans};{tuple(number_key(item[0]) for item in deltas)}"
                            )
                    record(f"{prefix}|buckets", ";".join(signature_parts), sample, sample.raw)
                if isinstance(quantiles, tuple) and quantiles:
                    signature = ";".join(
                        f"{number_key(threshold)}={number_key(value)}"
                        for threshold, value in sorted(
                            quantiles, key=lambda item: number_key(item[0])
                        )
                    )
                    record(f"{prefix}|quantiles", signature, sample, sample.raw)
                continue
            if family.metric_type in ("histogram", "gaugehistogram") and sample.name.endswith(
                BUCKET_SUFFIXES
            ):
                threshold = next(
                    (label.value for label in sample.labels if label.name == "le"), "?"
                )
                bucket_groups.setdefault(labels, []).append((threshold, sample))
                continue
            if (
                family.metric_type == "summary"
                and any(label.name == "quantile" for label in sample.labels)
            ):
                threshold = next(
                    (label.value for label in sample.labels if label.name == "quantile"), "?"
                )
                quantile_groups.setdefault(labels, []).append((threshold, sample))
                continue
            record(
                f"{prefix}|{component_of(sample, family)}",
                number_key(sample.value),
                sample,
                sample.raw,
            )
        for labels, entries in bucket_groups.items():
            signature = ";".join(
                f"{number_key(threshold)}={number_key(sample.value)}"
                for threshold, sample in sorted(
                    entries, key=lambda item: number_key(item[0])
                )
            )
            first = entries[0][1]
            record(
                f"{base}|{labels}|buckets",
                signature,
                first,
                " | ".join(sample.raw for _, sample in entries),
            )
        for labels, entries in quantile_groups.items():
            signature = ";".join(
                f"{number_key(threshold)}={number_key(sample.value)}"
                for threshold, sample in sorted(
                    entries, key=lambda item: number_key(item[0])
                )
            )
            first = entries[0][1]
            record(
                f"{base}|{labels}|quantiles",
                signature,
                first,
                " | ".join(sample.raw for _, sample in entries),
            )
    return result


def diff_expositions(reference: Exposition, candidate: Exposition) -> list[Finding]:
    """Return deterministic findings describing semantic drift between scrapes."""
    before = canonical_series(reference)
    after = canonical_series(candidate)
    findings: list[Finding] = []
    for key in sorted(set(before) | set(after)):
        old = before.get(key)
        new = after.get(key)
        dialect = candidate.dialect
        if old is None and new is not None:
            findings.append(
                Finding(
                    "OMC-DIFF-001",
                    "warning",
                    f"series '{key}' is present only in the candidate exposition",
                    new.line,
                    1,
                    new.evidence,
                    dialect,
                )
            )
            continue
        if new is None and old is not None:
            findings.append(
                Finding(
                    "OMC-DIFF-002",
                    "error",
                    f"series '{key}' is missing from the candidate exposition",
                    old.line,
                    1,
                    old.evidence,
                    dialect,
                )
            )
            continue
        if old is None or new is None:
            continue
        differences = []
        for field in ("value", "timestamp", "start_timestamp", "exemplars"):
            old_value = getattr(old, field)
            new_value = getattr(new, field)
            if old_value != new_value:
                differences.append(f"{field}: {old_value} -> {new_value}")
        if differences:
            findings.append(
                Finding(
                    "OMC-DIFF-003",
                    "error",
                    f"series '{key}' changed ({'; '.join(differences)})",
                    new.line,
                    1,
                    new.evidence,
                    dialect,
                )
            )
    return findings
