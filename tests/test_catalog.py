# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""Rule catalogue integrity tests.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import re

from openmetricscanon.catalog import RULE_BY_ID, RULES
from openmetricscanon.model import SEVERITIES
from tests.helpers import expect


def test_catalogue_is_complete_and_unique() -> None:
    expect(len(RULES) == len(RULE_BY_ID))
    expect(len(RULES) >= 32)
    for rule in RULES:
        expect(
            re.fullmatch(r"OMC(?:[0-9]{3}|-DIFF-[0-9]{3})", rule.rule_id) is not None
        )
        expect(rule.severity in SEVERITIES, rule.rule_id)
        expect(bool(rule.name.strip()), rule.rule_id)
        expect(bool(rule.summary.strip()), rule.rule_id)
        expect(bool(rule.reference.strip()), rule.rule_id)


def test_catalogue_ids_are_stable() -> None:
    expect("OMC001" in RULE_BY_ID)
    expect("OMC029" in RULE_BY_ID)
    expect("OMC-DIFF-003" in RULE_BY_ID)
