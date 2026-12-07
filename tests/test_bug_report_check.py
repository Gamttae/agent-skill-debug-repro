"""Tests for bug-report-check: every rule, positive and negative."""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

from bug_report_check import check_report  # noqa: E402

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"

CLEAN_REPORT = """# Login button does nothing

## Environment
App version 1.2.3, macOS 15, Chrome 130.

## Steps to reproduce
1. Open the app.
2. Click the login button.

## Expected behavior
The login dialog opens.

## Actual behavior
Nothing happens. The button does not respond to clicks.

## Error message
```
TypeError: Cannot read properties of null (reading 'show')
    at login.js:42
```
"""

MISSING_REPRO = """# Bug

## Expected behavior
It works.

## Actual behavior
It fails.
"""


def ids(findings):
    return sorted(f["id"] for f in findings)


def test_clean_report_has_no_findings():
    assert check_report(CLEAN_REPORT) == []


def test_missing_repro_steps_is_br001_error():
    findings = check_report(MISSING_REPRO)
    br001 = [f for f in findings if f["id"] == "BR001"]
    assert len(br001) == 1
    assert br001[0]["severity"] == "error"


def test_repro_heading_variants_count():
    assert "BR001" not in ids(check_report("# Bug\n\n## Repro\n1. Do it.\n"))
    assert "BR001" not in ids(check_report("# Bug\n\n## Steps to reproduce\n1. Do it.\n"))


def test_missing_expected_actual_is_br002():
    findings = check_report("# Bug\n\n## Expected behavior\nIt works.\n")
    assert "BR002" in ids(findings)


def test_expected_and_actual_present_no_br002():
    findings = check_report("# Bug\n\n## Expected\nIt works.\n\n## Actual\nIt fails.\n")
    assert "BR002" not in ids(findings)


def test_unexpectedly_does_not_count_as_expected():
    findings = check_report("# Bug\n\nThe app unexpectedly closes.\n\n## Actual\nIt closes.\n")
    assert "BR002" in ids(findings)


def test_missing_environment_is_br003():
    findings = check_report("# Bug\n\n## Steps to reproduce\n1. Do it.\n")
    assert "BR003" in ids(findings)


def test_version_os_browser_each_satisfy_br003():
    for env in ("App version 2.0.", "Ubuntu Linux.", "On Firefox."):
        findings = check_report(f"# Bug\n\n{env}\n")
        assert "BR003" not in ids(findings), env


def test_cost_does_not_count_as_os():
    findings = check_report("# Bug\n\nThe cost is high.\n")
    assert "BR003" in ids(findings)


def test_vague_word_flagged_with_line():
    findings = check_report("# Bug\n\nSometimes it crashes.\n")
    br004 = [f for f in findings if f["id"] == "BR004"]
    assert len(br004) == 1
    assert br004[0]["line"] == 3


def test_each_vague_word_flagged():
    for word in (
        "maybe",
        "probably",
        "sometimes",
        "occasionally",
        "etc.",
        "broken",
        "doesn't work",
        "does not work",
    ):
        findings = check_report(f"# Bug\n\nThe thing {word}.\n")
        assert "BR004" in ids(findings), word


def test_heading_not_flagged_as_vague():
    findings = check_report("# Maybe later\n\n## Steps to reproduce\n1. Do it.\n")
    assert "BR004" not in ids(findings)


def test_fenced_log_not_flagged_as_vague():
    findings = check_report("# Bug\n\n```\nError: Broken pipe\n```\n")
    assert "BR004" not in ids(findings)


def test_missing_error_message_is_br005():
    findings = check_report("# Bug\n\nIt fails quietly.\n")
    assert "BR005" in ids(findings)


def test_code_fence_satisfies_br005():
    findings = check_report("# Bug\n\n```\nSomething happened\n```\n")
    assert "BR005" not in ids(findings)


def test_error_word_satisfies_br005():
    findings = check_report("# Bug\n\nError: boom.\n")
    assert "BR005" not in ids(findings)


def test_login_does_not_count_as_log():
    findings = check_report("# Bug\n\nLogin fails with a 500.\n")
    assert "BR005" in ids(findings)


def test_question_step_flagged_br006():
    findings = check_report("# Bug\n\n## Steps to reproduce\n- Should I click login?\n- Click login.\n")
    br006 = [f for f in findings if f["id"] == "BR006"]
    assert len(br006) == 1
    assert br006[0]["line"] == 4


def test_numbered_question_step_flagged():
    findings = check_report("# Bug\n\n1. Which button?\n")
    assert "BR006" in ids(findings)


def test_cli_clean_report_exits_zero(tmp_path):
    report = tmp_path / "report.md"
    report.write_text(CLEAN_REPORT)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "bug_report_check.py"), str(report)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0
    assert "Report is clean." in result.stdout


def test_cli_findings_exit_two(tmp_path):
    report = tmp_path / "report.md"
    report.write_text(MISSING_REPRO)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "bug_report_check.py"), str(report)],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 2
    assert "BR001" in result.stdout


def test_cli_json_output(tmp_path):
    report = tmp_path / "report.md"
    report.write_text(MISSING_REPRO)
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "bug_report_check.py"), str(report), "--format", "json"],
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    assert any(f["id"] == "BR001" for f in data)


def test_cli_missing_file_exits_one(tmp_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPTS / "bug_report_check.py"), str(tmp_path / "nope.md")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 1
