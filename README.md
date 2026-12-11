# persian

**An open-source skill that helps AI write and translate Persian (Farsi) like a careful human: natural wording, the right register, and correct typography.**

It works in Claude (claude.ai, the Claude app, Claude Code) as a skill, and in ChatGPT, Gemini and other assistants as a pasted prompt.

> **Status:** version **1.1** is in development on the [`v1.1-dev`](https://github.com/Mojtaba-Alehosseini/persian-skill/tree/v1.1-dev) branch. The plugin install and a ready-made zip in Releases arrive with the 1.1 release. Until then, use the manual install below.

---

## Why

AI models write Persian that is grammatical but easy to spot: English sentence patterns in Persian words («به عنوان یک…», «نقش مهمی ایفا می‌کند»), stiff officialese («می‌باشد»), Arabic letters (ي، ك) instead of Persian ones (ی، ک), missing half-spaces (نیم‌فاصله), English punctuation, and lines that display left-to-right. This skill targets exactly those problems.

## What it does

| | |
|---|---|
| **Translate English ↔ Persian** | A step-by-step workflow: understand the source, draft for meaning, then review for accuracy, register and natural Persian. |
| **Write and edit Persian** | Removes AI-sounding patterns and officialese; keeps one register (formal, neutral or spoken). |
| **Fix the mechanics** | A script fixes letters, half-spaces, digits, punctuation and spacing, and leaves English, code, links and data untouched. |
| **Check display** | Flags Persian lines that start with an English word, which chat apps and GitHub show left-to-right. |
| **Look up terms** | A curated list of idioms and terms with natural Persian equivalents. |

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

1. Download this repository, or clone it.
2. Make a zip of the `skills/persian` folder, so the zip contains one folder named `persian`:
   - Windows (PowerShell): `Compress-Archive -Path skills\persian -DestinationPath persian.zip`
   - macOS or Linux: `cd skills && zip -r ../persian.zip persian -x "*/__pycache__/*"`
3. In Claude, open the skills section of the settings and upload `persian.zip`.

### Claude Code

Copy the skill folder into your personal skills folder:

- macOS or Linux: `mkdir -p ~/.claude/skills && cp -r skills/persian ~/.claude/skills/`
- Windows (PowerShell): `New-Item -ItemType Directory -Force $HOME\.claude\skills | Out-Null; Copy-Item -Recurse skills\persian $HOME\.claude\skills\`

From 1.1, you can also install it as a plugin:

```text
/plugin marketplace add Mojtaba-Alehosseini/persian-skill
/plugin install persian@persian-skill
```

### ChatGPT, Gemini and other assistants

Paste [`portable/PERSIAN-PROMPT.md`](portable/PERSIAN-PROMPT.md) into the custom instructions, a project, or a Gem. For short instruction fields, use [`portable/PERSIAN-PROMPT-short.txt`](portable/PERSIAN-PROMPT-short.txt). The prompt carries the writing rules; the fixer script needs a tool that can run Python.

## Use

Just ask in your own words. The skill loads when the task involves Persian:

- "Translate this email into Persian, formal."
- «این متن را روان‌تر کن، بوی ترجمه می‌دهد.»
- "Clean up the half-spaces in this file."
- "What's a natural Persian idiom for *break the ice*?"

### The fixer on its own

Python 3.8 or newer, standard library only.

```text
python skills/persian/scripts/persian_lint.py --check draft.md          # report; exit code 1 if fixes are pending
python skills/persian/scripts/persian_lint.py --fix draft.md --out fixed.md
python skills/persian/scripts/persian_lint.py --check --style draft.md  # also flag officialese and AI phrases
```

Other options: `--bidi` (add an invisible right-to-left mark to Persian lines that start with an English word), `--digits latin|keep`, `--keep-arabic`, `--strict`, `--json`. JSON, CSV, subtitle, HTML, XML, YAML and PO files are refused unless you add `--force`: fix the text values, not the file. On Windows, prefer `--out` to piping Persian text through the console.

What the fixer never touches: code blocks and inline code, URLs, emails, HTML tags and entities, link targets, versions, IP addresses, DOIs, ISBNs, file paths, timestamps, footnote marks, Arabic quotations and ﴿…﴾. Lines you mark with `<!-- persian-lint: ignore -->`, and blocks between `<!-- persian-lint: off -->` and `<!-- persian-lint: on -->`, stay as they are.

## How it was built

The writing rules come from evidence, not opinion. AI drafts of English literary prose were compared with published Persian translations of the same passages by professional translators (Mahdi Ghabraei's *The Kite Runner*, Amir-Mahdi Haghighat's *Interpreter of Maladies*). Each recurring difference became a numbered rule with a worked example: 56 rules in [`references/pitfalls.md`](skills/persian/references/pitfalls.md). Only short samples are included; the books are not.

## Results so far

**The fixer** passes all 45 cases of a mixed-text test (Persian with English, Markdown, HTML, JSON, subtitles, code and numbers). Two other open-source Persian cleanup tools we tested scored 27 and 29 on the same cases. Running the fixer twice never changes anything (checked on 60,000 random inputs). The test suite has 235 checks: `python tests/run_tests.py`.

**Translation (early pilot).** Ten passages from *The Little Prince*, scored blind by a model from another company (Gemini 4 Hydrogen), with two published Persian translations (Abolhassan Najafi, Mohammad Ghazi) as references:

| | Accuracy | Natural Persian | Typing fixes still needed (per 1,000 characters) |
|---|---|---|---|
| Claude Sonnet 5.5 with the skill | 8.3 | **8.0** | **0** |
| Claude Sonnet 5.5 without it | 8.4 | 7.5 | 3.3 |
| Gemini 3.6 Flash with the portable prompt | 7.8 | **8.0** | 5.3 |
| Gemini 3.6 Flash without it | 8.1 | 7.2 | 3.1 |

The skill makes Persian more natural and cleanly typed. It does not yet make translations more accurate: in a few places it added or dropped small words. Fixing that is the main goal of 1.1. Ten passages and one judge are a first signal, not proof.

## Limits

- Persian → English guidance is still short.
- There is no checker yet for Word or PDF output.
- The idiom and term lists are small and still being reviewed by a native speaker.
- Iranian Persian is the default; Dari and Tajik are not covered.

## Roadmap for 1.1

- Help with every Persian answer, not only translation: register, natural wording and correct display when you simply chat with the AI in Persian.
- Plugin install with automatic updates, and a zip in Releases.
- Rules that keep translations faithful (no added or dropped words), from a larger test on *The Kite Runner* and *The Little Prince*.
- Word, PDF and PowerPoint output that renders right-to-left, with a bundled Persian font (Vazirmatn) and checkers.
- Persian → English guide, academic writing (hedges such as *may*, *suggests*), official letters, and social media posts.

## Repository layout

```text
skills/persian/          the skill (this folder is what you install)
  SKILL.md               instructions the AI reads first
  references/            rules loaded only when needed
  scripts/               persian_lint.py (fixer), lookup.py (term lookup), data/ (term lists)
portable/                prompts for ChatGPT, Gemini and other assistants
tests/                   test suite (python tests/run_tests.py)
evals/                   evaluation prompts and an earlier benchmark
```

## Contributing

Issues and pull requests are welcome, especially new rules with a real source, idioms and terms, and AI-sounding Persian patterns you keep seeing. Please run `python tests/run_tests.py` before you submit.

## License

MIT. See [LICENSE](LICENSE). Data sources and their licences are listed in [NOTICE](NOTICE).

---

## به فارسی

- **کاربرد:** این مهارت به هوش مصنوعی کمک می‌کند فارسی را طبیعی و درست بنویسد و ترجمه کند: بدون لحن ترجمه، بدون «می‌باشد» و جمله‌های اداری، با نیم‌فاصله و حروف و نشانه‌های درست فارسی.
- **نصب در Claude:** پوشهٔ `skills/persian` را زیپ کنید و در تنظیمات Claude، در بخش مهارت‌ها، بارگذاری کنید.
- **نصب در ChatGPT یا Gemini:** متن فایل `portable/PERSIAN-PROMPT.md` را در دستورالعمل‌های سفارشی بگذارید.
- **وضعیت:** نسخهٔ ۱٫۱ در حال آماده‌شدن است.
