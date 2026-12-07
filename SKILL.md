---
name: debug-repro
description: Turn a vague bug report into a reproducible one. Lint the report for missing reproduction steps, expected-vs-actual, environment, and error logs, then isolate the bug to a minimal repro and bisect what changed. Works in Claude Code, Codex, and Gemini CLI as a skill, and in ChatGPT or Gemini chat as a pasted playbook. Use when a bug report says "it doesn't work", when a bug only happens sometimes, or before starting a fix.
---

# Debug repro

A bug you cannot reproduce is a bug you cannot fix -- and a bug
report that says "it doesn't work" is a bug you cannot reproduce.
This skill turns the vague report into a reproducible one, then
isolates the bug to the smallest case that still fails, so the fix
is obvious instead of a guess.

## When to use it

- A bug report says "it doesn't work" or "sometimes it breaks".
- A bug only happens sometimes, or only on one machine.
- Before starting a fix, to make sure the fix is aimed at the real bug.
- When a fix "worked" once and the bug came back.

## How it works

### 1. Reproduce first

Before touching any code, reproduce the bug once, on demand, with
your own hands. If you cannot reproduce it, you do not have a bug
yet -- you have a report. Write down exactly what you did, in the
order you did it. That list is the reproduction steps.

### 2. Lint the report

```bash
python scripts/bug_report_check.py report.md
```

The linter checks six rules:

| Rule | What it catches | Severity |
| --- | --- | --- |
| BR001 | No reproduction-steps section | error |
| BR002 | No expected-vs-actual | warn |
| BR003 | No environment or version | warn |
| BR004 | Vague wording: maybe, probably, sometimes, occasionally, etc., broken, doesn't work | warn |
| BR005 | No error message or log excerpt | warn |
| BR006 | A step written as a question | warn |

Exit codes: `0` clean, `2` findings, `1` usage error.
`--format json` prints the findings as JSON.

A report template that passes the linter:

```markdown
# <one line: what breaks>

## Environment
App version, OS, browser.

## Steps to reproduce
1. First concrete action.
2. Next concrete action.

## Expected behavior
What should happen.

## Actual behavior
What happens instead.

## Error message
```
Paste the error or the log lines here.
```
```

### 3. Isolate to a minimal repro

Take the reproduction steps and cut them down, one cut at a time,
re-running after each cut:

- Remove one step. Does the bug still happen? If yes, the step was
  not needed. If no, put it back.
- Remove one input, one flag, one file. Same question.
- Stop when removing anything else makes the bug disappear.

What is left is the minimal repro: the smallest case that still
fails. A minimal repro is usually under ten lines, and it is the
thing you paste into the fix, the test, and the report.

### 4. Bisect what changed

A bug that "just started happening" started when something changed.
Find the change:

- If it worked before: bisect the commits between the last good
  version and the first bad one. Test the middle commit, then
  halve the range again.
- If it never worked: bisect the inputs. Halve the input, halve
  the config, halve the data, until the smallest failing input
  is left.
- If it only fails sometimes: bisect the conditions. Same input,
  different machine, different time, different order -- change
  one condition at a time until the failure follows one of them.

### 5. Fix, then add the regression test

Fix the minimal repro, not the report. Then add a test that fails
without the fix and passes with it -- the minimal repro, written
as a test. Re-run the linter on the updated report so the next
person can reproduce the bug from the report alone.

## The five debugging questions

The linter catches what is missing from the report. These questions
catch what is wrong with the debugging. Answer each in one line:

1. **What changed?** The last commit, deploy, config, or input
   change before the bug appeared.
2. **Can you reproduce it on demand?** If not, you are guessing.
3. **What is the smallest repro?** The fewest steps and inputs
   that still fail.
4. **What does the log actually say?** Quote it, do not
   paraphrase it.
5. **What did you assume?** The one fact you have not checked.

If any answer is "I don't know", go back to that step. Do not fix
what you have not reproduced.

## Rules

- Never fix from a report with a BR001 error. Without steps, the
  fix is aimed at a guess.
- Never replace a vague word by deleting it. Replace it with the
  exact thing that happens.
- A log excerpt is quoted, never paraphrased. "It crashed" is not
  what the log says.
- Do not call a bug fixed because it stopped happening once.
  Reproduce it, fix it, then run the repro again and the
  regression test with it.
- If the bug only happens sometimes, the repro is not done until
  you know the condition that makes it happen.

## Scripts

- `scripts/bug_report_check.py` -- stdlib-only bug-report linter,
  rules BR001-BR006, `--format json`, exit `0`/`2`/`1`.

Runs on Python 3.9+ with no dependencies. Tests live in `tests/`
and use pytest.

## Using this skill outside Claude Code

The skill is plain Markdown plus one standalone script, so it works
anywhere:

- **Claude Code:** copy this directory to `~/.claude/skills/debug-repro/`
- **Codex:** copy it to `~/.codex/skills/debug-repro/`
- **Gemini CLI:** copy it to `~/.gemini/skills/debug-repro/`
- **ChatGPT / Gemini chat:** paste this file into a Custom GPT's or a
  Gem's instructions (or attach it and say "follow this skill"), then
  run the script in a terminal.
