# Contributing

Thank you for helping. The most useful contributions are:

- a rule for `skills/persian/references/pitfalls.md`, with a real source: a published translation, or a
  machine draft next to the corrected Persian;
- an idiom or term for `skills/persian/scripts/data/idioms.tsv` or `glossary.tsv`, with its sense;
- an AI-sounding Persian pattern you keep seeing, for `references/ai-tells.md`;
- a fixer bug: the input, what you got, and what you expected.

## Before you open a pull request

```text
python tests/run_tests.py            # all checks must pass (Python 3.10 or newer)
python tools/release.py check        # versions agree, SKILL.md fits claude.ai
```

Fixer changes start with a failing test in `tests/test_regressions.py`, then the fix. A second run of the
fixer must never change anything.

## House rules

- **P-numbers are stable.** Never renumber or reuse a rule ID; retire it instead.
- **Term lists:** columns are EN, FA, SENSE, NOTE, MATCH (tab-separated). Give every entry a sense, and
  alternatives separated by a slash with a space on each side (` / `).
- **Persian text in this repository** passes the fixer: `python skills/persian/scripts/persian_lint.py --check FILE`.
- **No book text.** Use short samples only, with the source named. Corpora stay outside the repository.
- **SKILL.md** keeps its frontmatter to `name`, `description` (200 characters at most), `license` and `metadata`.
- A release bumps the version in three places: `SKILL.md` (`metadata.version`), `.claude-plugin/plugin.json`
  and a new top entry in `CHANGELOG.md`. Then tag `vX.Y.Z`; the release workflow builds the zip.

Questions and ideas are welcome as issues, in English or Persian.
