#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""verify_docx.py - check, and safely repair, right-to-left Persian in a Word .docx (stdlib only).

Part of the `persian` skill. It reads the XML that Word reads, so it finds what a screenshot of the
text cannot: a paragraph that is not right-to-left, an alignment that flips to the left in Word,
Persian runs that ignore the font, size or bold you set, and properties Word may refuse to open.

USAGE
    python verify_docx.py FILE.docx                   report; exit 1 on errors
    python verify_docx.py FILE.docx --fix OUT.docx    also write safe repairs to a new file
    option: --font NAME   complex-script font that --fix sets where none is set (default Vazirmatn)

A paragraph is Persian when it has a Persian word and no more Latin words than Persian ones. The
body, headers, footers, footnotes and endnotes are checked; styles and defaults count.

ERRORS
    package: [Content_Types].xml, a content type for every part, well-formed XML, relationships
             and r:id references that resolve
    w:sectPr without w:bidi (schema position: after w:textDirection, before w:rtlGutter/w:docGrid)
    Persian paragraph without w:bidi; w:jc="right" on a right-to-left paragraph (Word and
    LibreOffice read it as END: the text sits on the visual left)
    Persian run without w:rtl or without a complex-script font (w:rFonts w:cs); w:sz, w:b, w:i
    without w:szCs, w:bCs, w:iCs (Persian text uses only the Cs ones)
    table with Persian text without w:bidiVisual
    w:pPr, w:rPr, w:sectPr, w:tblPr children out of schema order or duplicated (two w:jc ...)
WARNINGS
    w:lang w:bidi missing or not fa-IR; a theme font (w:cstheme) or a font without Persian letters
    for Persian text; numbered lists with Latin numbers; Arabic ي ك ى or Arabic-Indic digits;
    Latin paragraphs set right-to-left; punctuation runs without w:rtl; zip entry order.

--fix writes OUT.docx, never the input: w:bidi on sections and Persian paragraphs (with w:jc set to
start where it would flip), w:rtl, a w:cs font, w:szCs/w:bCs/w:iCs, w:lang w:bidi="fa-IR" in the
defaults, no w:cstheme hiding an explicit w:cs, properties in schema order (duplicates merged, the
last one wins). It does not add w:bidiVisual (that swaps a table's columns) or change any text.
Exit 0 = no errors, 1 = errors (with --fix: errors left in OUT.docx), 2 = could not run.
"""
import argparse
import io
import os
import posixpath
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from urllib.parse import unquote

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
PKG_RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
CTYPES = "http://schemas.openxmlformats.org/package/2006/content-types"
RNS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
CT_NAME = "[Content_Types].xml"


def w(tag):
    return "{%s}%s" % (W, tag)


VAL = w("val")

# Schema sequences (ECMA-376 Part 1: CT_PPr, CT_RPr / CT_ParaRPr, CT_SectPr, CT_TblPr).
PPR_ORDER = ("pStyle", "keepNext", "keepLines", "pageBreakBefore", "framePr", "widowControl", "numPr",
             "suppressLineNumbers", "pBdr", "shd", "tabs", "suppressAutoHyphens", "kinsoku", "wordWrap",
             "overflowPunct", "topLinePunct", "autoSpaceDE", "autoSpaceDN", "bidi", "adjustRightInd",
             "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents", "suppressOverlap", "jc",
             "textDirection", "textAlignment", "textboxTightWrap", "outlineLvl", "divId", "cnfStyle", "rPr",
             "sectPr", "pPrChange")
RPR_ORDER = ("ins", "del", "moveFrom", "moveTo", "rStyle", "rFonts", "b", "bCs", "i", "iCs", "caps",
             "smallCaps", "strike", "dstrike", "outline", "shadow", "emboss", "imprint", "noProof",
             "snapToGrid", "vanish", "webHidden", "color", "spacing", "w", "kern", "position", "sz", "szCs",
             "highlight", "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs", "em", "lang",
             "eastAsianLayout", "specVanish", "oMath", "rPrChange")
SECTPR_ORDER = (("headerReference", "footerReference"), "footnotePr", "endnotePr", "type", "pgSz", "pgMar",
                "paperSrc", "pgBorders", "lnNumType", "pgNumType", "cols", "formProt", "vAlign", "noEndnote",
                "titlePg", "textDirection", "bidi", "rtlGutter", "docGrid", "printerSettings", "sectPrChange")
TBLPR_ORDER = ("tblStyle", "tblpPr", "tblOverlap", "bidiVisual", "tblStyleRowBandSize", "tblStyleColBandSize",
               "tblW", "jc", "tblCellSpacing", "tblInd", "tblBorders", "shd", "tblLayout", "tblCellMar",
               "tblLook", "tblCaption", "tblDescription", "tblPrChange")


def _ranks(order):
    out = {}
    for i, names in enumerate(order):
        for n in names if isinstance(names, tuple) else (names,):
            out[w(n)] = i
    return out


ORDERS = {w("pPr"): _ranks(PPR_ORDER), w("rPr"): _ranks(RPR_ORDER),
          w("sectPr"): _ranks(SECTPR_ORDER), w("tblPr"): _ranks(TBLPR_ORDER)}
REPEATABLE = {w("headerReference"), w("footerReference")}

FA = "\u0620-\u064a\u066e-\u06d3\u06d5\u06fa-\u06ff\u0750-\u077f\ufb50-\ufdff\ufe70-\ufefc"
FA_WORD = re.compile("[" + FA + "]+")
LAT_WORD = re.compile("[A-Za-z\u00c0-\u024f]+")
PUNCT_ONLY = re.compile(r"^[\W_]+$")
ARABIC = "\u064a\u0643\u0649"  # ي ك ى: Persian writes ی ک ی
ARABIC_DIGITS = re.compile("[\u0660-\u0669]")
LATIN_NUMFMTS = {"decimal", "decimalZero", "upperRoman", "lowerRoman", "upperLetter", "lowerLetter", "ordinal"}
NO_PERSIAN_FONTS = {"calibri", "calibri light", "cambria", "aptos", "georgia", "verdana", "helvetica",
                    "roboto", "carlito", "caladea", "liberation sans", "liberation serif", "consolas"}

ERROR, WARNING = "ERROR", "WARNING"
MSG = {
    "bad-zip": "not a valid .docx (zip) file: {detail}",
    "dup-entries": "the zip has duplicate entries ({detail})",
    "no-ct": "[Content_Types].xml is missing: not a valid Word file",
    "ct-not-first": "[Content_Types].xml is not the first entry in the zip; some tools expect it first",
    "bad-xml": "not well-formed XML: {detail}",
    "no-ctype": "part {detail} has no content type in [Content_Types].xml",
    "broken-rel": "relationship points to a missing part: {detail}",
    "dangling-rid": "reference to a relationship that does not exist: {detail}",
    "no-main": "_rels/.rels names no main document part",
    "strict": "Strict Open XML is not supported: save the file as a normal Word document (.docx)",
    "para-no-bidi": "Persian paragraph without w:bidi: it runs left-to-right and its punctuation lands on "
                    "the wrong side",
    "jc-right": 'w:jc="right" (set in the {detail}) on a right-to-left paragraph means END: aligned to the '
                "visual left; remove it or use start",
    "sect-no-bidi": "section without w:bidi: the page layout stays left-to-right",
    "run-no-rtl": "Persian run without w:rtl",
    "run-no-cs": "Persian run without a complex-script font (w:rFonts w:cs): Word picks the font for the "
                 "Persian letters",
    "sz-no-szcs": "w:sz without w:szCs (in the {detail}): Persian text ignores this size",
    "b-no-bcs": "w:b without w:bCs (in the {detail}): Persian text ignores this bold",
    "i-no-ics": "w:i without w:iCs (in the {detail}): Persian text ignores this italic",
    "table-no-bidivisual": "table with Persian text without w:bidiVisual: its first column is on the left",
    "order": "properties out of schema order ({detail}): Word may refuse to open the file",
    "duplicate": "duplicate properties ({detail}): Word may refuse to open the file",
    "no-lang": 'Persian text has no w:lang w:bidi: set w:bidi="fa-IR" (spell-check, digit shapes)',
    "lang-not-fa": 'Persian text is tagged w:lang w:bidi="{detail}", not fa-IR',
    "cs-theme": "Persian text uses a theme font ({detail}): name the font in w:rFonts w:cs",
    "cstheme-hides-cs": 'w:cstheme hides w:cs="{detail}" in the same w:rFonts',
    "cs-no-persian": 'complex-script font "{detail}" has no Persian letters: Word substitutes another font',
    "latin-numbers": "numbered Persian list shows Latin numbers ({detail}): type ۱. ۲. in the text, or use "
                     "bullets",
    "arabic-letters": "Arabic letters in the text ({detail}): Persian uses ی ک; fix the text with "
                      "persian_lint.py unless it is Arabic",
    "arabic-digits": "Arabic-Indic digits in the text ({detail}): Persian uses ۰۱۲۳۴۵۶۷۸۹",
    "latin-rtl": 'mostly-Latin paragraph set right-to-left (w:bidi): its punctuation lands on the wrong '
                 'side; use <w:bidi w:val="0"/>',
    "punct-run-no-rtl": "punctuation-only run without w:rtl in a right-to-left paragraph: Word may put it "
                        "at the wrong end",
}
FIX_LABEL = {"para-no-bidi": "paragraph bidi", "jc-right": "jc start", "sect-no-bidi": "section bidi",
             "run-no-rtl": "run rtl", "punct-run-no-rtl": "run rtl", "run-no-cs": "cs font",
             "sz-no-szcs": "szCs", "b-no-bcs": "bCs", "i-no-ics": "iCs", "no-lang": "lang fa-IR",
             "lang-not-fa": "lang fa-IR", "cstheme-hides-cs": "cstheme removed"}


class CannotRun(Exception):
    pass


def on(el):
    return el is not None and el.get(VAL, "true").lower() not in ("0", "false", "off", "none")


def first(levels, tag):
    for label, el in levels:
        x = el.find(w(tag))
        if x is not None:
            return label, x
    return None


def is_persian(text):
    n = len(FA_WORD.findall(text))
    return n > 0 and n >= len(LAT_WORD.findall(text))


def snippet(text, n=28):
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n] + "…"


def insert_ordered(parent, el):
    rank = ORDERS.get(parent.tag, {})
    mine, pos = rank.get(el.tag), len(parent)
    if mine is not None:
        for i, c in enumerate(parent):
            r = rank.get(c.tag)
            if r is not None and r > mine:
                pos = i
                break
    parent.insert(pos, el)
    return el


def child(parent, tag):
    el = parent.find(w(tag))
    return el if el is not None else insert_ordered(parent, ET.Element(w(tag)))


def first_child(parent, tag):
    """w:pPr of a w:p, w:rPr of a w:r: always the first child."""
    el = parent.find(w(tag))
    if el is None:
        el = ET.Element(w(tag))
        parent.insert(0, el)
    return el


def set_on(parent, tag):
    child(parent, tag).attrib.pop(VAL, None)


def normalize(el):
    """Merge duplicate children (the last wins) and sort them into schema order. Return changes."""
    rank, changes = ORDERS[el.tag], 0
    kids = list(el)
    seen = {}
    for c in kids:
        if c.tag in rank and c.tag not in REPEATABLE:
            if c.tag in seen:
                old = seen[c.tag]
                for k, v in old.attrib.items():
                    c.attrib.setdefault(k, v)
                el.remove(old)
                changes += 1
            seen[c.tag] = c
    kids = list(el)
    known = [c for c in kids if c.tag in rank]
    ordered = sorted(known, key=lambda c: rank[c.tag]) + [c for c in kids if c.tag not in rank]
    if ordered != kids:
        el[:] = ordered
        changes += 1
    return changes


class Styles:
    def __init__(self, root):
        self.by_id, self.default_para, self.default_char = {}, None, None
        self.rpr_default = self.ppr_default = None
        if root is None:
            return
        for s in root.findall(w("style")):
            sid = s.get(w("styleId"))
            self.by_id[sid] = s
            if s.get(w("default")) in ("1", "true", "on"):
                if s.get(w("type")) == "paragraph":
                    self.default_para = sid
                elif s.get(w("type")) == "character":
                    self.default_char = sid
        dd = root.find(w("docDefaults"))
        if dd is not None:
            self.rpr_default = dd.find("%s/%s" % (w("rPrDefault"), w("rPr")))
            self.ppr_default = dd.find("%s/%s" % (w("pPrDefault"), w("pPr")))
        self.root = root

    def chain(self, sid):
        out, seen = [], set()
        while sid and sid in self.by_id and sid not in seen:
            seen.add(sid)
            s = self.by_id[sid]
            out.append(s)
            b = s.find(w("basedOn"))
            sid = b.get(VAL) if b is not None else None
        return out

    @staticmethod
    def label(s):
        n = s.find(w("name"))
        return 'style "%s"' % (n.get(VAL) if n is not None else s.get(w("styleId")))


class Report:
    def __init__(self):
        self.items = []

    def add(self, sev, part, kind, where="", detail="", fix=None):
        self.items.append((sev, part, kind, where, detail, fix))

    def lines(self):
        """One line per (severity, part, check), with a count and the first place it occurs."""
        groups = {}
        for sev, part, kind, where, detail, _ in self.items:
            key = (sev, part, kind)
            if key not in groups:
                groups[key] = [0, where, detail]
            groups[key][0] += 1
        out = []
        for sev in (ERROR, WARNING):
            for (s, part, kind), (n, where, detail) in groups.items():
                if s != sev:
                    continue
                msg = MSG[kind].format(detail=detail)
                tail = (" (×%d; first: %s)" % (n, where) if n > 1 else " (%s)" % where) if where else \
                    (" (×%d)" % n if n > 1 else "")
                out.append("%s %s: %s%s" % (sev, part, msg, tail))
        return out


class Docx:
    def __init__(self, path):
        try:
            z = zipfile.ZipFile(path)
        except (zipfile.BadZipFile, OSError) as e:
            raise CannotRun(str(e))
        with z:
            self.infos = [i for i in z.infolist() if not i.filename.endswith("/")]
            self.names = [i.filename for i in self.infos]
            try:
                self.data = {i.filename: z.read(i) for i in self.infos}
            except (zipfile.BadZipFile, OSError, EOFError) as e:
                raise CannotRun(str(e))
        self.trees, self.nsdecl, self.bad_xml, self.modified = {}, {}, {}, set()
        self.main = None

    # --- parsing -------------------------------------------------------------------------------
    def tree(self, name):
        if name not in self.trees:
            data = self.data[name]
            self.nsdecl[name] = [ns for _, ns in ET.iterparse(io.BytesIO(data), events=("start-ns",))]
            parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True, insert_pis=True))
            parser.feed(data)
            self.trees[name] = parser.close()
        return self.trees[name]

    def ok(self, name):
        return name in self.data and name not in self.bad_xml

    def rels_of(self, part):
        d, b = posixpath.split(part)
        name = posixpath.join(d, "_rels", b + ".rels")
        out = {}
        if not self.ok(name):
            return out
        for rel in self.tree(name).findall("{%s}Relationship" % PKG_RELS):
            target, typ = rel.get("Target", ""), rel.get("Type", "")
            if rel.get("TargetMode") == "External":
                out[rel.get("Id")] = (typ, None, target)
                continue
            t = unquote(target.split("#")[0])
            path = t.lstrip("/") if t.startswith("/") else posixpath.normpath(posixpath.join(d, t))
            out[rel.get("Id")] = (typ, path, target)
        return out

    def rel_targets(self, part, suffix):
        return [p for typ, p, _ in self.rels_of(part).values() if p and typ.endswith(suffix) and self.ok(p)]

    # --- checks --------------------------------------------------------------------------------
    def check(self):
        rep = Report()
        self.check_package(rep)
        if self.main and self.ok(self.main):
            if self.tree(self.main).tag.startswith("{http://purl.oclc.org/ooxml/"):
                rep.add(ERROR, self.main, "strict")
            else:
                self.check_content(rep)
        return rep

    def check_package(self, rep):
        if len(set(self.names)) != len(self.names):
            dups = sorted({n for n in self.names if self.names.count(n) > 1})
            rep.add(ERROR, "package", "dup-entries", detail=", ".join(dups[:3]))
        if CT_NAME not in self.data:
            rep.add(ERROR, "package", "no-ct")
        elif self.names[0] != CT_NAME:
            rep.add(WARNING, "package", "ct-not-first")
        for name, data in self.data.items():
            if name.endswith((".xml", ".rels")):
                try:
                    ET.fromstring(data)
                except ET.ParseError as e:
                    self.bad_xml[name] = str(e)
                    rep.add(ERROR, name, "bad-xml", detail=str(e))
        if self.ok(CT_NAME):
            root = self.tree(CT_NAME)
            defaults = {d.get("Extension", "").lower() for d in root.findall("{%s}Default" % CTYPES)}
            overrides = {o.get("PartName", "").lower() for o in root.findall("{%s}Override" % CTYPES)}
            for name in self.names:
                ext = name.rsplit(".", 1)[-1].lower() if "." in posixpath.basename(name) else ""
                if name != CT_NAME and ("/" + name).lower() not in overrides and ext not in defaults:
                    rep.add(ERROR, "package", "no-ctype", detail=name)
        for name in self.names:
            if not name.endswith(".rels") or name in self.bad_xml:
                continue
            d = posixpath.dirname(posixpath.dirname(name))
            source = posixpath.join(d, posixpath.basename(name)[:-5]) if posixpath.basename(name) != ".rels" else ""
            for rid, (typ, path, raw) in self.rels_of(source).items():
                if path is not None and path not in self.data:
                    rep.add(ERROR, name, "broken-rel", detail="%s -> %s" % (rid, raw))
        for typ, path, _ in self.rels_of("").values():
            if typ.endswith("/officeDocument") and path:
                self.main = path
        if not self.main:
            rep.add(ERROR, "package", "no-main")

    def check_content(self, rep):
        styles_part = (self.rel_targets(self.main, "/styles") or [None])[0]
        self.styles_part = styles_part
        self.styles = Styles(self.tree(styles_part) if styles_part else None)
        self.numbering = self.load_numbering((self.rel_targets(self.main, "/numbering") or [None])[0])
        stories = [self.main]
        for suffix in ("/header", "/footer", "/footnotes", "/endnotes"):
            stories += [p for p in self.rel_targets(self.main, suffix) if p not in stories]
        self.seen = set()
        any_fa, text = False, []
        for part in stories:
            fa, t = self.check_story(part, rep)
            any_fa |= fa
            text.append(t)
        if any_fa:
            self.check_sections(rep)
        for part in stories + [p for p in (styles_part, self.numbering_part) if p]:
            self.check_order(part, rep)
        alltext = "".join(text)
        found = ["%s ×%d" % (ch, alltext.count(ch)) for ch in ARABIC if ch in alltext]
        if found:
            rep.add(WARNING, "text", "arabic-letters", detail=", ".join(found))
        digits = ARABIC_DIGITS.findall(alltext)
        if digits:
            rep.add(WARNING, "text", "arabic-digits", detail="".join(sorted(set(digits))))
        self.any_fa = any_fa

    def load_numbering(self, part):
        self.numbering_part = part if part and self.ok(part) else None
        if not self.numbering_part:
            return {}
        root = self.tree(part)
        abstract = {}
        for an in root.findall(w("abstractNum")):
            abstract[an.get(w("abstractNumId"))] = {
                lvl.get(w("ilvl")): lvl.find(w("numFmt")).get(VAL)
                for lvl in an.findall(w("lvl")) if lvl.find(w("numFmt")) is not None}
        nums = {}
        for num in root.findall(w("num")):
            a = num.find(w("abstractNumId"))
            fmts = dict(abstract.get(a.get(VAL), {})) if a is not None else {}
            for ov in num.findall(w("lvlOverride")):
                f = ov.find("%s/%s" % (w("lvl"), w("numFmt")))
                if f is not None:
                    fmts[ov.get(w("ilvl"))] = f.get(VAL)
            nums[num.get(w("numId"))] = fmts
        return nums

    def para_chain(self, p):
        ppr = p.find(w("pPr"))
        ps = ppr.find(w("pStyle")) if ppr is not None else None
        return self.styles.chain(ps.get(VAL) if ps is not None else self.styles.default_para)

    def para_levels(self, p, chain):
        out = []
        ppr = p.find(w("pPr"))
        if ppr is not None:
            out.append(("paragraph", ppr))
        out += [(Styles.label(s), s.find(w("pPr"))) for s in chain if s.find(w("pPr")) is not None]
        if self.styles.ppr_default is not None:
            out.append(("document defaults", self.styles.ppr_default))
        return out

    def run_levels(self, r, chain):
        out = []
        rpr = r.find(w("rPr"))
        if rpr is not None:
            out.append(("run", rpr))
        rs = rpr.find(w("rStyle")) if rpr is not None else None
        for s in self.styles.chain(rs.get(VAL) if rs is not None else self.styles.default_char) + chain:
            if s.find(w("rPr")) is not None:
                out.append((Styles.label(s), s.find(w("rPr"))))
        if self.styles.rpr_default is not None:
            out.append(("document defaults", self.styles.rpr_default))
        return out

    def check_story(self, part, rep):
        root = self.tree(part)
        parent = {c: p for p in root.iter() for c in p}

        def up(el, tag):
            x = parent.get(el)
            while x is not None and x.tag != tag:
                x = parent.get(x)
            return x

        paras = list(root.iter(w("p")))
        runs_of = {p: [] for p in paras}
        for r in root.iter(w("r")):
            p = up(r, w("p"))
            if p is not None:
                runs_of[p].append(r)
        any_fa, alltext = False, []
        for no, p in enumerate(paras, start=1):
            runs = runs_of[p]
            texts = ["".join(t.text or "" for t in r.findall(w("t"))) for r in runs]
            text = "".join(texts)
            alltext.append(text + "\n")
            if not text.strip():
                continue
            where = "paragraph %d «%s»" % (no, snippet(text))
            chain = self.para_chain(p)
            levels = self.para_levels(p, chain)
            bidi_at = first(levels, "bidi")
            bidi = bool(bidi_at and on(bidi_at[1]))
            persian = is_persian(text)
            if persian:
                any_fa = True
                if not bidi:
                    rep.add(ERROR, part, "para-no-bidi", where, fix=lambda p=p, c=chain: self.fix_para_bidi(p, c))
                else:
                    jc = first(levels, "jc")
                    if jc and jc[1].get(VAL) == "right":
                        rep.add(ERROR, part, "jc-right", where, detail=jc[0],
                                fix=lambda p=p: child(first_child(p, "pPr"), "jc").set(VAL, "start"))
                num = first(levels, "numPr")
                if num:
                    nid, ilvl = num[1].find(w("numId")), num[1].find(w("ilvl"))
                    fmt = self.numbering.get(nid.get(VAL) if nid is not None else None, {}).get(
                        ilvl.get(VAL) if ilvl is not None else "0")
                    if fmt in LATIN_NUMFMTS:
                        rep.add(WARNING, part, "latin-numbers", where, detail=fmt)
            elif bidi and LAT_WORD.search(text):
                rep.add(WARNING, part, "latin-rtl", where)
            for r, t in zip(runs, texts):
                if FA_WORD.search(t):
                    self.check_run(part, r, chain, where, rep)
                elif persian and bidi and t.strip() and PUNCT_ONLY.match(t.strip()):
                    rtl = first(self.run_levels(r, chain), "rtl")
                    if not (rtl and on(rtl[1])):
                        rep.add(WARNING, part, "punct-run-no-rtl", where,
                                fix=lambda r=r: set_on(first_child(r, "rPr"), "rtl"))
        for no, tbl in enumerate(root.iter(w("tbl")), start=1):
            text = "".join(t.text or "" for t in tbl.iter(w("t")))
            if not is_persian(text):
                continue
            tpr = tbl.find(w("tblPr"))
            levels = [("table", tpr)] if tpr is not None else []
            ts = tpr.find(w("tblStyle")) if tpr is not None else None
            levels += [(Styles.label(s), s.find(w("tblPr"))) for s in self.styles.chain(ts.get(VAL) if ts is not None else None)
                       if s.find(w("tblPr")) is not None]
            bv = first(levels, "bidiVisual")
            if not (bv and on(bv[1])):
                rep.add(ERROR, part, "table-no-bidivisual", "table %d «%s»" % (no, snippet(text)))
        rids = set(self.rels_of(part))
        for el in root.iter():
            for k, v in el.attrib.items():
                if k.startswith("{%s}" % RNS) and v and v not in rids:
                    rep.add(ERROR, part, "dangling-rid", detail="%s=%s" % (k.split("}")[1], v))
        return any_fa, "".join(alltext)

    def check_run(self, part, r, chain, where, rep):
        levels = self.run_levels(r, chain)
        rtl = first(levels, "rtl")
        if not (rtl and on(rtl[1])):
            rep.add(ERROR, part, "run-no-rtl", where, fix=lambda: set_on(first_child(r, "rPr"), "rtl"))
        font = None
        for label, rpr in levels:
            rf = rpr.find(w("rFonts"))
            if rf is not None and (rf.get(w("cs")) is not None or rf.get(w("cstheme")) is not None):
                font = (label, rf)
                break
        if font is None:
            rep.add(ERROR, part, "run-no-cs", where, fix=lambda: self.fix_cs_font(r))
        elif font[1].get(w("cstheme")) is not None:
            if font[1].get(w("cs")):
                if ("cstheme", id(font[1])) not in self.seen:
                    self.seen.add(("cstheme", id(font[1])))
                    rep.add(WARNING, part if font[0] == "run" else self.styles_part, "cstheme-hides-cs",
                            where if font[0] == "run" else font[0], detail=font[1].get(w("cs")),
                            fix=lambda rf=font[1]: rf.attrib.pop(w("cstheme"), None))
            else:
                rep.add(WARNING, part, "cs-theme", where, detail=font[1].get(w("cstheme")))
        elif font[1].get(w("cs")).strip().lower() in NO_PERSIAN_FONTS:
            rep.add(WARNING, part, "cs-no-persian", where, detail=font[1].get(w("cs")))
        lang = None
        for label, rpr in levels:
            lg = rpr.find(w("lang"))
            if lg is not None and lg.get(w("bidi")):
                lang = lg
                break
        if lang is None:
            rep.add(WARNING, part, "no-lang", where, fix=lambda: self.fix_lang(r))
        elif not lang.get(w("bidi")).lower().startswith("fa"):
            rep.add(WARNING, part, "lang-not-fa", where, detail=lang.get(w("bidi")),
                    fix=lambda lg=lang: lg.set(w("bidi"), "fa-IR"))
        for label, rpr in levels:
            for a, b, kind in (("sz", "szCs", "sz-no-szcs"), ("b", "bCs", "b-no-bcs"), ("i", "iCs", "i-no-ics")):
                el = rpr.find(w(a))
                if el is None or rpr.find(w(b)) is not None or (kind, id(rpr)) in self.seen:
                    continue
                self.seen.add((kind, id(rpr)))

                def twin(rpr=rpr, el=el, b=b):
                    t = child(rpr, b)
                    if el.get(VAL) is not None:
                        t.set(VAL, el.get(VAL))
                rep.add(ERROR, part if label == "run" else self.styles_part, kind,
                        where if label == "run" else "", detail=label, fix=twin)

    def check_sections(self, rep):
        root = self.tree(self.main)
        parent = {c: p for p in root.iter() for c in p}
        for no, sp in enumerate(root.iter(w("sectPr")), start=1):
            if parent.get(sp) is not None and parent[sp].tag == w("sectPrChange"):
                continue
            if not on(sp.find(w("bidi"))):
                rep.add(ERROR, self.main, "sect-no-bidi", "section %d" % no, fix=lambda sp=sp: set_on(sp, "bidi"))

    def check_order(self, part, rep):
        root = self.tree(part)
        for el in root.iter():
            rank = ORDERS.get(el.tag)
            if rank is None:
                continue
            kids = [c for c in el if c.tag in rank]
            tags = [c.tag for c in kids]
            dup = sorted({t for t in tags if t not in REPEATABLE and tags.count(t) > 1})
            if dup:
                rep.add(ERROR, part, "duplicate", detail="two w:%s in w:%s" % (dup[0].split("}")[1], el.tag.split("}")[1]))
            for a, b in zip(kids, kids[1:]):
                if rank[b.tag] < rank[a.tag]:
                    rep.add(ERROR, part, "order", detail="w:%s after w:%s in w:%s" % (
                        b.tag.split("}")[1], a.tag.split("}")[1], el.tag.split("}")[1]))
                    break

    # --- repairs -------------------------------------------------------------------------------
    def fix_para_bidi(self, p, chain):
        set_on(first_child(p, "pPr"), "bidi")
        jc = first(self.para_levels(p, chain), "jc")
        if jc and jc[1].get(VAL) in ("right", "end"):
            child(first_child(p, "pPr"), "jc").set(VAL, "start")

    def defaults_rpr(self):
        if not self.styles_part:
            return None
        root = self.tree(self.styles_part)
        dd = root.find(w("docDefaults"))
        if dd is None:
            dd = ET.Element(w("docDefaults"))
            root.insert(0, dd)
        rd = dd.find(w("rPrDefault"))
        if rd is None:
            rd = ET.Element(w("rPrDefault"))
            dd.insert(0, rd)
        return first_child(rd, "rPr")

    def fix_cs_font(self, r):
        target = self.defaults_rpr()  # one change in the defaults covers every run
        child(first_child(r, "rPr") if target is None else target, "rFonts").set(w("cs"), self.font)

    def fix_lang(self, r):
        target = self.defaults_rpr()
        child(first_child(r, "rPr") if target is None else target, "lang").set(w("bidi"), "fa-IR")

    def apply_fixes(self, rep, font):
        self.font = font
        done = {}
        for sev, part, kind, where, detail, fix in rep.items:
            if fix is None:
                continue
            fix()
            done[FIX_LABEL.get(kind, kind)] = done.get(FIX_LABEL.get(kind, kind), 0) + 1
        return done

    def word_parts(self):
        return [p for p in list(self.trees) if p.endswith(".xml") and p != CT_NAME and self.ok(p)]

    def normalize_all(self):
        return sum(normalize(el) for part in self.word_parts() for el in self.tree(part).iter() if el.tag in ORDERS)

    def repair(self, font):
        """Apply the safe repairs in place (in memory). Return {repair: count}."""
        before = {p: ET.tostring(self.tree(p)) for p in self.word_parts()}
        n_order = self.normalize_all()
        done = self.apply_fixes(self.check(), font)
        n_order += self.normalize_all()
        if n_order:
            done["schema order"] = n_order
        self.modified = {p for p in self.word_parts() if ET.tostring(self.tree(p)) != before.get(p)}
        return done

    # --- writing -------------------------------------------------------------------------------
    def serialize(self, name):
        for prefix, uri in self.nsdecl[name]:
            if prefix and not re.match(r"ns\d+$", prefix):
                try:
                    ET.register_namespace(prefix, uri)
                except ValueError:
                    pass
        body = ET.tostring(self.trees[name], encoding="unicode")
        orig = self.data[name].decode("utf-8-sig")
        m = re.search(r"<(?![?!])[^>]*>", orig)
        m2 = re.match(r"<[^>]*>", body)
        # Keep the original root tag (all xmlns declarations and mc:Ignorable), adding any
        # declaration ElementTree moved up to the root from an inner element.
        root_tag = m.group(0)
        declared = set(re.findall(r"\sxmlns(?::([\w.\-]+))?\s*=", root_tag))
        extra = [decl for decl, prefix in re.findall(r"\s(xmlns(?::([\w.\-]+))?=\"[^\"]*\")", m2.group(0))
                 if prefix not in declared]
        if extra:
            end = len(root_tag) - (2 if root_tag.endswith("/>") else 1)
            root_tag = root_tag[:end] + " " + " ".join(extra) + root_tag[end:]
        return (orig[:m.start()] + root_tag + body[m2.end():]).encode("utf-8")

    def save(self, out):
        order = ([CT_NAME] if CT_NAME in self.data else []) + [n for n in dict.fromkeys(self.names) if n != CT_NAME]
        infos = {i.filename: i for i in self.infos}
        tmp = out + ".part"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
            for name in order:
                zi = zipfile.ZipInfo(name, date_time=infos[name].date_time)
                zi.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(zi, self.serialize(name) if name in self.modified else self.data[name])
        os.replace(tmp, out)


def report(path):
    """Check one file; return (Report, Docx or None)."""
    try:
        doc = Docx(path)
    except CannotRun as e:
        rep = Report()
        rep.add(ERROR, "package", "bad-zip", detail=e)
        return rep, None
    return doc.check(), doc


def print_report(path, rep, doc=None):
    print("verify_docx: %s" % path)
    lines = rep.lines()
    for line in lines:
        print(line)
    if doc is not None and getattr(doc, "any_fa", True) is False:
        print("note: no Persian paragraph found, so the right-to-left checks did not apply")
    e = sum(1 for line in lines if line.startswith(ERROR))
    wn = len(lines) - e
    print("verify_docx: %d error(s), %d warning(s)" % (e, wn) if e else "verify_docx: OK (%d warning(s))" % wn)
    return e


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check (and with --fix, repair) right-to-left Persian in a .docx.")
    ap.add_argument("docx", help="the Word file to check")
    ap.add_argument("--fix", metavar="OUT.docx", help="write safe repairs to this new file (never in place)")
    ap.add_argument("--font", default="Vazirmatn", help="complex-script font --fix sets where none is set")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.docx):
        print("verify_docx: cannot open %s: no such file" % a.docx, file=sys.stderr)
        return 2
    if a.fix and os.path.abspath(a.fix) == os.path.abspath(a.docx):
        print("verify_docx: --fix writes a new file; give an output name different from the input", file=sys.stderr)
        return 2
    rep, doc = report(a.docx)
    errors = print_report(a.docx, rep, doc)
    if not a.fix:
        return 1 if errors else 0
    if doc is None or doc.bad_xml or not doc.main or not doc.ok(doc.main):
        print("verify_docx: cannot repair this file: fix the package errors above first", file=sys.stderr)
        return 1
    done = doc.repair(a.font)
    try:
        doc.save(a.fix)
    except OSError as e:
        print("verify_docx: cannot write %s: %s" % (a.fix, e.strerror), file=sys.stderr)
        return 2
    print("--fix: wrote %s (%s)" % (a.fix, ", ".join("%s ×%d" % kv for kv in done.items()) or "nothing to repair"))
    rep2, doc2 = report(a.fix)
    return 1 if print_report(a.fix, rep2, doc2) else 0


if __name__ == "__main__":
    raise SystemExit(main())
