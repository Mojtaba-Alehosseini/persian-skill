#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_pdf.py - check a Persian PDF before you deliver it (stdlib + poppler-utils; pypdf fallback).

Part of the `persian` skill. A PDF can carry the right characters and still show Persian with
unjoined letters in left-to-right order (reportlab drawString, for example). This script catches
that, plus the other faults that are easy to miss in a PDF.

USAGE
    python verify_pdf.py FILE.pdf [--source TEXT_FILE] [--expect-font Vazirmatn] [--png OUT.png]

    --source       the text you put into the document: UTF-8, one paragraph or table cell per line.
                   It is the sure test of letter order, so pass it whenever you have it.
    --expect-font  the font you asked for; a fallback font is then an error.
    --png          render page 1 to OUT.png (needs pdftoppm) and print the path. Look at it.

ERRORS (exit 1)
    Persian text unshaped or in left-to-right order (lines that match --source only when read
    backwards, or common words read backwards); a font not embedded; the expected font missing or
    a fallback font (DejaVu, Liberation, Nimbus, FreeSans/FreeSerif, and Noto when a font was
    expected); template leaks ({{ }}, {% %}, ${, [object Object]); U+FFFD; most of --source missing.
WARNINGS
    Arabic ي ك ى ة or Arabic-Indic digits in the text; blank or nearly empty pages; "undefined" or
    "NaN"; source lines not found; presentation forms or no ToUnicode map in the text layer.

Exit 0 = no errors (warnings may remain), 1 = errors (a damaged or non-PDF file too),
2 = could not run (no such file, or neither poppler-utils nor pypdf installed).
"""
import argparse
import logging
import os
import re
import shutil
import subprocess
import sys
import unicodedata

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

FALLBACK = re.compile(r"DejaVu|Liberation|Nimbus|FreeSans|FreeSerif|FreeMono|Carlito|Caladea", re.I)
BASE14 = re.compile(r"^(Courier|Helvetica|Times|Symbol|ZapfDingbats)(-|$)")  # every viewer has these
MONO = re.compile(r"Mono|Courier|Consol|Menlo", re.I)
BIDI_CONTROLS = re.compile("[\u200e\u200f\u061c\u202a-\u202e\u2066-\u2069]")
ARABIC_CHARS = "\u064a\u0643\u0649\u0629"  # ي ك ى ة: Persian writes ی ک ی ه
ARABIC_INDIC = re.compile("[\u0660-\u0669]")
PRESENTATION = re.compile("[\ufb50-\ufdff\ufe70-\ufefe]")
LEAKS = [(re.compile(r"\{\{|\}\}"), "{{ }}"), (re.compile(r"\{%|%\}"), "{% %}"),
         (re.compile(r"\$\{"), "${"), (re.compile(r"\[object Object\]"), "[object Object]")]
SOFT_LEAKS = [(re.compile(r"(?<![A-Za-z])undefined(?![A-Za-z])"), "undefined"),  # Persian may touch it
              (re.compile(r"(?<![A-Za-z])NaN(?![A-Za-z])"), "NaN")]
FOLD = {"\u064a": "\u06cc", "\u0649": "\u06cc", "\u0643": "\u06a9", "\u0629": "\u0647", "\u06d5": "\u0647", "\u06be": "\u0647", "\u06c3": "\u0647", "\u0671": "\u0627"}
# Frequent Persian words whose reversal is not a common word (for the check without --source).
COMMON = {"است", "این", "برای", "که", "را", "از", "به", "با", "های", "شد", "شده", "باید", "خود",
          "کند", "می", "تا", "نیز", "دیگر", "اگر", "چه", "ایران", "هستند", "ترین", "کنند", "بودند"}
LAMALEF = ("لا", "ال")


class CannotRun(Exception):
    """A tool is missing: exit 2."""


class BadFile(Exception):
    """The file is not a readable PDF: an error in the deliverable, exit 1."""


def run(cmd, timeout=180):
    try:
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, "", str(e)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


# --- reading the PDF -------------------------------------------------------------------------

def read_poppler(path):
    code, out, err = run(["pdftotext", "-enc", "UTF-8", path, "-"])
    if code != 0:
        raise BadFile("pdftotext cannot read the file: %s" % (err.strip().splitlines() or ["damaged PDF"])[-1])
    parts = out.split("\f")
    n = None
    if shutil.which("pdfinfo"):
        code, info, _ = run(["pdfinfo", path])
        m = re.search(r"^Pages:\s+(\d+)", info or "", re.M)
        n = int(m.group(1)) if code == 0 and m else None
    if n is None:
        n = len(parts) - 1 if len(parts) > 1 and not parts[-1].strip() else len(parts)
    pages = (parts + [""] * n)[:n]
    fonts = None
    if shutil.which("pdffonts"):
        code, out, _ = run(["pdffonts", path])
        if code == 0:
            fonts = parse_pdffonts(out)
    images = None
    if shutil.which("pdfimages"):
        code, out, _ = run(["pdfimages", "-list", path])
        if code == 0:
            images = {}
            for line in out.splitlines()[2:]:
                f = line.split()
                if f and f[0].isdigit():
                    images[int(f[0])] = images.get(int(f[0]), 0) + 1
    return pages, fonts, images


def parse_pdffonts(out):
    fonts = []
    for line in out.splitlines()[2:]:
        f = line.split()
        if len(f) < 7:
            continue
        rest = f[:-5]  # columns: name, type (may contain spaces), encoding | emb sub uni | object ID
        fonts.append({"name": rest[0], "type": " ".join(rest[1:-1]), "emb": f[-5] == "yes", "uni": f[-3] == "yes"})
    return fonts


def read_pypdf(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        raise CannotRun("needs poppler-utils (pdftotext, pdffonts, pdftoppm) or the pypdf package; install one")
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    try:
        reader = PdfReader(path)
        if reader.is_encrypted:
            reader.decrypt("")
        pages = [p.extract_text() or "" for p in reader.pages]
    except Exception as e:  # pypdf raises many types on damaged files
        raise BadFile("pypdf cannot read the file: %s" % e)
    fonts, seen, images = [], set(), {}

    def walk(res, pageno, depth=0):
        if not res or depth > 5:
            return
        res = res.get_object()
        for f in (res.get("/Font") or {}).values():
            f = f.get_object()
            name = str(f.get("/BaseFont", "[none]")).lstrip("/")
            sub = str(f.get("/Subtype", "")).lstrip("/")
            desc = f
            if sub == "Type0" and f.get("/DescendantFonts"):
                desc = f["/DescendantFonts"][0].get_object()
            fd = desc.get("/FontDescriptor")
            fd = fd.get_object() if fd is not None else {}
            emb = sub == "Type3" or any(k in fd for k in ("/FontFile", "/FontFile2", "/FontFile3"))
            if (name, sub) not in seen:
                seen.add((name, sub))
                fonts.append({"name": name, "type": sub, "emb": emb, "uni": "/ToUnicode" in f})
        for x in (res.get("/XObject") or {}).values():
            x = x.get_object()
            if x.get("/Subtype") == "/Image":
                images[pageno] = images.get(pageno, 0) + 1
            elif x.get("/Subtype") == "/Form":
                walk(x.get("/Resources"), pageno, depth + 1)

    for i, page in enumerate(reader.pages, start=1):
        try:
            walk(page.get("/Resources"), i)
        except Exception:
            pass
    return pages, fonts, images


def render_png(path, out):
    if not shutil.which("pdftoppm"):
        return None, "cannot render page 1: pdftoppm (poppler-utils) not found"
    base = out[:-4] if out.lower().endswith(".png") else out
    code, _, err = run(["pdftoppm", "-png", "-r", "100", "-f", "1", "-l", "1", "-singlefile", path, base])
    if code != 0 or not os.path.exists(base + ".png"):
        return None, "cannot render page 1: " + ((err or "").strip().splitlines() or ["pdftoppm failed"])[-1]
    return base + ".png", None


# --- text comparison -----------------------------------------------------------------------------

def basic(s):
    """Letters and digits only: no marks, ZWNJ, bidi controls, spaces or punctuation; Arabic forms folded."""
    out = []
    for ch in unicodedata.normalize("NFKD", s):
        ch = FOLD.get(ch, ch)
        cat = unicodedata.category(ch)
        if cat[0] == "L" and ch != "ـ":
            out.append(ch.lower())
        elif cat == "Nd":
            out.append(str(unicodedata.digit(ch)))
    return "".join(out)


def fa_only(s):
    return "".join(ch for ch in s if unicodedata.bidirectional(ch) == "AL" and unicodedata.category(ch)[0] == "L")


def variants(s):
    # Some PDF writers (LibreOffice) map the lam-alef ligature back as «ال», so accept both.
    return {s, s.replace(*LAMALEF)}


def trigrams(s):
    return {s[i:i + 3] for i in range(len(s) - 2)}


def cover(key, grams):
    g = trigrams(key)
    return len(g & grams) / len(g) if g else 0.0


def direction(key, streams, grams, min_exact=5, min_fuzzy=8):
    """'fwd', 'rev' or None for one key (Arabic letters only) against the other side's text."""
    if len(key) < min_exact:
        return None
    fwd = any(v in s for v in variants(key) for s in streams)
    rev = any(v in s for v in variants(key[::-1]) for s in streams)
    if fwd != rev:
        return "fwd" if fwd else "rev"
    if fwd or len(key) < min_fuzzy:
        return None
    cf = max(cover(v, grams) for v in variants(key))
    cr = max(cover(v, grams) for v in variants(key[::-1]))
    if cr >= 0.6 and cr >= cf + 0.3:
        return "rev"
    if cf >= 0.5:
        return "fwd"
    return None


def short(s, n=45):
    s = " ".join(BIDI_CONTROLS.sub("", s).split())
    return s if len(s) <= n else s[:n] + "…"


def compare_with_source(pdf_lines, src_lines):
    """Return (n_reversed, example, n_decided, missing_lines, n_source_lines_checked).

    A PDF line is reversed when its Arabic letters match the source only when read backwards; a
    source line is reversed when it is in the PDF text only backwards. Both are counted."""
    src_fa = "".join(fa_only(basic(s)) for s in src_lines)
    pdf_fa = "".join(fa_only(basic(p)) for p in pdf_lines)
    src_streams = list(variants(src_fa))
    src_grams = set().union(*(trigrams(s) for s in src_streams))
    pdf_grams = trigrams(pdf_fa) | trigrams(pdf_fa[::-1])
    pdf_rev, pdf_dec, example = 0, 0, None
    for line in pdf_lines:
        d = direction(fa_only(basic(line)), src_streams, src_grams)
        pdf_dec += d is not None
        if d == "rev":
            pdf_rev += 1
            example = example or line
    pdf_all = "".join(basic(p) for p in pdf_lines)
    all_grams = trigrams(pdf_all)
    missing, checked, src_rev, src_dec = [], 0, 0, 0
    for line in src_lines:
        fa = fa_only(basic(line))
        d = direction(fa, [pdf_fa], trigrams(pdf_fa)) if fa else None
        src_dec += d is not None
        if d == "rev":
            src_rev += 1
            example = example or line
        key = basic(line)
        if len(key) < 4:
            continue
        checked += 1
        found = d is not None or any(v in pdf_all for v in variants(key)) or \
            max(cover(v, all_grams) for v in variants(key)) >= 0.5 or \
            bool(fa and max(cover(v, pdf_grams) for v in variants(fa)) >= 0.5)
        if not found:
            missing.append(line)
    if pdf_rev >= src_rev:
        return pdf_rev, example, pdf_dec, missing, checked
    return src_rev, example, src_dec, missing, checked


def word_order_hint(text):
    """Count common Persian words read forwards and backwards (used without --source)."""
    words = [fa_only(basic(w)) for w in re.split(r"[\s\u200c]+", BIDI_CONTROLS.sub("", text))]
    fwd = sum(1 for w in words if w in COMMON)
    rev = [w for w in words if w and w not in COMMON and w[::-1] in COMMON]
    return fwd, rev


# --- the checks ------------------------------------------------------------------------------------

def verify(path, source=None, expect_font=None, png=None):
    errors, warnings, notes = [], [], []
    with open(path, "rb") as fh:
        head = fh.read(1024)
    if b"%PDF-" not in head:
        raise BadFile("not a PDF file (no %PDF- header)")
    if shutil.which("pdftotext"):
        pages, fonts, images = read_poppler(path)
        if fonts is None:
            try:
                fonts = read_pypdf(path)[1]
            except CannotRun:
                notes.append("font check skipped: pdffonts not found")
    else:
        pages, fonts, images = read_pypdf(path)
        notes.append("poppler not found: text read with pypdf, which is less exact")
    pages = [BIDI_CONTROLS.sub("", p) for p in pages]
    text = "\n".join(pages)
    has_fa = bool(fa_only(basic(text)))

    # fonts
    names, fallbacks, monos = [], [], []
    for f in fonts or []:
        name = re.sub(r"^[A-Z]{6}\+", "", f["name"])
        names.append(name)
        if BASE14.match(name) and not f["emb"]:
            continue
        if not f["emb"]:
            errors.append("font %s is not embedded: other computers will substitute it" % name)
        if f["type"].replace(" ", "") == "Type3":
            warnings.append("font %s is a Type 3 font: text may look rough and copy badly" % name)
        elif not f["uni"]:
            warnings.append("font %s has no ToUnicode map: copy, search and this check may read garbage" % name)
        fallback = FALLBACK.search(name) or (expect_font and re.search("Noto", name, re.I))
        if fallback and not (expect_font and _same_font(expect_font, name)) and name not in fallbacks + monos:
            (monos if expect_font and MONO.search(name) else fallbacks).append(name)
    plural = lambda xs: ("font " if len(xs) == 1 else "fonts ") + ", ".join(sorted(xs))
    if fallbacks and expect_font:
        errors.append("fallback %s used: some text was not set in %s (font not installed, or characters "
                      "it lacks, such as ▪ ■ ✓)" % (plural(fallbacks), expect_font))
    elif fallbacks and has_fa:
        warnings.append("%s usually a fallback: check that the font you chose was installed"
                        % (plural(fallbacks) + (" is" if len(fallbacks) == 1 else " are")))
    if monos:
        warnings.append("monospace %s used: fine for code, otherwise text fell back from %s"
                        % (plural(monos), expect_font))
    if expect_font and fonts is not None and not any(_same_font(expect_font, n) for n in names):
        errors.append("expected font %s is not in the PDF (fonts: %s); install it and convert again"
                      % (expect_font, ", ".join(sorted(set(names))) or "none"))

    # text layer
    if not text.strip():
        msg = "the PDF has no text layer (an image, or text turned into outlines): nothing to check or search"
        (errors if source else warnings).append(msg)
    for rx, label in LEAKS:
        m = rx.search(text)
        if m:
            errors.append("template leak %s on page %d: «%s»" % (label, _page_of(pages, m.group(0)), _around(text, m)))
    for rx, label in SOFT_LEAKS:
        m = rx.search(text)
        if m:
            warnings.append("«%s» on page %d: a template leak unless the text means it (%s)"
                            % (label, _page_of(pages, m.group(0)), _around(text, m)))
    if "\ufffd" in text:
        errors.append("replacement character U+FFFD on page %d: some characters were lost" % _page_of(pages, "\ufffd"))
    found = ["%s ×%d" % (ch, text.count(ch)) for ch in ARABIC_CHARS if ch in text]
    if found:
        warnings.append("Arabic letters in the text (%s): Persian uses ی ک ه; fix the text with persian_lint.py "
                        "unless it is an Arabic quotation" % ", ".join(found))
    if ARABIC_INDIC.search(text):
        warnings.append("Arabic-Indic digits (٠١٢٣٤٥٦٧٨٩) in the text: Persian uses ۰۱۲۳۴۵۶۷۸۹")
    if PRESENTATION.search(text):
        warnings.append("the text layer uses Arabic presentation forms (shaped by hand, e.g. arabic_reshaper): "
                        "it can look right while search and copy-paste give broken text")
    for i, page in enumerate(pages, start=1):
        n = len("".join(page.split()))
        if n < 10 and not (images or {}).get(i):
            warnings.append("page %d is blank or nearly empty (%d characters)" % (i, n))

    # letter order
    order_msg = "Persian text is unshaped or in left-to-right order"
    lines = [l for l in text.splitlines() if l.strip()]
    if source is not None:
        src_lines = [l for l in source.splitlines() if l.strip()]
        n_rev, example, n_dec, missing, checked = compare_with_source(lines, src_lines)
        if n_rev:
            errors.append("%s: %d of %d Persian lines read backwards against --source (e.g. «%s»); "
                          "make the PDF with a shaping engine (LibreOffice, a browser) - see references/files.md"
                          % (order_msg, n_rev, max(n_dec, n_rev), short(example)))
        if missing and len(missing) * 2 > checked:
            errors.append("%d of %d source lines are not in the PDF text (e.g. «%s»)"
                          % (len(missing), checked, short(missing[0])))
        elif missing:
            warnings.append("%d source line(s) not found in the PDF text, check them on the page: %s"
                            % (len(missing), "; ".join("«%s»" % short(m, 30) for m in missing[:3])))
        if fa_only(basic(source)) and not has_fa:
            errors.append("the source has Persian text but the PDF text layer has none")
    elif has_fa:
        fwd, rev = word_order_hint(text)
        if len(rev) >= 3 and len(rev) > fwd:
            errors.append("%s: common words read backwards (%s); make the PDF with a shaping engine "
                          "(LibreOffice, a browser) - see references/files.md"
                          % (order_msg, ", ".join("«%s»" % w for w in sorted(set(rev))[:4])))
        else:
            notes.append("letter order checked with common words only (%d found); pass --source TEXT_FILE "
                         "for a sure check" % (fwd + len(rev)))
    elif text.strip():
        notes.append("no Persian text found in the PDF")

    image = None
    if png:
        image, problem = render_png(path, png)
        if problem:
            warnings.append(problem)
    return len(pages), sorted(set(names)), errors, warnings, notes, image


def _same_font(expected, name):
    norm = lambda s: re.sub(r"[\s_\-]", "", s).lower()
    return norm(expected) in norm(name)


def _page_of(pages, needle):
    for i, p in enumerate(pages, start=1):
        if needle in p:
            return i
    return 1


def _around(text, m):
    return short(text[max(0, m.start() - 15):m.end() + 15], 40)


def main(argv=None):
    p = argparse.ArgumentParser(description="Check a Persian PDF: letter order and shaping, fonts, leaks, pages.")
    p.add_argument("pdf", help="the PDF to check")
    p.add_argument("--source", help="UTF-8 text file with the text that went into the PDF, one paragraph per line")
    p.add_argument("--expect-font", help="the font the PDF should use, e.g. Vazirmatn")
    p.add_argument("--png", help="render page 1 to this PNG file")
    a = p.parse_args(argv)
    if not os.path.isfile(a.pdf):
        print("verify_pdf: cannot open %s: no such file" % a.pdf, file=sys.stderr)
        return 2
    source = None
    if a.source:
        try:
            with open(a.source, "rb") as fh:
                source = fh.read().decode("utf-8-sig")
        except OSError as e:
            print("verify_pdf: cannot read %s: %s" % (a.source, e.strerror), file=sys.stderr)
            return 2
        except UnicodeDecodeError:
            print("verify_pdf: %s is not UTF-8; save it as UTF-8 and run again" % a.source, file=sys.stderr)
            return 2
    try:
        n, fonts, errors, warnings, notes, image = verify(a.pdf, source, a.expect_font, a.png)
    except CannotRun as e:
        print("verify_pdf: %s" % e, file=sys.stderr)
        return 2
    except BadFile as e:
        print("verify_pdf: %s\nERROR: %s\nverify_pdf: 1 error(s), 0 warning(s)" % (a.pdf, e))
        return 1
    print("verify_pdf: %s: %d page(s); fonts: %s" % (a.pdf, n, ", ".join(fonts) or "none"))
    for e in errors:
        print("ERROR: " + e)
    for w in warnings:
        print("WARNING: " + w)
    for x in notes:
        print("note: " + x)
    if image:
        print("page 1 image: %s  (look at it: letters joined, lines start at the right, no boxes)" % image)
    if errors:
        print("verify_pdf: %d error(s), %d warning(s)" % (len(errors), len(warnings)))
        return 1
    print("verify_pdf: OK (%d warning(s))" % len(warnings))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
