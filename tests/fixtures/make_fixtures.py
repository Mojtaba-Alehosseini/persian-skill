"""Rebuild the PDF fixtures for test_files.py:  python tests/fixtures/make_fixtures.py

fa-broken-reportlab.pdf  reportlab drawRightString + Vazirmatn, no shaping: letters unjoined, words
                         left-to-right. verify_pdf.py must fail it.
fa-good-libreoffice.pdf  the same three lines as RTL HTML converted by LibreOffice. It must pass.
fa-source.txt            the three lines (the --source file).
Needs reportlab and LibreOffice (soffice). soffice_pdf() is also used by test_files.py.
"""
import glob
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "..", "skills", "persian", "assets", "fonts")
LINES = ["این یک متن آزمایشی فارسی است.", "کتاب‌ها را روی میز گذاشتم.", "سلام دنیا ۱۲۳"]


def soffice():
    return shutil.which("soffice") or shutil.which("libreoffice")


def soffice_pdf(src, outdir, timeout=180):
    """Convert src to PDF with LibreOffice, seeing the bundled fonts through a throwaway HOME
    (fontconfig reads ~/.fonts), so the real home and LibreOffice profile are not touched."""
    tmp = tempfile.mkdtemp(prefix="fa-lo-")
    try:
        home = os.path.join(tmp, "home")
        os.makedirs(os.path.join(home, ".fonts"))
        for f in glob.glob(os.path.join(FONTS, "*.ttf")):
            shutil.copy(f, os.path.join(home, ".fonts"))
        env = dict(os.environ, HOME=home)
        for k in ("XDG_DATA_HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            env.pop(k, None)
        cmd = [soffice(), "-env:UserInstallation=" + pathlib.Path(tmp, "profile").as_uri(),
               "--headless", "--convert-to", "pdf", "--outdir", outdir, src]
        subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    pdf = os.path.join(outdir, os.path.splitext(os.path.basename(src))[0] + ".pdf")
    return pdf if os.path.exists(pdf) else None


def main():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.pdfgen import canvas

    pdfmetrics.registerFont(TTFont("Vazirmatn", os.path.join(FONTS, "Vazirmatn-Regular.ttf")))
    c = canvas.Canvas(os.path.join(HERE, "fa-broken-reportlab.pdf"), invariant=1,
                      initialFontName="Vazirmatn", initialFontSize=20)
    y = 760
    for line in LINES:
        c.drawRightString(560, y, line)
        y -= 40
    c.save()

    with open(os.path.join(HERE, "fa-source.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(LINES) + "\n")
    tmp = tempfile.mkdtemp()
    try:
        html = os.path.join(tmp, "fa-good-libreoffice.html")
        with open(html, "w", encoding="utf-8") as fh:
            fh.write('<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8">'
                     "<style>body{font-family:Vazirmatn;font-size:20pt}</style></head><body>\n"
                     + "".join("<p>%s</p>" % l for l in LINES) + "\n</body></html>\n")
        pdf = soffice_pdf(html, tmp)
        if not pdf:
            sys.exit("LibreOffice did not produce a PDF")
        shutil.copy(pdf, os.path.join(HERE, "fa-good-libreoffice.pdf"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("fixtures written to", HERE)


if __name__ == "__main__":
    main()
