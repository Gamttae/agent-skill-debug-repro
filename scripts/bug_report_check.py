"""Lint a bug-report document before anyone debugs from it.

Reads a Markdown bug report and checks for the things that make a
bug unreproducible: no reproduction steps, no expected-vs-actual,
no environment or version, vague wording, no error message or log
excerpt, and steps written as questions. Each finding carries a rule
id (BR001-BR006), a severity, and a line.

Vague-word and question-step checks skip headings and fenced code
blocks, so a log excerpt that says "Broken pipe" is not flagged as
vague. Environment and error mentions are matched on whole words,
so "login" does not count as a log and "cost" does not count as an OS.

Exit codes: 0 = clean, 2 = findings, 1 = usage error.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

VAGUE_WORDS = (
    "maybe",
    "probably",
    "sometimes",
    "occasionally",
    "etc.",
    "broken",
    "doesn't work",
    "does not work",
)

HEADING_RE = re.compile(r"^#{1,6}\s+(.*)$", re.MULTILINE)
LIST_ITEM_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*)$", re.MULTILINE)
FENCE_RE = re.compile(r"^\s*```", re.MULTILINE)

# Whole-word patterns, so "login" is not a log and "cost" is not an OS.
ENVIRONMENT_PATTERNS = (
    r"\bversion\b",
    r"\bv\d+\.\d+",
    r"\benvironment\b",
    r"\bos\b",
    r"\bwindows\b",
    r"\bmacos\b",
    r"\blinux\b",
    r"\bandroid\b",
    r"\bios\b",
    r"\bbrowser\b",
    r"\bchrome\b",
    r"\bfirefox\b",
    r"\bsafari\b",
    r"\bedge\b",
)
ERROR_PATTERNS = (
    r"\berrors?\b",
    r"\bexceptions?\b",
    r"\btracebacks?\b",
    r"\blogs?\b",
)


def headings(text: str) -> list[str]:
    return [m.group(1).strip().lower() for m in HEADING_RE.finditer(text)]


def has_section(text: str, *keywords: str) -> bool:
    names = headings(text)
    return any(any(k in name for k in keywords) for name in names)


def mentions(text: str, *keywords: str) -> bool:
    lowered = text.lower()
    return any(k in lowered for k in keywords)


def mentions_pattern(text: str, *patterns: str) -> bool:
    return any(re.search(p, text, re.IGNORECASE) for p in patterns)


def check_report(text: str) -> list[dict]:
    findings: list[dict] = []

    if not has_section(text, "repro", "steps to reproduce"):
        findings.append(
            {
                "id": "BR001",
                "severity": "error",
                "line": 1,
                "message": "No reproduction steps: add a section that says exactly how to trigger the bug.",
            }
        )

    if not (
        mentions_pattern(text, r"\bexpected\b")
        and mentions_pattern(text, r"\bactual\b")
    ):
        findings.append(
            {
                "id": "BR002",
                "severity": "warn",
                "line": 1,
                "message": "No expected-vs-actual: say what should happen and what happens instead.",
            }
        )

    if not mentions_pattern(text, *ENVIRONMENT_PATTERNS):
        findings.append(
            {
                "id": "BR003",
                "severity": "warn",
                "line": 1,
                "message": "No environment or version: say the version, OS, and browser.",
            }
        )

    if not (FENCE_RE.search(text) or mentions_pattern(text, *ERROR_PATTERNS)):
        findings.append(
            {
                "id": "BR005",
                "severity": "warn",
                "line": 1,
                "message": "No error message or log excerpt: paste the error or the log lines.",
            }
        )

    in_fence = False
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if FENCE_RE.match(stripped):
            in_fence = not in_fence
            continue
        if in_fence or not stripped or stripped.startswith("#"):
            continue
        lowered = stripped.lower()
        for word in VAGUE_WORDS:
            if word in lowered:
                findings.append(
                    {
                        "id": "BR004",
                        "severity": "warn",
                        "line": number,
                        "message": f"Vague wording: {word!r} -- say exactly what happens.",
                    }
                )
                break
        item = LIST_ITEM_RE.match(stripped)
        if item and item.group(1).strip().endswith("?"):
            findings.append(
                {
                    "id": "BR006",
                    "severity": "warn",
                    "line": number,
                    "message": "A step is a question, not an action: decide it before debugging.",
                }
            )
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="bug-report-check",
        description="Lint a Markdown bug report before debugging from it.",
    )
    parser.add_argument("report", help="path to the bug-report Markdown file")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args(argv)

    path = pathlib.Path(args.report)
    if not path.is_file():
        print(f"bug-report-check: not a file: {args.report}", file=sys.stderr)
        return 1
    findings = check_report(path.read_text(errors="ignore"))

    if args.format == "json":
        print(json.dumps(findings, indent=2))
    else:
        for finding in findings:
            print(f"{finding['id']} [{finding['severity']}] line {finding['line']}: {finding['message']}")
        if findings:
            errors = sum(1 for f in findings if f["severity"] == "error")
            print(f"{len(findings)} finding(s), {errors} error(s)")
        else:
            print("Report is clean.")
    return 2 if findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
