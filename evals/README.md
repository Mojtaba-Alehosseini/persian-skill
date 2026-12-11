# Evals

22 cases in the `claude plugin eval` format: each folder has a `prompt.md` and a `graders/` folder.
Regex graders check mechanics and words that must stay (for example «شراب» and «مست»); an LLM grader
checks meaning and register.

Run from the repository root:

```text
claude plugin eval . --runs 1 --allow-tools Bash Write     # all cases, one run each
claude plugin eval . --tag mechanics                       # only the fixer cases
claude plugin eval . --case fix-mechanics                  # one case
```

Each case also runs without the plugin, and the report shows the difference. `Bash` lets the skill run
its fixer; `docx-rtl` also needs `Write` and the `python-docx` package.

| Tag | Cases |
|---|---|
| translation | English → Persian (memoir, dialogue, wine, units, passives, science hedges, an instruction hidden in the source) and Persian → English (power cut, taarof) |
| mechanics | letters, half-spaces, digits, punctuation, English inside Persian lines, Markdown with code and links |
| writing, chat, display | removing AI tells, an idiom, casual chat, a formal letter asked for casually, code in an answer, lines that start with a Latin word |
| trigger | a Persian request that should load the skill, and an English task that should not produce Persian |
| files | a right-to-left Word file checked with `verify_docx.py` |

The earlier with/without-skill benchmark (version 1, September 2026) is in [BENCHMARK.md](BENCHMARK.md)
and [benchmark/](benchmark/).
