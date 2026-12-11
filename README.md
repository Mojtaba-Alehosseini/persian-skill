# persian

**An open-source skill that helps AI write and translate Persian (Farsi) like a careful human: natural wording, the right register, and correct typography.**

It works in Claude (claude.ai, the Claude app, Claude Code) as a skill or plugin, and in ChatGPT, Gemini and other assistants as a pasted prompt.

[![tests](https://github.com/Mojtaba-Alehosseini/persian-skill/actions/workflows/tests.yml/badge.svg)](https://github.com/Mojtaba-Alehosseini/persian-skill/actions/workflows/tests.yml) · Version 1.1 · [What changed](CHANGELOG.md) · [به فارسی](README.fa.md)

---

## Why

AI models write Persian that is grammatical but easy to spot: English sentence patterns in Persian words («به عنوان یک…», «نقش مهمی ایفا می‌کند»), stiff officialese («می‌باشد»), Arabic letters (ي، ك) instead of Persian ones (ی، ک), missing half-spaces (نیم‌فاصله), English punctuation, and lines that display left-to-right. This skill targets exactly those problems.

## What it does

| | |
|---|---|
| **Translate English ↔ Persian** | Faithful first: nothing added, nothing dropped. Understand the source, draft for meaning, then review for accuracy, register and natural Persian. Persian → English has its own guide (gender of «او», taarof, Jalali dates). |
| **Answer and write in Persian** | In any Persian chat, not only translation: the right register (formal, neutral or spoken), no AI-sounding patterns or officialese, correct display. |
| **Fix the mechanics** | A script fixes letters, half-spaces, digits, punctuation and spacing, and leaves English, code, links and data untouched. |
| **Word and PDF files** | Right-to-left documents with the bundled Vazirmatn font, and checkers for Word and PDF output. |
| **Check display** | Flags Persian lines that start with an English word, which chat apps and GitHub show left-to-right. |
| **Look up terms** | A curated list of idioms and terms with natural Persian equivalents, each with its sense. |

## Example: the fixer

Input:

```text
براي نصب , دستور `pip install -r requirements.txt` را بزنيد و فايل ها را در 3 دقيقه بسازيد. نسخه Python 3.12 لازم است ; سوالي هست?
```

Output of `persian_lint.py --fix`:

```text
برای نصب، دستور `pip install -r requirements.txt` را بزنید و فایل‌ها را در ۳ دقیقه بسازید. نسخه Python 3.12 لازم است؛ سوالی هست؟
```

Persian letters, punctuation, the half-space in «فایل‌ها» and the digit in Persian prose are fixed. The code and «Python 3.12» are not touched.

## Install

### Claude app or claude.ai

1. Download `persian.zip` from the [latest release](https://github.com/Mojtaba-Alehosseini/persian-skill/releases/latest).
2. In Claude, open the skills section of the settings and upload it.

To build the zip yourself: `python tools/release.py build` writes `dist/persian.zip`.

### Claude Code

Install it as a plugin, and it updates with each release:

```text
/plugin marketplace add Mojtaba-Alehosseini/persian-skill
/plugin install persian@persian-skill
```

Or copy the skill folder into your personal skills folder:

- macOS or Linux: `mkdir -p ~/.claude/skills && cp -r skills/persian ~/.claude/skills/`
- Windows (PowerShell): `New-Item -ItemType Directory -Force $HOME\.claude\skills | Out-Null; Copy-Item -Recurse skills\persian $HOME\.claude\skills\`

### ChatGPT, Gemini and other assistants

Paste [`portable/PERSIAN-PROMPT.md`](portable/PERSIAN-PROMPT.md) into the custom instructions, a project, or a Gem. For short instruction fields, use [`portable/PERSIAN-PROMPT-short.txt`](portable/PERSIAN-PROMPT-short.txt). The prompt carries the writing rules; the fixer script needs a tool that can run Python.

## Use

Just ask in your own words. The skill loads when the task involves Persian:

- "Translate this email into Persian, formal."
- «این متن را روان‌تر کن، بوی ترجمه می‌دهد.»
- «یه نامهٔ رسمی برای مرخصی بنویس.»
- "Clean up the half-spaces in this file."
- "Make this report a right-to-left Word file."
- "What's a natural Persian idiom for *break the ice*?"

### The fixer on its own

Python 3.10 or newer, standard library only. Tested on Linux and Windows.

```text
python skills/persian/scripts/persian_lint.py --check draft.md          # report; exit code 1 if fixes are pending
python skills/persian/scripts/persian_lint.py --fix draft.md --out fixed.md
python skills/persian/scripts/persian_lint.py --check --style draft.md  # also flag officialese and AI phrases
```

Other options: `--bidi` (add an invisible right-to-left mark to Persian lines that start with an English word), `--digits latin|keep`, `--keep-arabic`, `--strict`, `--json`. JSON, CSV, subtitle, HTML, XML, YAML and PO files are refused unless you add `--force`: fix the text values, not the file. On Windows, prefer `--out` to piping Persian text through the console.

What the fixer never touches: code blocks and inline code, URLs, emails, HTML tags and entities, link targets, versions, IP addresses, DOIs, ISBNs, file paths, timestamps, footnote marks, Arabic quotations and ﴿…﴾. Lines you mark with `<!-- persian-lint: ignore -->`, and blocks between `<!-- persian-lint: off -->` and `<!-- persian-lint: on -->`, stay as they are.

## How it was built

The writing rules come from evidence, not opinion. AI drafts of English literary prose were compared with published Persian translations of the same passages by professional translators (Mahdi Ghabraei's *The Kite Runner*, Amir-Mahdi Haghighat's *Interpreter of Maladies*). Each recurring difference became a numbered rule with a worked example: 62 rules in [`references/pitfalls.md`](skills/persian/references/pitfalls.md). Only short samples are included; the books are not.

## Results

**The fixer** passes all 45 cases of a mixed-text test (Persian with English, Markdown, HTML, JSON, subtitles, code and numbers). Two other open-source Persian cleanup tools we tested scored 27 and 29 on the same cases. Running the fixer twice never changes anything (checked on 60,000 random inputs). The test suite has 322 checks and runs on every push: `python tests/run_tests.py`.

**Translation.** 43 passages from *The Kite Runner* and *The Little Prince*, translated by Claude Sonnet 5.5 three ways and scored blind by two Gemini models, with published Persian translations as references (Mahdi Ghabraei; Abolhassan Najafi and Mohammad Ghazi):

| Claude Sonnet 5.5 | Accuracy (out of 10) | Natural Persian | Words added | Words dropped |
|---|---|---|---|---|
| with the 1.1 skill | **8.6 / 9.5** | **8.0 / 8.8** | **6 / 4** | **3 / 5** |
| with the earlier skill | 8.2 / 9.1 | 7.7 / 8.7 | 15 / 14 | 12 / 18 |
| with no skill | 8.2 / 9.0 | 7.8 / 8.7 | 11 / 12 | 9 / 15 |

Each cell shows the two judges. With 1.1, added or dropped words fell to a third of the earlier skill's count and to under half of the no-skill count, and accuracy rose by 0.35 to 0.53 points (the 95% intervals stay above zero). One run per setup and AI judges: a solid signal, not a final verdict. The [evals](evals/) hold 22 more cases for `claude plugin eval`.

## Limits

- Iranian Persian is the default; Dari and Tajik are not covered.
- The idiom and term lists are small and still being reviewed by a native speaker.
- PowerPoint has guidance but no checker of its own: convert the deck to PDF and check that.

## Repository layout

```text
skills/persian/          the skill (this folder is what you install)
  SKILL.md               instructions the AI reads first
  references/            rules loaded only when needed
  scripts/               persian_lint.py (fixer), lookup.py (terms), Word and PDF tools, data/ (term lists)
  assets/fonts/          Vazirmatn (SIL Open Font License)
.claude-plugin/          plugin and marketplace manifests
portable/                prompts for ChatGPT, Gemini and other assistants
tests/                   test suite (python tests/run_tests.py)
evals/                   eval cases for claude plugin eval, and an earlier benchmark
tools/release.py         version check and zip build
```

## Contributing

Issues and pull requests are welcome, especially new rules with a real source, idioms and terms, and AI-sounding Persian patterns you keep seeing. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

MIT. See [LICENSE](LICENSE). Data sources and their licences are listed in [NOTICE](NOTICE).

---

## به فارسی

- **کاربرد:** این مهارت به هوش مصنوعی کمک می‌کند فارسی را طبیعی و درست بنویسد و ترجمه کند: بدون لحن ترجمه، بدون «می‌باشد» و جمله‌های اداری، با نیم‌فاصله و حروف و نشانه‌های درست فارسی.
- **نصب در Claude:** فایل `persian.zip` را از بخش Releases بگیرید و در تنظیمات Claude، در بخش مهارت‌ها، بارگذاری کنید.
- **نصب در ChatGPT یا Gemini:** متن فایل `portable/PERSIAN-PROMPT.md` را در دستورالعمل‌های سفارشی بگذارید.
- **راهنمای کامل فارسی:** [README.fa.md](README.fa.md)
