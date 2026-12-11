"""File output (references/files.md): the bundled fonts, verify_pdf.py on the two fixtures,
verify_docx.py on good, broken and --fix'ed files, the docx_rtl.py helper, and a docx -> LibreOffice
-> PDF round trip. Parts that need poppler/pypdf, python-docx or LibreOffice are skipped, with a
note, when those are missing."""
import atexit
import os
import shutil
import subprocess
import sys
import tempfile
import types
import zipfile

from harness import ROOT, SCRIPTS, check

FIXTURES = os.path.join(ROOT, "tests", "fixtures")
FONTS = os.path.join(ROOT, "skills", "persian", "assets", "fonts")
sys.path.insert(0, FIXTURES)
import make_fixtures  # noqa: E402  (soffice_pdf; does nothing on import)

BROKEN = os.path.join(FIXTURES, "fa-broken-reportlab.pdf")
GOOD = os.path.join(FIXTURES, "fa-good-libreoffice.pdf")
SOURCE = os.path.join(FIXTURES, "fa-source.txt")
ORDER_MSG = "Persian text is unshaped or in left-to-right order"


def run(script, *args):
    r = subprocess.run([sys.executable, os.path.join(SCRIPTS, script)] + list(args),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    return r.returncode, r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")


def skip(what, why):
    print("test_files: skipped %s (%s)" % (what, why))


def has_module(name):
    try:
        __import__(name)
        return True
    except ImportError:
        return False


POPPLER = all(shutil.which(t) for t in ("pdftotext", "pdffonts"))
PYPDF = has_module("pypdf")
DOCX = has_module("docx")
LIBREOFFICE = make_fixtures.soffice() is not None and shutil.which("fc-list") is not None
TMP = tempfile.mkdtemp(prefix="fa-files-")
atexit.register(shutil.rmtree, TMP, ignore_errors=True)

# --- bundled fonts --------------------------------------------------------------------------------
check("fonts: exactly the two TTFs and the licence", sorted(os.listdir(FONTS)),
      ["OFL.txt", "Vazirmatn-Bold.ttf", "Vazirmatn-Regular.ttf"])
with open(os.path.join(FONTS, "OFL.txt"), encoding="utf-8") as fh:
    ofl = fh.read()
check("fonts: SIL OFL 1.1", "SIL OPEN FONT LICENSE Version 1.1" in ofl and "Vazirmatn Project Authors" in ofl, True)
for ttf in ("Vazirmatn-Regular.ttf", "Vazirmatn-Bold.ttf"):
    with open(os.path.join(FONTS, ttf), "rb") as fh:
        check("fonts: %s is a static TrueType file" % ttf, fh.read(4), b"\x00\x01\x00\x00")

# --- verify_pdf on the fixtures ---------------------------------------------------------------------
if not (POPPLER or PYPDF):
    skip("verify_pdf tests", "neither poppler-utils nor pypdf is installed")
else:
    code, out = run("verify_pdf.py", BROKEN, "--source", SOURCE, "--expect-font", "Vazirmatn")
    check("verify_pdf: broken reportlab PDF fails", code, 1)
    check("verify_pdf: broken PDF says unshaped / left-to-right", ORDER_MSG in out, True)
    code, out = run("verify_pdf.py", BROKEN)
    check("verify_pdf: broken PDF fails without --source (common words)", (code, ORDER_MSG in out), (1, True))
    code, out = run("verify_pdf.py", GOOD, "--source", SOURCE, "--expect-font", "Vazirmatn")
    check("verify_pdf: LibreOffice PDF passes", code, 0)
    check("verify_pdf: LibreOffice PDF has no errors", "ERROR" in out, False)
    code, out = run("verify_pdf.py", GOOD)
    check("verify_pdf: LibreOffice PDF passes without --source", code, 0)
    code, out = run("verify_pdf.py", GOOD, "--expect-font", "IRANSans")
    check("verify_pdf: wrong expected font is an error", (code, "expected font IRANSans" in out), (1, True))
    code, out = run("verify_pdf.py", os.path.join(TMP, "missing.pdf"))
    check("verify_pdf: missing file exits 2", code, 2)
    code, out = run("verify_pdf.py", SOURCE)
    check("verify_pdf: a text file is not a PDF", (code, "not a PDF" in out), (1, True))
    if shutil.which("pdftoppm"):
        png = os.path.join(TMP, "page1.png")
        code, out = run("verify_pdf.py", GOOD, "--png", png)
        with open(png, "rb") as fh:
            check("verify_pdf: --png renders page 1", (code, fh.read(4), png in out), (0, b"\x89PNG", True))
    else:
        skip("verify_pdf --png", "pdftoppm not found")
    if PYPDF:
        import verify_pdf
        real_shutil = verify_pdf.shutil
        verify_pdf.shutil = types.SimpleNamespace(which=lambda name: None)  # pretend poppler is missing
        try:
            with open(SOURCE, encoding="utf-8") as fh:
                src = fh.read()
            errs = verify_pdf.verify(BROKEN, src, "Vazirmatn")[2]
            check("verify_pdf (pypdf): broken PDF fails", any(ORDER_MSG in e for e in errs), True)
            check("verify_pdf (pypdf): LibreOffice PDF passes", verify_pdf.verify(GOOD, src, "Vazirmatn")[2], [])
        finally:
            verify_pdf.shutil = real_shutil

# --- verify_docx on hand-made packages (stdlib only) --------------------------------------------------
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" mc:Ignorable="w14"')
DECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
CT = "application/vnd.openxmlformats-officedocument.wordprocessingml."
FA1 = "این یک متن فارسی است."
STYLES = ('<w:styles %s><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Vazirmatn" w:hAnsi="Vazirmatn" '
          'w:cs="Vazirmatn"/><w:sz w:val="22"/><w:szCs w:val="22"/><w:lang w:val="en-US" w:bidi="fa-IR"/>'
          '</w:rPr></w:rPrDefault></w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal">'
          '<w:name w:val="Normal"/></w:style></w:styles>' % NS)
SECT_OK = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:bidi/><w:docGrid w:linePitch="360"/></w:sectPr>'
SECT_NO_BIDI = '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:docGrid w:linePitch="360"/></w:sectPr>'


def para(text, ppr="<w:bidi/>", rpr="<w:rtl/>"):
    return "<w:p><w:pPr>%s</w:pPr><w:r><w:rPr>%s</w:rPr><w:t>%s</w:t></w:r></w:p>" % (ppr, rpr, text)


def make_docx(name, body, header=None, styles=STYLES):
    path = os.path.join(TMP, name)
    rels = '<Relationship Id="rId1" Type="%sstyles" Target="styles.xml"/>' % RT
    over = '<Override PartName="/word/styles.xml" ContentType="%sstyles+xml"/>' % CT
    if header:
        rels += '<Relationship Id="rId2" Type="%sheader" Target="header1.xml"/>' % RT
        over += '<Override PartName="/word/header1.xml" ContentType="%sheader+xml"/>' % CT
    parts = [
        ("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
         '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
         '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" '
         'ContentType="%sdocument.main+xml"/>%s</Types>' % (CT, over)),
        ("_rels/.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
         '<Relationship Id="rId1" Type="%sofficeDocument" Target="word/document.xml"/></Relationships>' % RT),
        ("word/document.xml", "<w:document %s><w:body>%s</w:body></w:document>" % (NS, body)),
        ("word/_rels/document.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
         'relationships">%s</Relationships>' % rels),
        ("word/styles.xml", styles),
    ]
    if header:
        parts.append(("word/header1.xml", "<w:hdr %s>%s</w:hdr>" % (NS, header)))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, xml in parts:
            z.writestr(n, DECL + xml)
    return path


def part(path, name="word/document.xml"):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode("utf-8")


good = make_docx("good.docx", para(FA1) + para("کتاب‌ها را روی میز گذاشتم.") + SECT_OK)
code, out = run("verify_docx.py", good)
check("verify_docx: correct hand-made docx passes", (code, "ERROR" in out), (0, False))

bad = make_docx("bad.docx", para(FA1, ppr='<w:bidi/><w:jc w:val="right"/>') + SECT_NO_BIDI)
code, out = run("verify_docx.py", bad)
check("verify_docx: jc=right + section without bidi fails", code, 1)
check("verify_docx: reports jc=right as the visual left", "aligned to the visual left" in out, True)
check("verify_docx: reports the section without bidi", "section without w:bidi" in out, True)
fixed = os.path.join(TMP, "bad-fixed.docx")
code, out = run("verify_docx.py", bad, "--fix", fixed)
check("verify_docx --fix: output passes", code, 0)
doc = part(fixed)
check("verify_docx --fix: jc becomes start", '<w:jc w:val="start"' in doc and 'w:val="right"' not in doc, True)
check("verify_docx --fix: section bidi in schema position (before w:docGrid)",
      0 < doc.index("<w:bidi", doc.index("<w:sectPr")) < doc.index("<w:docGrid"), True)
check("verify_docx --fix: root keeps mc:Ignorable and its namespace", 'mc:Ignorable="w14"' in doc and "xmlns:w14=" in doc,
      True)
check("verify_docx --fix: input untouched", 'w:val="right"' in part(bad), True)
with zipfile.ZipFile(fixed) as z:
    check("verify_docx --fix: [Content_Types].xml first", z.namelist()[0], "[Content_Types].xml")
code, out = run("verify_docx.py", bad, "--fix", bad)
check("verify_docx --fix refuses to overwrite the input", code, 2)

messy = make_docx("messy.docx", para(FA1, ppr='<w:jc w:val="right"/>',
                                     rpr='<w:b/><w:rFonts w:ascii="Arial"/><w:sz w:val="28"/>')
                  + para("دو", ppr='<w:jc w:val="right"/><w:bidi/><w:jc w:val="left"/>') + SECT_OK)
code, out = run("verify_docx.py", messy)
for needle in ("Persian paragraph without w:bidi", "Persian run without w:rtl", "w:sz without w:szCs",
               "w:b without w:bCs", "out of schema order", "duplicate properties"):
    check("verify_docx: messy docx reports " + needle, needle in out, True)
fixed = os.path.join(TMP, "messy-fixed.docx")
code, out = run("verify_docx.py", messy, "--fix", fixed)
check("verify_docx --fix: messy docx repaired", code, 0)
doc = part(fixed)
check("verify_docx --fix: rFonts before b, szCs after sz, rtl added",
      doc.index("<w:rFonts") < doc.index("<w:b ") < doc.index("<w:bCs") < doc.index("<w:sz ")
      < doc.index("<w:szCs") < doc.index("<w:rtl"), True)
check("verify_docx --fix: non-bidi jc=right paragraph stays on the right (start)", doc.count('w:val="start"'), 1)
check("verify_docx --fix: duplicate jc merged, the last (left) wins", doc.count("<w:jc"), 2)

bare_styles = ('<w:styles %s><w:docDefaults><w:rPrDefault><w:rPr/></w:rPrDefault></w:docDefaults></w:styles>' % NS)
nofont = make_docx("nofont.docx", para(FA1) + SECT_OK, styles=bare_styles)
code, out = run("verify_docx.py", nofont)
check("verify_docx: Persian run without any cs font fails", (code, "complex-script font" in out), (1, True))
fixed = os.path.join(TMP, "nofont-fixed.docx")
code, out = run("verify_docx.py", nofont, "--fix", fixed, "--font", "Vazirmatn")
check("verify_docx --fix: cs font and fa-IR go into the (empty) defaults",
      (code, 'w:cs="Vazirmatn"' in part(fixed, "word/styles.xml"), 'w:bidi="fa-IR"' in part(fixed, "word/styles.xml")),
      (0, True, True))

table = make_docx("table.docx", '<w:tbl><w:tblPr><w:tblW w:w="0" w:type="auto"/></w:tblPr><w:tblGrid>'
                  '<w:gridCol w:w="4000"/></w:tblGrid><w:tr><w:tc>%s</w:tc></w:tr></w:tbl>' % para(FA1) + SECT_OK)
code, out = run("verify_docx.py", table)
check("verify_docx: Persian table without bidiVisual fails", (code, "w:bidiVisual" in out), (1, True))
code, out = run("verify_docx.py", table, "--fix", os.path.join(TMP, "table-fixed.docx"))
check("verify_docx --fix: does not swap table columns (still an error)", code, 1)

header = make_docx("header.docx", para(FA1) + SECT_OK, header=para("سربرگ فارسی", ppr=""))
code, out = run("verify_docx.py", header)
check("verify_docx: checks headers", (code, "word/header1.xml" in out), (1, True))
code, out = run("verify_docx.py", make_docx("arabic.docx", para("كتاب علي اینجاست.") + SECT_OK))
check("verify_docx: Arabic letters are a warning", (code, "Arabic letters" in out), (0, True))
code, out = run("verify_docx.py", make_docx("latin.docx", para(FA1) + para("Hello world, this is English.") + SECT_OK))
check("verify_docx: Latin paragraph set right-to-left is a warning", (code, "mostly-Latin" in out), (0, True))
notzip = os.path.join(TMP, "notzip.docx")
with open(notzip, "w", encoding="utf-8") as fh:
    fh.write("not a zip")
code, out = run("verify_docx.py", notzip)
check("verify_docx: not a zip is an error", (code, "not a valid .docx" in out), (1, True))
check("verify_docx: missing file exits 2", run("verify_docx.py", os.path.join(TMP, "none.docx"))[0], 2)

# --- docx_rtl helper (python-docx) ---------------------------------------------------------------------
LINES = ["گزارش آزمایشی",
         "این پاراگراف فارسی با فونت وزیرمتن نوشته شده است تا شکل حروف و جهت متن را بیازماییم.",
         "کتابخانهٔ React و زبان Python 3.12 را با Claude Code آزمودیم (نسخهٔ ۲).",
         "• مورد اول فهرست با یک گلوله در آغاز خط"]
ROWS = [["نام", "مقدار"], ["کتاب", "۱۲"]]
demo = os.path.join(TMP, "demo.docx")
if not DOCX:
    skip("docx_rtl helper tests", "python-docx is not installed")
else:
    from docx import Document
    import docx_rtl

    d = Document()
    docx_rtl.persianize_document(d)
    docx_rtl.add_paragraph(d, LINES[0], style="Heading 1")
    for line in LINES[1:]:
        docx_rtl.add_paragraph(d, line)
    docx_rtl.add_table(d, ROWS)
    d.save(demo)
    code, out = run("verify_docx.py", demo)
    check("docx_rtl: demo document passes verify_docx", (code, "ERROR" in out, "WARNING" in out), (0, False, False))
    doc, styles = part(demo), part(demo, "word/styles.xml")
    check("docx_rtl: no w:jc anywhere", "<w:jc" in doc, False)
    check("docx_rtl: Latin runs have w:rtl off", doc.count('<w:rtl w:val="0"/>'), 3)
    check("docx_rtl: punctuation around Latin stays in the RTL run", "<w:t xml:space=\"preserve\"> آزمودیم (نسخهٔ ۲).</w:t>" in doc
          or "> آزمودیم (نسخهٔ ۲).</w:t>" in doc, True)
    check("docx_rtl: table has bidiVisual", "<w:bidiVisual/>" in doc, True)
    check("docx_rtl: section bidi before docGrid", doc.index("<w:bidi/>", doc.index("<w:sectPr")) < doc.index("<w:docGrid"),
          True)
    check("docx_rtl: no theme fonts or heading colours left",
          ("w:cstheme" in styles, "<w:color" in styles.split('w:styleId="Heading1"')[1].split("</w:style>")[0]),
          (False, False))
    check("docx_rtl: Normal has the cs font and fa-IR", 'w:cs="Vazirmatn"' in styles and 'w:bidi="fa-IR"' in styles, True)
    docx_rtl.persianize_document(d)
    d.save(os.path.join(TMP, "twice.docx"))
    check("docx_rtl: persianize_document is idempotent", part(os.path.join(TMP, "twice.docx"), "word/styles.xml"), styles)
    d2 = Document()
    docx_rtl.persianize_document(d2)
    p = docx_rtl.add_paragraph(d2, "An English sentence (with brackets).")
    check("docx_rtl: Latin paragraph gets w:bidi off", '<w:bidi w:val="0"/>' in p._p.xml, True)
    check("docx_rtl: segments", docx_rtl._segments("نسخهٔ Python 3.12 است.", True),
          [("نسخهٔ ", True), ("Python 3.12", False), (" است.", True)])
    with open(os.path.join(TMP, "demo.txt"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(LINES + [c for r in ROWS for c in r]) + "\n")

# --- round trip: docx -> LibreOffice -> PDF -----------------------------------------------------------
if not (DOCX and LIBREOFFICE and POPPLER):
    skip("LibreOffice round trip", "needs python-docx, LibreOffice with fontconfig, and poppler-utils")
else:
    pdf = make_fixtures.soffice_pdf(demo, TMP)
    check("round trip: LibreOffice made a PDF", pdf is not None, True)
    if pdf:
        code, out = run("verify_pdf.py", pdf, "--source", os.path.join(TMP, "demo.txt"), "--expect-font", "Vazirmatn")
        check("round trip: verify_pdf --source passes on the helper's document", (code, "ERROR" in out), (0, False))
    fixed_pdf = make_fixtures.soffice_pdf(os.path.join(TMP, "bad-fixed.docx"), TMP)
    check("round trip: LibreOffice opens a --fix output", fixed_pdf is not None, True)
    from docx import Document
    check("round trip: python-docx opens a --fix output",
          len(Document(os.path.join(TMP, "messy-fixed.docx")).paragraphs), 2)
