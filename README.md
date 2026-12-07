# agent-skill-debug-repro

A portable agent skill for turning a vague bug report into a
reproducible one. It lints the report for missing reproduction
steps, expected-vs-actual, environment, and error logs, then
isolates the bug to a minimal repro and bisects what changed. It
works in Claude Code, Codex, and Gemini CLI as a skill, and in
ChatGPT or Gemini chat as a pasted playbook.

A bug you cannot reproduce is a bug you cannot fix -- and a bug
report that says "it doesn't work" is a bug you cannot reproduce.

## Install

```bash
git clone https://github.com/Gamttae/agent-skill-debug-repro.git
```

Then copy the directory into your agent's skills folder (same `SKILL.md`
format works in all of them):

| Tool | Skills folder |
| --- | --- |
| Claude Code | `~/.claude/skills/debug-repro` |
| Codex | `~/.codex/skills/debug-repro` |
| Gemini CLI | `~/.gemini/skills/debug-repro` |
| ChatGPT / Gemini chat | paste `SKILL.md` into a Custom GPT's or a Gem's instructions, or attach it and say "follow this skill" |

`SKILL.md` at the repo root is the skill; `scripts/` holds its tool.

## Use the script directly

No Claude needed — the script is plain Python 3.9+, zero dependencies.

```bash
python scripts/bug_report_check.py report.md
python scripts/bug_report_check.py report.md --format json
```

It prints one line per finding (`BR001 [error] line 1: ...`) and a
summary. Exit codes: `0` clean, `2` findings, `1` usage error.

## The five debugging questions

The linter catches what is missing from the report. These catch
what is wrong with the debugging — answer each in one line:

1. What changed?
2. Can you reproduce it on demand?
3. What is the smallest repro?
4. What does the log actually say?
5. What did you assume?

If any answer is "I don't know", go back to that step. Do not fix
what you have not reproduced.

## Development

Tests need pytest (`pip install pytest`); `python -m unittest` finds
0 tests because the suite is plain test functions, not unittest.TestCase classes.

```bash
python -m pytest          # 23 tests
```

## License

MIT
