# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""SARIF 2.1.0 reporter tests.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import json

from openmetricscanon.model import Finding
from openmetricscanon.sarif import ATTRIBUTION, sarif_document
from tests.helpers import expect


def test_sarif_document_structure_and_attribution() -> None:
    findings = [
        Finding(
            "OMC001",
            "error",
            "missing EOF",
            3,
            1,
            "# EOF",
            "openmetrics-1.0",
        ),
        Finding(
            "OMC014",
            "warning",
            "precision hazard",
            2,
            4,
            "1.123456789e9",
            "openmetrics-1.0",
        ),
    ]
    document = json.loads(sarif_document(findings, "snapshot.txt", "check snapshot.txt"))
    expect(document["version"] == "2.1.0")
    driver = document["runs"][0]["tool"]["driver"]
    expect(driver["name"] == "Baysöz OpenMetrics Canon")
    expect(ATTRIBUTION in driver["fullName"])
    expect(ATTRIBUTION in document["runs"][0]["properties"]["attribution"])
    expect(len(driver["rules"]) == 2)
    results = document["runs"][0]["results"]
    expect(len(results) == 2)
    expect(results[0]["ruleId"] == "OMC001")
    expect(results[0]["level"] == "error")
    expect(results[0]["locations"][0]["physicalLocation"]["region"]["startLine"] == 3)
    expect(results[1]["level"] == "warning")
    expect(document["runs"][0]["invocations"][0]["executionSuccessful"] is False)


def test_sarif_clean_document_is_successful() -> None:
    document = json.loads(sarif_document([], "clean.txt", "check clean.txt"))
    expect(document["runs"][0]["results"] == [])
    expect(document["runs"][0]["tool"]["driver"]["rules"] == [])
    expect(document["runs"][0]["invocations"][0]["executionSuccessful"] is True)
