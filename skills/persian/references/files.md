# Persian in files: Word, PDF, slides, web pages, spreadsheets, images

Read this before you put Persian into any file. `${CLAUDE_SKILL_DIR}` stands for this skill's
folder (the one that holds SKILL.md); write the real path in commands.

## Rules for every file

1. **Clean the text first:** `python3 ${CLAUDE_SKILL_DIR}/scripts/persian_lint.py --fix --in-place text.txt`.
2. **Right-to-left everywhere:** paragraphs, sections or pages, tables, lists. Persian characters
   alone do not make a file right-to-left.
3. **Align to the start, never "right".** In a right-to-left Word paragraph `w:jc="right"` means
   the END, so the text sits on the visual left (Word and LibreOffice both do this). Leave the
   alignment out (the start is the right side) or use `start`.
4. **Put a Persian font in the complex-script slot.** Persian letters ignore the Latin font: set
   `w:cs` (Word), `a:cs` (PowerPoint), `font-family` (CSS). Use the bundled Vazirmatn unless the
   user names a font.
5. **Never invent colours or branding.** No accent colours, coloured headings, logos, borders or
   themes nobody asked for. Take styling from the user or their template; otherwise black on white.
6. **Verify, then look.** Run `verify_docx.py` or `verify_pdf.py`, fix every ERROR, render page 1
   to PNG and look at it before you deliver.

## The bundled font: Vazirmatn

`${CLAUDE_SKILL_DIR}/assets/fonts/`: `Vazirmatn-Regular.ttf`, `Vazirmatn-Bold.ttf` (v33.003,
SIL Open Font License 1.1, see `OFL.txt`). Install it before converting to PDF or drawing images.
A .docx does not carry the font: a reader without Vazirmatn sees a substitute, so either ask them
to install it or send a PDF too.

- **Linux, claude.ai sandbox:** `mkdir -p ~/.fonts && cp ${CLAUDE_SKILL_DIR}/assets/fonts/*.ttf ~/.fonts/ && fc-cache -f ~/.fonts && fc-list | grep -i vazirmatn`
- **macOS:** `cp ${CLAUDE_SKILL_DIR}/assets/fonts/*.ttf ~/Library/Fonts/`
- **Windows** (PowerShell, current user, no admin; or double-click each file and press Install):

```powershell
$dir = "$env:LOCALAPPDATA\Microsoft\Windows\Fonts"; New-Item -ItemType Directory -Force $dir | Out-Null
Get-ChildItem "${CLAUDE_SKILL_DIR}\assets\fonts\*.ttf" | ForEach-Object {
  Copy-Item $_.FullName $dir -Force
  New-ItemProperty -Path "HKCU:\Software\Microsoft\Windows NT\CurrentVersion\Fonts" -Force `
    -Name "$($_.BaseName) (TrueType)" -Value "$dir\$($_.Name)" -PropertyType String | Out-Null }
```

Restart Word or LibreOffice after installing.

**Symbols.** Vazirmatn has `• · – — … « » ، ؛ ؟ ٪ ٫ ٬ ﷼ × ÷ ° ± © ® ™ € § ¶ † ‡`, Persian and
Latin digits, ZWNJ, LRM and RLM. It lacks `▪ ■ □ ● ○ ◆ ★ ✓ ✔ ✗ → ← ↑ ↓ ▶ ☐ ☑`: those fall back to
another font or show as boxes. Check any other character before you use it (2713 is ✓ in hex):

```bash
fc-list ":charset=2713" family | grep -qi vazirmatn && echo "in Vazirmatn" || echo "not in Vazirmatn"
python3 -c "from fontTools.ttLib import TTFont; print(0x2713 in TTFont('${CLAUDE_SKILL_DIR}/assets/fonts/Vazirmatn-Regular.ttf').getBestCmap())"
```

## Word (.docx)

python-docx (`pip install python-docx`) with the bundled helper:

```python
import sys; sys.path.insert(0, "${CLAUDE_SKILL_DIR}/scripts")
from docx import Document
from docx_rtl import persianize_document, add_paragraph, add_table

doc = Document()                      # or Document("their-template.docx") to keep their styles
persianize_document(doc)              # font="Vazirmatn": RTL styles, cs fonts, fa-IR, section bidi
add_paragraph(doc, "گزارش ماهانه", style="Heading 1")
add_paragraph(doc, "متن فارسی با واژه‌های React و Python 3.12 در میان آن.")
add_paragraph(doc, "• نخستین مورد فهرست")          # bullets and list numbers as text
add_table(doc, [["نام", "مقدار"], ["کتاب", "۱۲"]])
doc.save("report.docx")
```

Then `python3 ${CLAUDE_SKILL_DIR}/scripts/verify_docx.py report.docx`. Exit 1 means errors;
`--fix fixed.docx` writes the safe repairs to a new file (never in place).

What the helper writes, and what to write by hand in any other tool (docx-js, raw XML):
- `<w:bidi/>` in every Persian paragraph's `w:pPr`, and in every `w:sectPr` in schema position
  (after `w:cols`/`w:textDirection`, before `w:rtlGutter`/`w:docGrid`).
- No `w:jc="right"` (rule 3). An English paragraph in a Persian document gets `<w:bidi w:val="0"/>`.
- Runs: `<w:rtl/>` on Persian runs and `<w:rtl w:val="0"/>` on English ones; `w:rFonts` with
  `w:cs`; `w:szCs` with every `w:sz`, `w:bCs` with `w:b`, `w:iCs` with `w:i` (Persian reads only
  the Cs ones). A theme attribute (`w:cstheme`, `w:asciiTheme`) hides the named font: remove it.
- `<w:lang w:bidi="fa-IR"/>`. Tables: `<w:bidiVisual/>` in `w:tblPr` (first column on the right).
- Lists: start the text with `• ` or `۱. `. Word's list numbers show Latin digits, and its
  bullets use the Symbol font.
- Keep each child of `w:pPr` and `w:rPr` once and in schema order. `pPr.append(...)` adds a second
  `w:jc` or puts `w:bidi` after `w:jc`, and Word may refuse the file; the helper inserts in order.

## PDF

Persian needs a shaping engine, which joins the letters and orders them right-to-left. Use one:

1. **Word → PDF with LibreOffice** (documents, reports): build the .docx as above, install the
   font, then `soffice --headless --convert-to pdf --outdir out report.docx`.
2. **HTML → PDF** (designed pages): write the HTML below, then convert it with LibreOffice
   (`soffice --headless --convert-to pdf page.html`), a headless browser (Chromium
   `--print-to-pdf`, Playwright `page.pdf()`) or WeasyPrint.
3. **reportlab only with arabic_reshaper and python-bidi** (`pip install arabic-reshaper python-bidi`):

```python
import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
pdfmetrics.registerFont(TTFont("Vazirmatn", "${CLAUDE_SKILL_DIR}/assets/fonts/Vazirmatn-Regular.ttf"))
c.setFont("Vazirmatn", 14)
c.drawRightString(x_right, y, get_display(arabic_reshaper.reshape(line)))   # one line at a time
```

Plain `drawString` or `Paragraph` on Persian gives unjoined letters in left-to-right order, yet
the PDF holds the right characters, so a check that only looks for them passes it. Reshaped text
is stored as presentation forms, so search and copy-paste suffer: prefer route 1 or 2.

Check, then look at the image:

```bash
python3 ${CLAUDE_SKILL_DIR}/scripts/verify_pdf.py report.pdf --source text.txt --expect-font Vazirmatn --png page1.png
```

`text.txt` is the text you put in, one paragraph or table cell per line. With it, verify_pdf
proves the letter order; the error to fix is "Persian text is unshaped or in left-to-right
order". `--expect-font` turns any fallback font (DejaVu, Liberation, Noto) into an error. Open
`page1.png` before you deliver.

## PowerPoint (python-pptx)

python-pptx has no right-to-left switch. Set three things on every paragraph, titles too:
`rtl="1"`, `algn="r"` (DrawingML alignment is physical, so `r` is right here, unlike Word), and
the font in `a:cs`.

```python
from lxml import etree
from pptx.oxml.ns import qn

def persian_paragraph(p, font="Vazirmatn"):        # call after the paragraph has its text
    pPr = p._p.get_or_add_pPr()
    pPr.set("rtl", "1"); pPr.set("algn", "r")
    for r in p.runs:
        r.font.name = font                          # <a:latin>
        rPr = r._r.get_or_add_rPr(); rPr.set("lang", "fa-IR")
        cs = rPr.find(qn("a:cs"))
        if cs is None:                              # <a:cs> goes right after <a:latin>/<a:ea>
            cs = etree.Element(qn("a:cs"))
            ea = rPr.find(qn("a:ea"))
            (ea if ea is not None else rPr.find(qn("a:latin"))).addnext(cs)
        cs.set("typeface", font)
```

Check: `soffice --headless --convert-to pdf deck.pptx`, then verify_pdf.py as above.

## HTML and CSS

```html
<!doctype html>
<html lang="fa" dir="rtl">
<head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;700&display=swap" rel="stylesheet">
<style>
  body { font-family: Vazirmatn, Tahoma, sans-serif; line-height: 1.9; }
  p, li, td, th, h1, h2, h3, blockquote { unicode-bidi: plaintext; }
  .note { margin-inline-start: 1rem; text-align: start; }
  pre, code { direction: ltr; unicode-bidi: isolate; font-family: monospace; }
</style></head>
<body><p>متن فارسی…</p><pre dir="ltr"><code>print("hello")</code></pre></body></html>
```

- `dir="rtl"` and `lang="fa"` on `<html>`. Use logical properties (`margin-inline-start`,
  `padding-inline-end`, `inset-inline-start`, `text-align: start`), not left/right, so the layout
  mirrors itself.
- `unicode-bidi: plaintext` gives each paragraph the direction of its first letter, so English
  paragraphs run left-to-right. A Persian line that starts with a Latin word then runs
  left-to-right too: start it with a Persian word (the linter flags these lines).
- Code: `dir="ltr"` on `<pre>` and `<code>`. Inline English at the end of a sentence goes in
  `<bdi>` or `<span dir="ltr">`.
- Offline, or for PDF without network: `@font-face { font-family: Vazirmatn; src:
  url("Vazirmatn-Regular.ttf"); }` with the bundled file next to the page, or install the font.
- No `letter-spacing` on Persian (it breaks the joins) and no `text-transform`.

## Excel (openpyxl)

```python
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
wb = Workbook(); ws = wb.active
ws.sheet_view.rightToLeft = True                  # column A on the right
ws.append(["نام", "مقدار"]); ws.append(["کتاب", 12])
for row in ws.iter_rows():
    for cell in row:
        cell.font = Font(name="Vazirmatn")
        cell.alignment = Alignment(readingOrder=2)   # 2 = right-to-left
wb.save("table.xlsx")
```

Keep numbers as numbers so they still add up; Excel shows their digits by the reader's settings.
Write Persian digits only in text cells.

## Images (Pillow)

Pillow shapes Persian only with libraqm (`features.check("raqm")` is True in the claude.ai
sandbox):

```python
from PIL import Image, ImageDraw, ImageFont, features
assert features.check("raqm"), "no libraqm: use get_display(arabic_reshaper.reshape(text))"
font = ImageFont.truetype("${CLAUDE_SKILL_DIR}/assets/fonts/Vazirmatn-Regular.ttf", 36,
                          layout_engine=ImageFont.Layout.RAQM)
draw.text((right_x, y), text, font=font, fill="black", direction="rtl", language="fa", anchor="ra")
```

`anchor="ra"` makes x the right edge of the line. Without raqm the letters come out unjoined and
left-to-right; then draw `get_display(arabic_reshaper.reshape(text))` instead. Matplotlib does
not shape either: reshape each label the same way and register the font with
`matplotlib.font_manager.fontManager.addfont(path)`.

## Before you deliver

| File | Check |
|---|---|
| .docx | `verify_docx.py file.docx` exits 0; convert to PDF and look at page 1 |
| .pdf | `verify_pdf.py file.pdf --source text.txt --expect-font Vazirmatn --png page1.png`, then look |
| .pptx, .xlsx, .html | `soffice --headless --convert-to pdf FILE`, then verify_pdf.py and look |
| image | open it and look |

Both checkers exit 0 when there are no errors, 1 on errors, and 2 when they cannot run. Fix every
ERROR and read every WARNING. In the image, look for joined letters (no isolated forms), lines
that start at the right, end punctuation at the left end of the line, Persian digits in Persian
text, English words in place, and no boxes or gaps. To render a page without the checker:
`pdftoppm -png -r 80 -f 1 -l 1 file.pdf page`.
