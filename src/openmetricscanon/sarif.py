# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Deterministic SARIF 2.1.0 reporter for CI enforcement.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import json

from .catalog import RULES
from .model import Finding

TOOL_NAME = "Baysöz OpenMetrics Canon"
ATTRIBUTION = "Baysöz Labs <baysozlabs@proton.me>"
PROJECT_URL = "https://github.com/yazilimbaysoz-svg/baysoz-openmetricscanon"


def sarif_level(severity: str) -> str:
    """Map an internal severity to the SARIF level vocabulary."""
    return {"error": "error", "warning": "warning", "note": "note"}.get(severity, "warning")


def sarif_document(findings: list[Finding], source: str, command: str) -> str:
    """Render findings as a stable SARIF 2.1.0 document."""
    used = {finding.rule_id for finding in findings}
    rules = []
    for rule in RULES:
        if rule.rule_id not in used:
            continue
        rules.append(
            {
                "id": rule.rule_id,
                "name": rule.name,
                "shortDescription": {"text": rule.summary},
                "help": {"text": f"{rule.summary} ({rule.reference}) — {ATTRIBUTION}"},
                "properties": {"defaultSeverity": rule.severity},
            }
        )
    results = []
    for finding in findings:
        result: dict[str, object] = {
            "ruleId": finding.rule_id,
            "level": sarif_level(finding.severity),
            "message": {"text": finding.message},
            "locations": [
                {
                    "physicalLocation": {
                        "artifactLocation": {"uri": source.replace("\\", "/")},
                        "region": {
                            "startLine": max(1, finding.line),
                            "startColumn": max(1, finding.column),
                        },
                    }
                }
            ],
            "properties": {
                "evidence": finding.evidence,
                "dialect": finding.dialect,
                "attribution": ATTRIBUTION,
            },
        }
        results.append(result)
    document = {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {
                    "driver": {
                        "name": TOOL_NAME,
                        "fullName": f"{TOOL_NAME} by {ATTRIBUTION}",
                        "version": "1.0.0",
                        "informationUri": PROJECT_URL,
                        "rules": rules,
                    }
                },
                "invocations": [
                    {
                        "executionSuccessful": not any(
                            finding.severity == "error" for finding in findings
                        ),
                        "commandLine": command,
                    }
                ],
                "results": results,
                "properties": {
                    "attribution": ATTRIBUTION,
                    "command": command,
                },
            }
        ],
    }
    return json.dumps(document, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
