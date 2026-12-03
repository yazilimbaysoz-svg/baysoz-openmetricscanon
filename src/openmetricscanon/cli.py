# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Command-line interface for the offline exposition conformance oracle.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from . import ATTRIBUTION, __version__
from .catalog import RULES
from .diff import diff_expositions
from .model import DIALECTS, SEVERITY_ORDER, Finding
from .parser import parse_exposition, resolve_profile
from .sarif import TOOL_NAME, sarif_document

PROFILES = ("auto",) + DIALECTS
FORMATS = ("text", "json", "sarif")
FAIL_LEVELS = ("error", "warning", "note", "never")
VERSION_LINE = f"baysoz-openmetricscanon {__version__} — {ATTRIBUTION}"
EPILOG = (
    f"Developed by {ATTRIBUTION}. Offline, deterministic, SARIF-ready. "
    "No services, no network calls, no local models."
)
HEADER = f"{TOOL_NAME} — {ATTRIBUTION}"


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level argument parser with full attribution."""
    parser = argparse.ArgumentParser(
        prog="baysoz-openmetricscanon",
        description=(
            "Offline OpenMetrics 1.0/2.0 and Prometheus text exposition conformance "
            f"oracle by {ATTRIBUTION}."
        ),
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=VERSION_LINE)
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser(
        "check",
        help="validate one exposition file",
        description=f"Validate an exposition file — {ATTRIBUTION}",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    check.add_argument("path", type=Path, help="path to exposition text (use - for stdin)")
    check.add_argument(
        "--profile",
        choices=PROFILES,
        default="auto",
        help="dialect profile; auto infers from syntax (default: auto)",
    )
    check.add_argument(
        "--content-type",
        default=None,
        help="HTTP Content-Type used when --profile=auto",
    )
    check.add_argument("--format", choices=FORMATS, default="text")
    check.add_argument("--fail-on", choices=FAIL_LEVELS, default="error")
    check.add_argument("--source", default=None, help="logical source name in reports")

    compare = commands.add_parser(
        "diff",
        help="compare two expositions as canonical logical series",
        description=f"Dual-dialect exposition differential — {ATTRIBUTION}",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    compare.add_argument("reference", type=Path, help="reference exposition")
    compare.add_argument("candidate", type=Path, help="candidate exposition")
    compare.add_argument("--reference-profile", choices=PROFILES, default="auto")
    compare.add_argument("--candidate-profile", choices=PROFILES, default="auto")
    compare.add_argument("--format", choices=FORMATS, default="text")
    compare.add_argument("--fail-on", choices=FAIL_LEVELS, default="error")

    catalog = commands.add_parser(
        "rules",
        help="list the published rule catalogue",
        description=f"Published rules — {ATTRIBUTION}",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    catalog.add_argument("--format", choices=("text", "json"), default="text")
    return parser


def read_text(path: Path) -> str:
    """Read UTF-8 exposition text from a path or standard input."""
    if str(path) == "-":
        return sys.stdin.read()
    return path.read_text(encoding="utf-8")


def counts(findings: list[Finding]) -> dict[str, int]:
    """Count findings by severity with stable key order."""
    return {
        "error": sum(item.severity == "error" for item in findings),
        "warning": sum(item.severity == "warning" for item in findings),
        "note": sum(item.severity == "note" for item in findings),
    }


def blocking_findings(findings: list[Finding], fail_on: str) -> list[Finding]:
    """Return findings that breach the selected CI gate."""
    if fail_on == "never":
        return []
    threshold = SEVERITY_ORDER[fail_on]
    return [item for item in findings if SEVERITY_ORDER[item.severity] <= threshold]


def render_text(
    findings: list[Finding],
    source: str,
    dialect: str,
    command: str,
    fail_on: str,
    blocking: list[Finding],
) -> str:
    """Render human-readable, attribution-bearing gate output."""
    lines = [
        HEADER,
        f"command   : {command}",
        f"source    : {source}",
        f"dialect   : {dialect}",
        f"fail-on   : {fail_on}",
        "findings  :",
    ]
    if not findings:
        lines.append("  none")
    for finding in findings:
        evidence = finding.evidence.replace("\n", "\\n")[:100]
        lines.append(
            f"  [{finding.severity.upper():7}] {finding.rule_id} "
            f"{source}:{finding.line}:{finding.column} — {finding.message}"
        )
        if evidence:
            lines.append(f"            evidence: {evidence}")
    summary = counts(findings)
    lines.append(
        f"summary   : errors={summary['error']} warnings={summary['warning']} "
        f"notes={summary['note']}"
    )
    verdict = "PASS" if not blocking else f"FAIL ({len(blocking)} blocking finding(s))"
    lines.append(f"verdict   : {verdict} — {ATTRIBUTION}")
    return "\n".join(lines) + "\n"


def render_json(
    findings: list[Finding],
    source: str,
    dialect: str,
    command: str,
    fail_on: str,
    blocking: list[Finding],
) -> str:
    """Render a machine-readable report with explicit attribution."""
    payload = {
        "attribution": ATTRIBUTION,
        "tool": TOOL_NAME,
        "version": __version__,
        "command": command,
        "source": source,
        "dialect": dialect,
        "fail_on": fail_on,
        "summary": counts(findings),
        "verdict": "PASS" if not blocking else "FAIL",
        "findings": [asdict(item) for item in findings],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def emit(
    findings: list[Finding],
    source: str,
    dialect: str,
    command: str,
    output_format: str,
    fail_on: str,
) -> int:
    """Render one report and return the CI exit status."""
    blocking = blocking_findings(findings, fail_on)
    if output_format == "text":
        sys.stdout.write(
            render_text(findings, source, dialect, command, fail_on, blocking)
        )
    elif output_format == "json":
        sys.stdout.write(render_json(findings, source, dialect, command, fail_on, blocking))
    else:
        sys.stdout.write(sarif_document(findings, source, command))
    return 1 if blocking else 0


def command_check(args: argparse.Namespace) -> int:
    """Run the ``check`` subcommand."""
    try:
        text = read_text(args.path)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read {args.path}: {exc}", file=sys.stderr)
        return 2
    profile = resolve_profile(args.profile, args.content_type)
    source = args.source or str(args.path)
    exposition = parse_exposition(text, profile, source)
    return emit(
        exposition.findings,
        source,
        exposition.dialect,
        "check",
        args.format,
        args.fail_on,
    )


def command_diff(args: argparse.Namespace) -> int:
    """Run the ``diff`` subcommand."""
    try:
        reference_text = read_text(args.reference)
        candidate_text = read_text(args.candidate)
    except (OSError, UnicodeDecodeError) as exc:
        print(f"error: cannot read exposition input: {exc}", file=sys.stderr)
        return 2
    reference = parse_exposition(
        reference_text, args.reference_profile, str(args.reference)
    )
    candidate = parse_exposition(candidate_text, args.candidate_profile, str(args.candidate))
    findings = diff_expositions(reference, candidate)
    return emit(
        findings,
        str(args.candidate),
        f"{reference.dialect} -> {candidate.dialect}",
        "diff",
        args.format,
        args.fail_on,
    )


def command_rules(args: argparse.Namespace) -> int:
    """Run the ``rules`` subcommand."""
    if args.format == "json":
        payload = {
            "attribution": ATTRIBUTION,
            "tool": TOOL_NAME,
            "version": __version__,
            "rules": [asdict(rule) for rule in RULES],
        }
        sys.stdout.write(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True))
    else:
        sys.stdout.write(f"{HEADER}\n{ATTRIBUTION}\n")
        for rule in RULES:
            sys.stdout.write(
                f"{rule.rule_id:14} {rule.severity:7} {rule.name:24} {rule.summary}\n"
            )
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point returning a deterministic process exit status."""
    parser = build_parser()
    arguments = parser.parse_args(argv)
    if arguments.command == "check":
        return command_check(arguments)
    if arguments.command == "diff":
        return command_diff(arguments)
    return command_rules(arguments)
