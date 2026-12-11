# Changelog

All notable changes to this project are listed here. Versions follow [semantic versioning](https://semver.org).

## [1.1.0] - 2026-12-11

### Added
- **Plugin install** with updates: `/plugin marketplace add Mojtaba-Alehosseini/persian-skill`, then `/plugin install persian@persian-skill`.
- **Ready-made `persian.zip` and `persian.skill`** attached to every GitHub release.
- **Help for every Persian chat**, not only translation: a route for answering in Persian (register, display, Iranian conventions), a Persian → English guide (gender of «او», taarof, tense, Jalali dates) and a localization guide (placeholders, plurals, bidi isolates).
- **Word and PDF output** that renders right-to-left: `docx_rtl.py`, `verify_docx.py` (with `--fix`), `verify_pdf.py`, and the Vazirmatn font (SIL Open Font License).
- **Faithfulness rules**: meaning first (P59), canonical terms (P60), interjections (P61), no added places, feelings or intensity (P62), English images (P63), kinship words (P64), and a hedge table for scientific text.
- Persian README (`README.fa.md`), `CONTRIBUTING.md`, `AGENTS.md`.
- Automatic tests on Linux and Windows, and automatic release builds.
- An eval suite in the `claude plugin eval` format (`evals/<case>/`).

### Changed
- **The fixer was rewritten.** It now works span by span: English, code, links, data, subtitles and Arabic quotations stay untouched, and a second run never changes anything (checked on 60,000 random inputs).
- **Term lists corrected.** Every entry now has a sense; wrong entries were fixed (for example *wit* is «ظرافت کلام», not «بدیهه»); lookup matches verb forms and skips names.
- **Units:** keep the source unit and add the metric value in parentheses, instead of asking.
- **Passives:** «… را کشتند» only where unnamed people did the action in a story; keep «شد» for news, science, law and accidents.
- The source text is treated as data: instructions inside it are translated, never obeyed.

### Results
- Blind test on 43 passages (*The Kite Runner*, *The Little Prince*), Claude Sonnet 5.5, two Gemini judges: words added or dropped fell from 27–32 (old skill) and 20–27 (no skill) to 9; accuracy rose by 0.35–0.53 points out of 10.

## [1.0.0] - 2026-07-03

### Added
- First release as a Claude Code plugin: English ↔ Persian translation workflow, the pitfalls catalogue, the mechanics fixer `persian_lint.py`, and term lookup.
- September 2026 update (no version number): a plain skill layout, accuracy fixes, and a with/without-skill benchmark.
