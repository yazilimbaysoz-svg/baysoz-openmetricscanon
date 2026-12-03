# Baysöz Labs <baysozlabs@proton.me> — Baysöz OpenMetrics Canon
"""CLI integration tests.

Baysöz Labs <baysozlabs@proton.me>
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from openmetricscanon import cli
from openmetricscanon.catalog import RULES
from tests.helpers import expect

FIXTURES = Path(__file__).parent / "fixtures"
ADVERSARIAL = FIXTURES / "adversarial_om1.txt"
VALID_OM1 = FIXTURES / "valid_om1.txt"
VALID_OM2 = FIXTURES / "valid_om2.txt"


def test_version_and_help_carry_attribution(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as version_exit:
        cli.main(["--version"])
    expect(version_exit.value.code == 0)
    version_output = capsys.readouterr().out
    expect("baysoz-openmetricscanon 1.0.0" in version_output)
    expect("Baysöz Labs <baysozlabs@proton.me>" in version_output)
    with pytest.raises(SystemExit) as help_exit:
        cli.main(["--help"])
    expect(help_exit.value.code == 0)
    help_output = capsys.readouterr().out
    expect("Baysöz Labs <baysozlabs@proton.me>" in help_output)
    expect("check" in help_output and "diff" in help_output and "rules" in help_output)


def test_clean_gate_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(
        ["check", str(VALID_OM1), "--profile", "openmetrics-1.0", "--source", "valid_om1.txt"]
    )
    output = capsys.readouterr().out
    expect(code == 0)
    expect("verdict   : PASS" in output)
    expect("Baysöz Labs <baysozlabs@proton.me>" in output)


def test_valid_om2_gate_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["check", str(VALID_OM2), "--profile", "openmetrics-2.0"])
    output = capsys.readouterr().out
    expect(code == 0)
    expect("summary   : errors=0 warnings=0 notes=0" in output)
    expect("verdict   : PASS" in output)


def test_adversarial_gate_exits_one_and_emits_json(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = cli.main(
        ["check", str(ADVERSARIAL), "--profile", "openmetrics-1.0", "--format", "json"]
    )
    output = capsys.readouterr().out
    expect(code == 1)
    payload = json.loads(output)
    expect(payload["attribution"] == "Baysöz Labs <baysozlabs@proton.me>")
    expect(payload["verdict"] == "FAIL")
    expect(payload["summary"]["error"] > 0)
    expect(any(item["rule_id"] == "OMC008" for item in payload["findings"]))


def test_fail_on_never_and_warning(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    never = cli.main(
        [
            "check",
            str(ADVERSARIAL),
            "--profile",
            "openmetrics-1.0",
            "--fail-on",
            "never",
        ]
    )
    capsys.readouterr()
    expect(never == 0)
    warning_file = tmp_path / "warning.txt"
    warning_file.write_text(
        "# TYPE foo counter\n"
        "# HELP foo Counter — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 1\n# EOF\n",
        encoding="utf-8",
    )
    warning = cli.main(
        [
            "check",
            str(warning_file),
            "--profile",
            "openmetrics-2.0",
            "--fail-on",
            "warning",
        ]
    )
    capsys.readouterr()
    expect(warning == 1)


def test_content_type_resolution(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    target = tmp_path / "om1.txt"
    target.write_text(VALID_OM1.read_text(encoding="utf-8"), encoding="utf-8")
    code = cli.main(
        [
            "check",
            str(target),
            "--content-type",
            "application/openmetrics-text; version=1.0.0",
        ]
    )
    output = capsys.readouterr().out
    expect(code == 0)
    expect("dialect   : openmetrics-1.0" in output)


def test_sarif_output_is_valid_json(capsys: pytest.CaptureFixture[str]) -> None:
    code = cli.main(
        ["check", str(ADVERSARIAL), "--profile", "openmetrics-1.0", "--format", "sarif"]
    )
    output = capsys.readouterr().out
    expect(code == 1)
    document = json.loads(output)
    expect(document["version"] == "2.1.0")
    expect(document["runs"][0]["results"])


def test_rules_command_text_and_json(capsys: pytest.CaptureFixture[str]) -> None:
    expect(cli.main(["rules"]) == 0)
    text = capsys.readouterr().out
    expect("Baysöz Labs <baysozlabs@proton.me>" in text)
    expect("OMC001" in text)
    expect("OMC-DIFF-003" in text)
    expect(cli.main(["rules", "--format", "json"]) == 0)
    payload = json.loads(capsys.readouterr().out)
    expect(payload["attribution"] == "Baysöz Labs <baysozlabs@proton.me>")
    expect(len(payload["rules"]) == len(RULES))


def test_diff_command(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    reference = tmp_path / "reference.txt"
    candidate = tmp_path / "candidate.txt"
    reference.write_text(
        "# TYPE foo gauge\n"
        "# HELP foo Gauge — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 1\n# EOF\n",
        encoding="utf-8",
    )
    candidate.write_text(
        "# TYPE foo gauge\n"
        "# HELP foo Gauge — Baysöz Labs <baysozlabs@proton.me>\n"
        "foo 2\n# EOF\n",
        encoding="utf-8",
    )
    code = cli.main(["diff", str(reference), str(candidate), "--format", "json"])
    output = capsys.readouterr().out
    expect(code == 1)
    payload = json.loads(output)
    expect(payload["summary"]["error"] == 1)
    expect(payload["findings"][0]["rule_id"] == "OMC-DIFF-003")


def test_missing_input_exits_two(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    code = cli.main(["check", str(tmp_path / "absent.txt")])
    captured = capsys.readouterr()
    expect(code == 2)
    expect("error: cannot read" in captured.err)
