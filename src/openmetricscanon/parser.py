# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Profile-aware parser for Prometheus text and OpenMetrics 1.0/2.0 expositions.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

from .lexer import (
    Cursor,
    decode_escaped,
    exponential_timestamp,
    is_integer,
    is_number,
)
from .model import (
    Composite,
    Exemplar,
    Exposition,
    Family,
    Finding,
    Label,
    Metadata,
    Sample,
)

SUFFIXES: tuple[str, ...] = ("_bucket", "_gcount", "_gsum", "_count", "_sum", "_created")
TYPE_SUFFIXES: dict[str, tuple[str, ...]] = {
    "counter": ("_total", "_created"),
    "histogram": ("_bucket", "_count", "_sum", "_created"),
    "gaugehistogram": ("_bucket", "_gcount", "_gsum"),
    "summary": ("_count", "_sum", "_created"),
    "info": ("_info",),
    "gauge": (),
    "stateset": (),
    "unknown": (),
}


def derive_family_name(name: str) -> str:
    """Map a classic sample name back to its metric family name."""
    for suffix in SUFFIXES:
        if name.endswith(suffix) and len(name) > len(suffix):
            return name[: -len(suffix)]
    if name.endswith("_total") and len(name) > len("_total"):
        return name[: -len("_total")]
    return name


class _LineParser:
    """Parse one line while recording source-positioned syntax findings."""

    def __init__(
        self,
        raw: str,
        line: int,
        profile: str,
        findings: list[Finding],
    ) -> None:
        self.raw = raw
        self.line = line
        self.profile = profile
        self.findings = findings
        self.cur = Cursor(raw, line)
        self.eof = False

    def issue(
        self,
        rule_id: str,
        severity: str,
        message: str,
        column: int | None = None,
        evidence: str = "",
    ) -> None:
        self.findings.append(
            Finding(
                rule_id,
                severity,
                message,
                self.line,
                self.cur.column if column is None else column,
                evidence or self.raw,
                self.profile,
            )
        )

    def quoted(self) -> str:
        """Consume a double-quoted string and return its raw escaped content."""
        if not self.cur.expect('"'):
            self.issue("OMC028", "error", "expected a double-quoted string")
            return ""
        start = self.cur.pos
        while not self.cur.at_end:
            char = self.cur.peek()
            if char == "\\":
                self.cur.take()
                if not self.cur.at_end:
                    self.cur.take()
                continue
            if char == '"':
                raw = self.raw[start : self.cur.pos]
                self.cur.take()
                return raw
            self.cur.take()
        self.issue("OMC028", "error", "unterminated quoted string")
        return self.raw[start : self.cur.pos]

    def metric_identifier(self) -> tuple[str, bool]:
        """Parse a metric family name; returns ``(name, was_quoted)``."""
        if self.cur.peek() == '"':
            column = self.cur.column
            raw = self.quoted()
            return decode_escaped(raw, self.line, column + 1, self.findings), True
        name = self.cur.take_while(lambda char: char not in ' \t,{="')
        return name, False

    def labels(self, leading_name: bool = False) -> tuple[tuple[Label, ...], str | None]:
        """Parse a braced label set, optionally with a leading UTF-8 metric name."""
        start_column = self.cur.column
        if not self.cur.expect("{"):
            self.issue("OMC028", "error", "expected an opening brace for a label set")
            return (), None
        labels: list[Label] = []
        seen: set[str] = set()
        name: str | None = None
        self.cur.skip_spaces()
        while not self.cur.at_end:
            key_quoted = self.cur.peek() == '"'
            key_column = self.cur.column
            if key_quoted:
                key = decode_escaped(
                    self.quoted(), self.line, key_column + 1, self.findings
                )
            else:
                key = self.cur.take_while(lambda char: char not in '=,} \t')
            if not key:
                self.issue("OMC028", "error", "empty label name")
                break
            self.cur.skip_spaces()
            if self.cur.peek() == "=":
                self.cur.take()
                self.cur.skip_spaces()
                if self.cur.peek() != '"':
                    value = self.cur.take_while(lambda char: char not in ",}")
                    self.issue("OMC028", "error", "label value must be quoted", key_column)
                else:
                    value_column = self.cur.column
                    value = decode_escaped(
                        self.quoted(), self.line, value_column + 1, self.findings
                    )
                labels.append(Label(key, value, key_quoted))
            elif leading_name and name is None and self.cur.peek() in (",", "}"):
                name = key
            else:
                self.issue("OMC028", "error", f"unsupported label token '{key}'", key_column)
            if key in seen:
                self.issue(
                    "OMC009",
                    "error",
                    f"duplicate label name '{key}' in one label set",
                    key_column,
                )
            seen.add(key)
            if self.cur.peek() == ",":
                self.cur.take()
                self.cur.skip_spaces()
                continue
            if self.cur.peek() == "}":
                self.cur.take()
                break
            self.issue("OMC028", "error", "expected ',' or '}' in label set")
            break
        else:
            self.issue(
                "OMC028",
                "error",
                "unterminated label set",
                start_column,
            )
        return tuple(labels), name

    def value_token(self) -> str:
        """Read a token delimited by whitespace, braces or exemplar markers."""
        return self.cur.take_while(lambda char: char not in ' \t#{:,')

    def number_token(self) -> str:
        """Read a numeric token inside a composite value."""
        return self.cur.take_while(lambda char: char not in ',]}: \t')

    def composite(self) -> Composite | None:
        """Parse an OpenMetrics 2.0 composite sample value."""
        start_column = self.cur.column
        if not self.cur.expect("{"):
            self.issue("OMC028", "error", "expected an opening brace for a composite value")
            return None
        fields: dict[str, object] = {}
        self.cur.skip_spaces()
        while not self.cur.at_end:
            key = self.cur.take_while(lambda char: char.isalpha() or char == "_")
            if not key:
                self.issue("OMC028", "error", "expected a composite field name")
                break
            self.cur.skip_spaces()
            if not self.cur.expect(":"):
                self.issue("OMC028", "error", f"expected ':' after composite field '{key}'")
                break
            self.cur.skip_spaces()
            if self.cur.peek() == "[":
                fields[key] = self.array(key)
            else:
                number = self.number_token()
                if not is_number(number) and not is_integer(number):
                    self.issue(
                        "OMC028", "error", f"invalid composite field value '{number}'"
                    )
                fields[key] = number
            self.cur.skip_spaces()
            if self.cur.expect(","):
                self.cur.skip_spaces()
                continue
            if self.cur.expect("}"):
                break
            self.issue("OMC028", "error", "expected ',' or '}' in composite value")
            break
        else:
            self.issue("OMC028", "error", "unterminated composite value", start_column)
        if "gcount" in fields:
            kind = "gaugehistogram"
        elif "quantile" in fields:
            kind = "summary"
        else:
            kind = "histogram"
        return Composite(kind, fields, self.line, start_column)

    def array(self, key: str) -> tuple[tuple[str, str], ...]:
        """Parse a bracketed list of numeric entries or key/value pairs."""
        if not self.cur.expect("["):
            return ()
        entries: list[tuple[str, str]] = []
        self.cur.skip_spaces()
        while not self.cur.at_end:
            if self.cur.peek() == "]":
                self.cur.take()
                break
            first = self.number_token()
            if not first:
                self.issue("OMC028", "error", f"empty entry in composite array '{key}'")
                break
            self.cur.skip_spaces()
            if self.cur.expect(":"):
                second = self.number_token()
                if not is_number(second):
                    self.issue(
                        "OMC028", "error", f"invalid array value '{second}' for '{key}'"
                    )
                entries.append((first, second))
            else:
                if not is_number(first):
                    self.issue("OMC028", "error", f"invalid array entry '{first}' for '{key}'")
                entries.append((first, ""))
            self.cur.skip_spaces()
            if self.cur.expect(","):
                self.cur.skip_spaces()
                continue
            if self.cur.expect("]"):
                break
            self.issue("OMC028", "error", f"expected ',' or ']' in composite array '{key}'")
            break
        else:
            self.issue("OMC028", "error", f"unterminated composite array '{key}'")
        return tuple(entries)

    def descriptor(self) -> Metadata | None:
        """Parse a TYPE, HELP or UNIT descriptor line."""
        self.cur.take()
        self.cur.skip_spaces()
        kind = self.cur.take_while(lambda char: char.isalpha()).upper()
        if kind not in ("TYPE", "HELP", "UNIT", "EOF"):
            self.issue(
                "OMC005",
                "warning",
                f"unknown comment line '{kind or self.raw}' is ignored",
            )
            return None
        if kind == "EOF":
            if self.cur.skip_spaces() and not self.cur.at_end:
                self.issue("OMC028", "error", "trailing content after EOF marker")
            self.eof = True
            return None
        if self.cur.skip_spaces() == 0:
            self.issue("OMC028", "error", f"missing whitespace after #{kind}")
        name_column = self.cur.column
        name, quoted = self.metric_identifier()
        self.cur.skip_spaces()
        if kind == "HELP":
            value = decode_escaped(
                self.raw[self.cur.pos :],
                self.line,
                self.cur.column + 1,
                self.findings,
            )
            self.cur.pos = len(self.raw)
        else:
            value = self.cur.take_while(lambda char: not char.isspace())
            if self.cur.skip_spaces() and not self.cur.at_end:
                self.issue("OMC028", "error", "trailing content after descriptor value")
        return Metadata(kind, name, value, self.line, name_column, quoted)

    def sample(self) -> Sample | None:
        """Parse one sample line, including timestamps and exemplars."""
        start_column = self.cur.column
        if self.cur.peek() == "{":
            labels, name = self.labels(leading_name=True)
            quoted_name = True
            if not name:
                self.issue("OMC028", "error", "braced sample has no leading metric name")
                name = ""
        else:
            name, quoted_name = self.metric_identifier()
            labels = ()
            if self.cur.peek() == "{":
                labels, _ = self.labels()
        if self.cur.skip_spaces() == 0:
            self.issue("OMC028", "error", "missing whitespace between sample and value")
        composite: Composite | None = None
        if self.cur.peek() == "{":
            composite = self.composite()
            value = "composite"
        else:
            value = self.value_token()
            if not is_number(value):
                self.issue("OMC028", "error", f"invalid sample value '{value}'")
        timestamp: str | None = None
        start_timestamp: str | None = None
        while True:
            self.cur.skip_spaces()
            if self.cur.at_end or self.cur.peek() == "#":
                break
            token = self.value_token()
            if not token:
                break
            if token.startswith("st@"):
                start_timestamp = token[3:]
                if not is_number(start_timestamp):
                    self.issue("OMC028", "error", f"invalid start timestamp '{token}'")
            elif timestamp is None:
                timestamp = token
                if not is_number(token):
                    self.issue("OMC028", "error", f"invalid timestamp '{token}'")
                if exponential_timestamp(token):
                    self.issue(
                        "OMC014",
                        "warning",
                        "exponential timestamp rendering with >=9 fractional digits "
                        "can be truncated by common clients",
                    )
            else:
                self.issue("OMC028", "error", f"unexpected token '{token}' after timestamp")
                break
        exemplars: list[Exemplar] = []
        while self.cur.peek() == "#":
            self.cur.take()
            self.cur.skip_spaces()
            ex_column = self.cur.column
            ex_labels, _ = self.labels()
            self.cur.skip_spaces()
            ex_value = self.value_token()
            if not is_number(ex_value):
                self.issue("OMC028", "error", f"invalid exemplar value '{ex_value}'")
            ex_timestamp: str | None = None
            self.cur.skip_spaces()
            if not self.cur.at_end and self.cur.peek() != "#":
                ex_timestamp = self.value_token()
                if not is_number(ex_timestamp):
                    self.issue(
                        "OMC028", "error", f"invalid exemplar timestamp '{ex_timestamp}'"
                    )
                elif exponential_timestamp(ex_timestamp):
                    self.issue(
                        "OMC014",
                        "warning",
                        "exemplar timestamp uses exponential rendering with >=9 "
                        "fractional digits",
                    )
            exemplars.append(
                Exemplar(ex_labels, ex_value, ex_timestamp, self.line, ex_column)
            )
            self.cur.skip_spaces()
        if not self.cur.at_end:
            self.issue("OMC028", "error", f"unparsed trailing content '{self.cur.peek()}'")
        return Sample(
            name=name or "",
            labels=labels,
            value=value,
            timestamp=timestamp,
            start_timestamp=start_timestamp,
            exemplars=tuple(exemplars),
            composite=composite,
            line=self.line,
            column=start_column,
            quoted_name=quoted_name,
            raw=self.raw,
        )


def infer_profile(
    samples: list[Sample], metadata: list[Metadata], eof_present: bool
) -> str:
    """Infer the strictest applicable dialect from observed syntax features."""
    if any(sample.composite is not None for sample in samples):
        return "openmetrics-2.0"
    if any(sample.start_timestamp is not None for sample in samples):
        return "openmetrics-2.0"
    if any(sample.quoted_name for sample in samples):
        return "openmetrics-2.0"
    if any(label.quoted for sample in samples for label in sample.labels):
        return "openmetrics-2.0"
    if eof_present and metadata:
        return "openmetrics-1.0"
    if eof_present and any(
        sample.name.endswith(SUFFIXES) for sample in samples
    ):
        return "openmetrics-1.0"
    return "prometheus-text"


def sample_belongs_to(name: str, family: Family) -> bool:
    """Return whether ``name`` is a sample of ``family`` in either dialect."""
    if name == family.name:
        return True
    for suffix in TYPE_SUFFIXES.get(family.metric_type, ()):
        if name == family.name + suffix:
            return True
    if family.metric_type == "summary" and any(
        label.name == "quantile" for sample in family.samples for label in sample.labels
    ):
        return name == family.name
    return False


def assemble_families(
    metadata: list[Metadata], samples: list[Sample], profile: str
) -> list[Family]:
    """Attach descriptors and samples to metric families in source order."""
    families: dict[str, Family] = {}
    ordered: list[Family] = []
    current: Family | None = None
    events: list[tuple[int, int, Metadata | Sample]] = []
    for meta in metadata:
        events.append((meta.line, 0, meta))
    for sample in samples:
        events.append((sample.line, 1, sample))
    events.sort(key=lambda item: (item[0], item[1]))
    for _, kind, event in events:
        if kind == 0 and isinstance(event, Metadata):
            meta = event
            family = families.get(meta.name)
            if family is None:
                family = Family(name=meta.name, first_line=meta.line)
                families[meta.name] = family
                ordered.append(family)
            family.metadata.append(meta)
            if meta.kind == "TYPE":
                family.metric_type = meta.value
            elif meta.kind == "UNIT":
                family.unit = meta.value
            elif meta.kind == "HELP":
                family.help_text = meta.value
            current = family
            continue
        if isinstance(event, Sample):
            sample = event
            family = (
                current
                if current is not None and sample_belongs_to(sample.name, current)
                else None
            )
            if family is None:
                base = derive_family_name(sample.name)
                family = families.get(base)
                if family is None:
                    family = Family(name=base, first_line=sample.line)
                    families[base] = family
                    ordered.append(family)
            family.samples.append(sample)
            if current is not family:
                current = family
    _ = profile
    return ordered


def parse_exposition(text: str, profile: str, source: str) -> Exposition:
    """Parse ``text`` under ``profile`` and return a fully checked exposition."""
    findings: list[Finding] = []
    if text.startswith("\ufeff"):
        findings.append(
            Finding("OMC027", "error", "byte order mark is forbidden", 1, 1, "BOM")
        )
    carriage = text.find("\r")
    if carriage >= 0:
        line = text.count("\n", 0, carriage) + 1
        column = carriage - text.rfind("\n", 0, carriage)
        findings.append(
            Finding(
                "OMC027",
                "error",
                "carriage return is forbidden; use LF line endings",
                line,
                column,
                "CR",
            )
        )
    grammar_profile = "openmetrics-2.0" if profile == "auto" else profile
    samples: list[Sample] = []
    metadata: list[Metadata] = []
    eof_present = False
    for line_number, raw in enumerate(text.split("\n"), start=1):
        if not raw:
            continue
        line_parser = _LineParser(raw, line_number, grammar_profile, findings)
        if raw.startswith("#"):
            descriptor = line_parser.descriptor()
            eof_present = eof_present or line_parser.eof
            if descriptor is not None:
                metadata.append(descriptor)
        else:
            sample = line_parser.sample()
            if sample is not None:
                samples.append(sample)
    dialect = infer_profile(samples, metadata, eof_present) if profile == "auto" else profile
    for sample in samples:
        if sample.composite is not None and dialect != "openmetrics-2.0":
            findings.append(
                Finding(
                    "OMC021",
                    "error",
                    f"composite values are not defined in {dialect}",
                    sample.line,
                    sample.column,
                    sample.raw,
                    dialect,
                )
            )
        if (sample.quoted_name or any(label.quoted for label in sample.labels)) and (
            dialect != "openmetrics-2.0"
        ):
            findings.append(
                Finding(
                    "OMC022",
                    "error",
                    f"quoted UTF-8 names are not defined in {dialect}",
                    sample.line,
                    sample.column,
                    sample.raw,
                    dialect,
                )
            )
    for meta in metadata:
        if meta.quoted_name and dialect != "openmetrics-2.0":
            findings.append(
                Finding(
                    "OMC022",
                    "error",
                    f"quoted UTF-8 names are not defined in {dialect}",
                    meta.line,
                    meta.column,
                    meta.kind,
                    dialect,
                )
            )
    families = assemble_families(metadata, samples, dialect)
    exposition = Exposition(
        source=source,
        requested_profile=profile,
        dialect=dialect,
        text=text,
        families=families,
        samples=samples,
        metadata=metadata,
        findings=findings,
        eof_present=eof_present,
    )
    from .rules import analyze

    exposition.findings = sorted(analyze(exposition), key=Finding.sort_key)
    return exposition


def resolve_profile(profile: str, content_type: str | None) -> str:
    """Resolve CLI profile selection, falling back to a declared content type."""
    if profile != "auto":
        return profile
    if not content_type:
        return "auto"
    lowered = content_type.lower()
    if "version=2.0" in lowered:
        return "openmetrics-2.0"
    if "version=1.0" in lowered or "openmetrics-text" in lowered:
        return "openmetrics-1.0"
    return "prometheus-text"


def family_of(sample: Sample, families: list[Family]) -> Family | None:
    """Return the family containing ``sample`` by object identity."""
    for family in families:
        if any(item is sample for item in family.samples):
            return family
    return None
