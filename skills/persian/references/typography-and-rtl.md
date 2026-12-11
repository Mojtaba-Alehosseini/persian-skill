# typography-and-rtl.md: Persian text mechanics

The deterministic parts are enforced by `scripts/persian_lint.py` in the skill folder. This file
explains the rules behind it and, more important, the cases the script leaves to your judgment. If
you cannot run scripts (no code execution), apply sections 1 to 4 by hand; they are short.

    python3 "${CLAUDE_SKILL_DIR}/scripts/persian_lint.py" --check file.txt                 # report
    python3 "${CLAUDE_SKILL_DIR}/scripts/persian_lint.py" --fix file.txt --out fixed.txt   # fixed copy
    python3 "${CLAUDE_SKILL_DIR}/scripts/persian_lint.py" --check --style file.txt         # also flag officialese / AI phrases

`${CLAUDE_SKILL_DIR}` is the folder that holds SKILL.md. Write the Persian to a UTF-8 file and pass
the file: piping Persian through `echo` or a shell redirect can corrupt it on Windows. `--check`
exits 1 only when there are auto-fixes to apply; items that need judgment are listed but don't
change the exit code (`--strict` makes them count).

## 1. Letters: Persian, not Arabic
Persian and Arabic share a script but differ in a few letters. Mixed text is the most common
encoding tell (it comes from Arabic keyboards, copy-paste, and old PDFs).

| Wrong (Arabic) | Right (Persian) | Note |
|---|---|---|
| ي U+064A | ی U+06CC | yeh, the most common offender |
| ك U+0643 | ک U+06A9 | kaf |
| ى U+0649 | ی U+06CC | alef maksura → yeh |
| ة U+0629 | ه U+0647 | teh marbuta → heh (علاقه, not علاقة); kept before «ال» in Arabic compounds (دایرةالمعارف) |
| kashida (U+0640) | (delete) | decorative elongation; delete it in body text, but keep it in the abbreviations «هـ.ش» and «هـ.ق» |

Persian-only letters پ چ ژ گ (and ک ی) are correct; never "normalize" them to Arabic. Leave
diacritics and tanwin alone («بعداً», «مثلاً»). The hamza forms ء أ ؤ ئ are all valid Persian.
Arabic quotations (the Qur'an, a hadith, an Arabic title) keep their Arabic letters: the linter
skips lines and spans it detects as Arabic, and `--keep-arabic` turns the letter fixes off.

A kashida with spaces on both sides is a dash, not elongation (some typists use it that way:
«پر می‌کردند ـ بابا»). The linter turns that into a spaced en dash (–) and deletes the rest. <!-- persian-lint: ignore -->

## 2. ZWNJ (نیم‌فاصله, U+200C) and the ezafe
ZWNJ joins a suffix or prefix to its stem visually without a full space. This is the clearest
sign of unpolished Persian:
- «میرود» (glued) and «می رود» (full space) are both wrong; «می‌رود» is right. <!-- persian-lint: ignore -->

Required (the linter fixes the space → ZWNJ cases):
- verb prefixes: می‌رود، نمی‌خواهم
- plural and clitic ها: کتاب‌ها، خانه‌های، بچه‌هایش
- comparative and superlative: بزرگ‌تر، بزرگ‌ترین
- enclitics after silent heh: خانه‌ام، خانه‌ات، خانه‌اش، رفته‌اند، خانه‌ای (a house)

Usual: a fixed compound is written as one word with ZWNJ: کسب‌وکار، گفت‌وگو، جمع‌وجور.

Do not insert ZWNJ between separate words. Cases the linter only flags:
- bare «تر» with a space: join it if it is the comparative, leave it if it means "wet" («زمینِ تر»). <!-- persian-lint: ignore -->
- a glued «می» + verb («میرود»): usually needs «می‌رود», but not when «می» is part of the word (میز، میمون، میدان). The linter flags only glued forms of common verbs. <!-- persian-lint: ignore -->

### House style: choices, not errors
Several spellings have two correct forms. Follow the user's text; otherwise pick one form and keep
it through the document. The linter leaves these alone (except ۀ, below), and a review should not
flag them.
- Adverbial «به»: «به خوبی»، «به شدت»، «به موقع» (the Academy writes «به» separately) or
  «به‌خوبی»، «به‌شدت»، «به‌موقع» (common in edited prose).
- «هم» compounds: «همدرد» (the Academy joins them) or «هم‌درد».
- Ezafe after a silent «ه»: «خانهٔ من» or «خانه‌ی من». The single letter «ۀ» (U+06C0) and «هٔ» <!-- persian-lint: ignore -->
  (ه + U+0654) look the same; the linter stores «هٔ» so that search and sorting match.
- The ezafe kasra (U+0650): mark it only where a reader could misread, in verse, or in text for
  learners. Marking every ezafe («شریکِ تجاری»، «اتاقِ خوابِ من») looks fussy in ordinary prose.

### The ezafe written as «ه» (هکسره): an error
After a word that ends in a consonant, the ezafe is an unwritten short vowel. Typing it as «ه»
is a spelling error, common in chat:
- ✗ «کتابه من»، «دوسته خوبم»، «اسمه شما» → ✓ «کتاب من» (or «کتابِ من»)، «دوست خوبم»، «اسم شما»
- Test: put «است» where the «ه» is. If the sentence still works, the «ه» is the spoken copula,
  which is fine in informal text: «هوا خوبه» → «هوا خوب است». If the sentence breaks, the «ه» is
  an ezafe, so drop it: «کتابه من» → «کتاب است من» makes no sense, so write «کتاب من».
- The spoken «ه» that means *the* («پسره گفت»، «کتابه رو بده») is not an ezafe: a verb or «رو»
  follows it, not an owner or an adjective. It belongs in spoken style only.
- The linter doesn't catch this; check by eye.

## 3. Digits
Persian digits: ۰ ۱ ۲ ۳ ۴ ۵ ۶ ۷ ۸ ۹.
- Default: Persian digits in prose. The linter converts Latin digits and Arabic-Indic digits
  (U+0660 to U+0669) to Persian.
- Latin digits stay inside code, URLs, emails, versions (`v1.2.3`), IPs and DOIs, in tokens that
  mix letters and digits (MP3, COVID-19, iPhone15), and in a number attached to a Latin name
  (Python 3.12, ISO 9001).
- Percent after a Persian digit becomes «٪» (۵۰٪).
- Separators: the linter writes the Persian thousands separator «٬» (U+066C) in a Persian number
  («۱٬۰۰۰») and leaves a decimal point as typed («۳.۱۴»). Write the Persian decimal separator «٫»
  (U+066B) by hand if the house style wants it.
- Override with `--digits {persian,latin,keep}`.
- Units (feet → متر, °F → °C) are not a digit task. Converting them is a translation decision: by
  default keep the source unit and add the metric value in parentheses at the first mention
  (SKILL.md; `pitfalls.md` P19).

## 4. Punctuation and spacing
- Quotes: «…» (guillemets), not "…" or “…”. Nested: «… ‹…› …» or the same guillemets.
- Comma «،», semicolon «؛», question mark «؟». Period and «!» use the Latin glyph. Ellipsis «…».
- Spacing: no space before `، ؛ ؟ ! . : »` and none after `«`; one space after `، ؛ ؟ !`.
  Collapse double spaces; strip trailing spaces.
- Mixed text: the linter changes a comma, semicolon or question mark only when the nearest letter
  before it is Persian, so an English sentence inside Persian text keeps its own punctuation.
- Dashes: Persian prose uses far fewer dashes than English. Prefer a comma, a period or
  parentheses. When a dash is needed, this skill's default is a spaced en dash (–); some
  publishers use the em dash. Keep one style per document. Many dashes in a short text read as
  AI-written (`ai-tells.md` §5); the linter lists each em dash for you to judge.

## 5. Bidirectional (RTL) layout
Persian runs right-to-left, but numbers, Latin words, and some punctuation are left-to-right.
Where they meet, glyphs can land on the visually wrong side. This is layout, not characters, so the
linter cannot fully fix it. Handle it consciously:

- **Start each Persian line with a Persian word.** A paragraph takes its direction from its first
  strong letter (the rule behind `dir="auto"` and `unicode-bidi: plaintext`), so a Persian line,
  list item, heading or table cell that begins with a Latin word displays left-to-right in chat
  apps, on GitHub and in Telegram. Rewrite "React کتابخانه‌ای برای …" as «کتابخانهٔ React …».
  Digits, emoji and Markdown marks don't decide the direction; the first letter does. `--check`
  reports such lines as `bidi_start`. For plain text you can't reword, `--fix --bidi` puts an
  invisible RLM (U+200F) at the start of each such line; it skips table rows, so reword table cells.
- A number or Latin run inside Persian keeps its own LTR order. That is correct. Don't reorder
  digits.
- Parentheses and brackets mirror automatically in a proper RTL renderer: type «(۲۰۲۰)» logically
  and it displays correctly. If a bracket or digit at a boundary renders on the wrong side (common
  in plain-text fields, chat, code comments), insert a directional mark: RLM U+200F after a trailing
  Latin/number run, or LRM U+200E to isolate an LTR run. Use them sparingly, only to fix a visible
  glitch.
- Keep sentence punctuation in Persian form (، ؛ ؟) so the engine treats it as RTL and it sits on
  the correct side. A Latin «?» at the end of a Persian sentence is the classic "question mark on
  the wrong side" bug, and a sentence that ends on a Latin word is the most likely place for it.
- For mixed Persian + English UI strings, wrap the Latin span in its own element with `dir="ltr"`
  rather than trusting auto-detection.

## 6. Dates and calendars
- Iran uses the Jalali (Hijri-Shamsi) calendar. When the calendar matters, state it or convert
  explicitly; don't silently assume Gregorian.
- Write dates with Persian digits in prose: ۲۷ خرداد ۱۴۰۳ or ۱۴۰۳/۳/۲۷.

## 7. What the linter does vs. leaves to you
| Deterministic (linter) | Needs judgment (you) |
|---|---|
| ي/ك/ى/ة → Persian; kashida removal; spaced kashida → en dash; ۀ → هٔ | the ezafe written as «ه» (هکسره) |
| digit conversion with protected spans; «٪» and «٬» | the decimal «٫»; unit conversion (a translation decision, SKILL.md) |
| ، ؛ ؟ «» … and spacing, in Persian context only | comparative «تر» vs "wet"; glued «می» |
| ZWNJ for «می/نمی»، «ها»، «ترین» and heh enclitics | house-style choices (§2) |
| flags (never fixes): em dash, `--style` phrases, `bidi_start` | a line that starts with a Latin word: reword it, or `--bidi` for plain text |

## 8. Rendering Persian in files (RTL + alignment + font)
The linter fixes characters; a file also needs direction, alignment and a Persian font. The full
recipes are in `files.md`. The rules that matter most:

- **Direction and alignment:** every Persian paragraph is RTL, aligned to its start. In a bidi
  paragraph both Word and LibreOffice read `w:jc` logically, so `w:jc="right"` lands on the visual
  left. Use `start` (docx-js `AlignmentType.START`), never `right`.
- **Font:** set a Persian font as the complex-script font (`w:cs`) with its own size and bold
  (`w:szCs`, `w:bCs`). The skill bundles Vazirmatn in `assets/fonts/`; install it before converting
  to PDF, or the converter silently falls back to another font.
- **Valid XML:** do not hand-append elements to `w:pPr` or `w:rPr`: their order is fixed by the
  schema and Word may reject a file in the wrong order. Use `scripts/docx_rtl.py` for python-docx.
- **Check before delivering:** run `scripts/verify_docx.py` on Word files and
  `scripts/verify_pdf.py --source` on PDFs, then look at the page image.
- **HTML:** `<html lang="fa" dir="rtl">`, `text-align: start`, a Persian font, code in `dir="ltr"`.
