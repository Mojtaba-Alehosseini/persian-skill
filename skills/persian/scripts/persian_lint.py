#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""persian_lint.py - deterministic Persian text mechanics fixer and linter (stdlib only).

Part of the `persian` skill. It fixes what needs no judgment: Arabic vs Persian letters, digits,
ZWNJ (نیم‌فاصله), punctuation, spacing, kashida, and broken half-spaces from Word or OCR.
It reports, but never changes, what needs judgment: a bare «تر», a glued «میرود», em dashes,
a Persian line that starts with a Latin word (it displays left-to-right), and, with --style,
officialese and machine-Persian phrases.

USAGE
    python persian_lint.py --check FILE             report; exit 1 if fixes are pending
    python persian_lint.py --fix FILE               fixed text to stdout
    python persian_lint.py --fix FILE --out OUT     fixed text to a UTF-8 file (best on Windows)
    python persian_lint.py --fix --in-place FILE
    python persian_lint.py --check --style FILE     also flag officialese / AI phrases
    options: --digits {persian,latin,keep}  --bidi  --strict  --json  --force  --keep-arabic

SAFETY
    It works on spans, not whole lines. Code, URLs, emails, HTML tags and entities, link targets,
    versions, IPs, DOIs, ISBNs, paths, timestamps, footnote marks, ﴿…﴾ and Arabic passages are
    never touched. A mark or digit changes only when its own Persian context says so, so English
    inside Persian text keeps its punctuation. JSON, CSV/TSV and subtitle timing are left alone,
    and files with those extensions are refused unless --force. Running it twice changes nothing.
"""
import argparse
import json
import re
import sys
import unicodedata

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ZWNJ, RLM = "\u200c", "\u200f"
KASHIDA, EN_DASH = "\u0640", "\u2013"
SENT = "\ue000"  # stands in for a protected span while a line is being fixed

PL = "\u0621-\u064a\u066e-\u06d5\u06fa-\u06fc\u06ff"          # Persian/Arabic letters
PLD = PL + "\u064b-\u0655\u0670"                               # ... plus harakat, tanwin, hamza above
LAT = "A-Za-z\u00c0-\u00d6\u00d8-\u00f6\u00f8-\u024f"
FA_DIG = "۰۱۲۳۴۵۶۷۸۹"
LATIN_TO_FA = str.maketrans("0123456789", FA_DIG)
ARABIC_TO_FA = str.maketrans("٠١٢٣٤٥٦٧٨٩", FA_DIG)
TO_LATIN = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٪٬٫", "01234567890123456789%,.")
CHAR_MAP = str.maketrans({"ي": "ی", "ى": "ی", "ك": "ک"})
_FA = re.compile("[" + PL + "]")
_LA = re.compile("[" + LAT + "]")

HA_SUFFIXES = "هایشان|هایتان|هایمان|هایی|هایم|هایت|هایش|های|ها"
JOIN_SUFFIXES = HA_SUFFIXES + "|ترین|تری|تر|اند|ایم|اید|ام|ات|اش|ای|مان|تان|شان"
HEH_STOPWORDS = {"که", "چه", "نه", "به", "سه", "ده", "مه", "بله", "آنچه", "چنانچه", "اگرچه", "گرچه",
                 "کوه", "گروه", "انبوه", "شکوه", "اندوه", "ستوه", "فقیه", "شبیه", "تنبیه", "توجه", "وجه"}
MI_NEXT_STOP = {"است", "و", "را", "که", "از", "با", "به", "در", "هم", "نیز", "یا", "تا", "چه", "این",
                "آن", "ناب", "گلرنگ", "خانه"}
LEX_COMP = "بهتر|بیشتر|کمتر|بدتر|کهتر|مهتر|بیش‌تر|کم‌تر|به‌تر"
AR_WORDS = {"هذا", "هذه", "ذلك", "تلك", "التي", "الذي", "الذين", "في", "على", "إلى", "عن", "قال", "كان",
            "كانت", "ليس", "لم", "لن", "هو", "هي", "إن", "ثم", "قد", "حتى", "عليه", "إنه"}
AR_WORDS = {w.translate(CHAR_MAP) for w in AR_WORDS}
FA_WORDS = {"را", "است", "که", "این", "آن", "می", "برای", "از", "با", "به", "هم", "یک", "شد", "کرد", "بود",
            "اما", "اگر", "شما", "او", "نیز", "خود", "کند", "شود", "دارد", "نیست", "تا", "هست", "ها"}

# Glued «می» verbs that --check reports (a closed list: precision over recall).
_PRES = ("کن شو رو گوی آی ده خواه توان دان گیر بین زن خور رس کش گذار ساز یاب نویس خوان پرس گرد مان "
         "نشین پذیر شناس فرست آور بر دار باش رسان پوش خند گری ترس فهم شنو نگر اندیش افت ریز دو خواب "
         "سوز پز کوش جوی گشای آموز فروش خر شکن بند لرز چرخ گذر").split()
_PAST = ("کرد شد رفت گفت آمد داد خواست توانست دانست گرفت دید زد خورد رسید کشید گذاشت ساخت یافت نوشت "
         "خواند پرسید گشت ماند نشست پذیرفت شناخت فرستاد آورد برد داشت بود رساند پوشید خندید گریست "
         "ترسید فهمید شنید نگریست اندیشید افتاد ریخت دوید خوابید سوخت پخت کوشید جست گشود آموخت فروخت "
         "خرید شکست بست لرزید چرخید گذشت").split()
GLUED_MI = {p + s + e for p in ("می", "نمی") for s in _PRES for e in ("م", "ی", "د", "یم", "ید", "ند")}
GLUED_MI |= {p + s + e for p in ("می", "نمی") for s in _PAST for e in ("", "م", "ی", "یم", "ید", "ند")}
GLUED_MI |= {"میتوان", "نمیتوان"}

# Reported with --style, never auto-fixed: each is sometimes right, and the fix is a rewrite.
STYLE_FLAGS = [
    (r"می‌باشد|می‌باشند|میباشد|میباشند", "«می‌باشد» -> «است / هستند»"),
    (r"می‌گردد|می‌گردند", "«می‌گردد» as a passive helper -> «می‌شود» or an active verb"),
    (r"مورد\s+\S+\s+قرار\s+(?:می‌گیرد|گرفت|گرفته|داد|می‌دهد)",
     "«مورد … قرار گرفتن» -> plain verb (استفاده می‌شود، بررسی کردند)"),
    (r"\bدارای\b", "«دارای X است» -> «X دارد»"),
    (r"\bتوسط\b", "«توسط» agent passive -> active sentence (او نوشت)"),
    (r"\bبه عنوان\b|\bبه‌عنوان\b", "«به عنوان» is often a calque of English 'as'; try dropping it"),
    (r"\bبه منظور\b|\bبه‌منظور\b|\bدر راستای\b|\bدر جهت\b", "bureaucratic connector -> «برای»"),
    (r"لازم به ذکر است|شایان ذکر است|قابل ذکر است|قابل توجه است که",
     "announcement filler; delete it and state the point"),
    (r"نه تنها .{0,60}? بلکه", "«نه تنها … بلکه» is over-used by models; try a plain sentence"),
    (r"\bدر نهایت\b|\bدر پایان\b|\bبه طور کلی\b|\bدر مجموع\b", "summary connector; usually delete"),
    (r"\bاین امر\b|\bاین موضوع\b|\bاین مسئله\b", "abstract subject; name the concrete thing"),
    (r"\bایفا می‌کند\b|\bنقش (?:مهم|کلیدی|حیاتی)",
     "«نقش مهمی ایفا می‌کند» is the Persian 'plays a crucial role'; say what it does"),
]

# ---------------------------------------------------------------------------- protection
_FENCE = re.compile(r"^[ \t]{0,3}(`{3,}|~{3,})")
_TIMESTAMP = re.compile(r"^\s*(?:\d{1,2}:)?\d{1,2}:\d{2}[,.]\d{3}\s*-->")
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s")
_INDENTED = re.compile(r"^(?: {4,}|\t)\S")
_A = "A-Za-z0-9_.-"
_INLINE = re.compile("|".join([
    r"(`+)(?!`).+?(?<!`)\1(?!`)",                                   # inline code, any backtick run
    r"<!--.*?-->",                                                   # html comment
    r"</?[A-Za-z][^<>\n]*>",                                         # html tag, autolink
    r"&(?:[A-Za-z][A-Za-z0-9]{1,30}|#\d{1,7}|#[xX][0-9A-Fa-f]{1,6});",  # html entity
    r"(?<=\])\([^()\n]*(?:\([^()\n]*\)[^()\n]*)*\)",                 # markdown link / image target
    r"^\s*\[[^\]\n]+\]:\s*\S+.*$",                                    # reference link definition
    r"^\s*\d+[.)](?=\s)",                                             # ordered-list marker
    r"\[\^[^\]\n]+\]",                                                # footnote marker
    r"﴿[^﴾\n]*﴾",                                                     # Qur'anic brackets
    r"(?:https?://|ftp://|www\.)[^\s<>\"«»]+",                        # URL (trailing marks trimmed)
    r"data:[^\s)\"']+",                                               # data URI
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}",  # email
    r"\b10\.\d{4,9}/[^\s\"<>«»]+",                                    # DOI
    r"\d{1,2}:\d{2}:\d{2}[,.]\d{3}",                                  # timestamp
    r"(?<![" + _A + r"\\/])(?:[A-Za-z]:\\|\.{0,2}/)?(?:[" + _A + r"]+[/\\])+[" + _A + r"]*[A-Za-z][" + _A + "]*",
    r"#[0-9A-Fa-f]{3,8}\b|#\d+\b",                                    # colour / issue number
    r"\b[vV]\d+(?:\.\d+)+[\w.-]*",                                    # v-version
    r"(?<![\d.])\d+(?:\.\d+){2,}(?![\d.])",                           # IP, dotted version
    r"\b\d{1,5}(?:-\d{1,7}){2,}-[\dXx]\b",                            # ISBN
    r"(?<![A-Za-z0-9٠-٩۰-۹_-])(?=[A-Za-z0-9٠-٩۰-۹_-]*[A-Za-z])(?=[A-Za-z0-9٠-٩۰-۹_-]*\d)[A-Za-z0-9٠-٩۰-۹_-]+",
    r"هـ(?=[.\s]|$)",                                                 # the abbreviation هـ (هـ.ش)
]), re.MULTILINE)
_URL_TRAIL = ".,;:!?،؛؟»"


def _mask(line):
    spans, out, pos = [], [], 0
    for m in _INLINE.finditer(line):
        s, e = m.start(), m.end()
        if s < pos:
            continue
        tok = line[s:e]
        if tok.startswith(("http", "ftp", "www.", "10.")):
            while tok and (tok[-1] in _URL_TRAIL or (tok[-1] == ")" and tok.count("(") < tok.count(")"))):
                tok, e = tok[:-1], e - 1
        out.append(line[pos:s] + SENT)
        spans.append(tok)
        pos = e
    out.append(line[pos:])
    return "".join(out), spans


def _unmask(masked, spans, original):
    parts = masked.split(SENT)
    if len(parts) != len(spans) + 1:
        return original  # a rule damaged a placeholder: keep the line as it was
    return "".join(p + (spans[i] if i < len(spans) else "") for i, p in enumerate(parts))


def _counts(s):
    return len(_FA.findall(s)), len(_LA.findall(s))


def _is_arabic(line):
    words = re.findall("[" + PL + "]+", line.translate(CHAR_MAP))
    strong = line.count("ة") + line.count("ى") + sum(w in AR_WORDS for w in words)
    if not strong and not re.search("[يك]", line):
        return False
    ar = strong + sum(1 for w in words if w.startswith("ال") and len(w) > 3)
    fa = sum(w in FA_WORDS for w in words) + len(re.findall("[پچژگ]", line))
    return ar >= 2 and ar > 2 * fa


def _structured(text):
    s = text.strip()
    if s[:1] in "{[":
        try:
            json.loads(s)
            return True
        except ValueError:
            pass
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if len(lines) >= 2:
        for d in ("\t", ","):
            counts = {ln.count(d) for ln in lines}
            if len(counts) == 1 and min(counts) >= 1 and (d == "\t" or ", " not in text):
                return True
    return False


def _prepare(text):
    """Split into lines; decide which lines are protected; decide if the document is Persian."""
    lines = [(ln.rstrip("\r\n"), ln[len(ln.rstrip("\r\n")):]) for ln in text.splitlines(keepends=True)]
    prot = [False] * len(lines)
    fence, in_code, prev_blank, prev_list, in_comment = None, False, True, False, False
    off = False
    for i, (ln, _) in enumerate(lines):
        # deliberate wrong examples in docs: <!-- persian-lint: off --> ... <!-- persian-lint: on -->,
        # or one line that contains "persian-lint: ignore"
        if "persian-lint: off" in ln or off or "persian-lint: ignore" in ln:
            prot[i] = True
            off = "persian-lint: on" not in ln and (off or "persian-lint: off" in ln)
            continue
        if fence:
            prot[i] = True
            m = _FENCE.match(ln)
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) and not ln.strip().strip(fence[0]):
                fence = None
            continue
        m = _FENCE.match(ln)
        if m:
            fence, prot[i] = m.group(1), True
            continue
        if in_comment or ("<!--" in ln and "-->" not in ln.split("<!--", 1)[1]):
            prot[i] = True
            in_comment = "-->" not in ln.split("<!--")[-1] if "<!--" in ln else "-->" not in ln
            continue
        blank = not ln.strip()
        if _INDENTED.match(ln) and (in_code or (prev_blank and not prev_list)):
            prot[i], in_code = True, True
        elif not blank:
            in_code = False
        if _TIMESTAMP.match(ln) or ln.strip() == "WEBVTT":
            prot[i] = True
            if i and re.fullmatch(r"\s*\d+\s*", lines[i - 1][0]):
                prot[i - 1] = True
        if not prot[i] and _is_arabic(re.sub("﴿[^﴾]*﴾", "", ln)):
            prot[i] = True
        if not blank:
            prev_list = bool(_LIST_ITEM.match(ln)) or (prev_list and ln[:1] in " \t")
        prev_blank = blank
    fa = la = 0
    for i, (ln, _) in enumerate(lines):
        if not prot[i]:
            f, l_ = _counts(_mask(ln)[0])
            fa, la = fa + f, la + l_
    return lines, prot, fa > la


def _side(s, i, step, limit=80):
    """Script ('fa' / 'la' / None) of the nearest letter from index i, going left or right."""
    n = 0
    while 0 <= i < len(s) and n < limit:
        c = s[i]
        if _FA.match(c):
            return "fa"
        if _LA.match(c):
            return "la"
        i, n = i + step, n + 1
    return None


# ---------------------------------------------------------------------------- fixing
def _fix_line(s, doc_fa, digits, keep_arabic, bump):
    def sub(pattern, repl, name, flags=0):
        nonlocal s
        s, n = re.subn(pattern, repl, s, flags=flags)
        bump(name, n)

    sub("[\ufb50-\ufdff\ufe70-\ufefe]+", lambda m: unicodedata.normalize("NFKC", m.group(0)), "presentation_forms")
    fa, la = _counts(re.sub("«[^»]*»", "", s))   # quoted Persian examples do not make an English line Persian
    if fa + la == 0:                              # ...but a line that is only quotes is judged by them
        fa, la = _counts(s)
    fa_line = fa > 0 and fa >= la

    # broken half-spaces from Word, the web and OCR
    sub("(?<=[" + PLD + "])[\u00ac\u200b\u200d](?=[" + PL + "])", ZWNJ, "fake_half_space")
    sub(ZWNJ + "{2,}", ZWNJ, "double_zwnj")
    sub("(?<=[" + PLD + "])" + ZWNJ + "[ ]+(?=(?:" + JOIN_SUFFIXES + ")(?![" + PL + "]))", ZWNJ, "zwnj_space")
    sub(ZWNJ + "(?=[ ])|(?<=[ ])" + ZWNJ, "", "zwnj_space")
    sub("(?<![" + PLD + "])" + ZWNJ + "|" + ZWNJ + "(?![" + PL + "])", "", "zwnj_edge")

    if not keep_arabic and (fa_line or la == 0):
        new = s.translate(CHAR_MAP)
        bump("arabic_to_persian_letters", sum(a != b for a, b in zip(s, new)))
        s = new
        sub("ة(?![ " + ZWNJ + "]?ال)", "ه", "arabic_to_persian_letters")
        sub("\u06c0", "ه\u0654", "heh_yeh_normalized")

    sub(r"(?:(?<=\s)|^)" + KASHIDA + r"+(?=\s|$)", EN_DASH, "kashida_dash_to_en_dash")
    sub(KASHIDA, "", "kashida_removed")

    if digits == "latin":
        new = s.translate(TO_LATIN)
        bump("digits_to_latin", sum(a != b for a, b in zip(s, new)))
        s = new
    elif digits == "persian":
        sub("[٠-٩]", lambda m: m.group(0).translate(ARABIC_TO_FA), "digits_to_persian")

        def conv(m):
            tok = m.group(0)
            if re.search("[0-9]", tok):
                left, right = _side(s, m.start() - 1, -1), _side(s, m.end(), 1)
                if not (left == "fa" or (left is None and (right == "fa" or (right is None and doc_fa)))):
                    return tok
            new = tok.translate(LATIN_TO_FA)
            if re.fullmatch(r"[۰-۹]{1,3}(?:[,،][۰-۹]{3})+", new):
                new = re.sub("[,،]", "\u066c", new)
            if new != tok:
                bump("digits_to_persian", 1)
            return new
        s = re.sub(r"(?<![0-9۰-۹A-Za-z])[0-9۰-۹]+(?:[.,،:/][0-9۰-۹]+)*", conv, s)
        sub(r"(?<=[۰-۹])[ ]?%", "٪", "percent_to_persian")

    # , ; ? belong to Persian when the nearest letter before them is Persian
    out = list(s)
    commas = [m.start() for m in re.finditer(",", s)]
    # In an English line, a list that has any English item keeps all its commas English.
    latin_list = not fa_line and any(_side(s, j - 1, -1) == "la" or _side(s, j + 1, 1) == "la" for j in commas)
    for m in re.finditer(r"[,;?]", s):
        i = m.start()
        if m.group(0) == "," and latin_list:
            continue
        if 0 < i < len(s) - 1 and s[i - 1].isdigit() and s[i + 1].isdigit():
            continue  # a separator inside a number (1,000), not sentence punctuation
        if not fa_line and s[:i].rstrip()[-1:] in ("»", ")", "]", '"', "”", "'"):
            continue  # an English sentence listing quoted Persian items keeps its own comma
        if _side(s, i - 1, -1) == "fa" and (_side(s, i + 1, 1) == "fa" or fa_line):
            out[i] = {",": "،", ";": "؛", "?": "؟"}[m.group(0)]
            bump("punct_to_persian", 1)
    s = "".join(out)

    # quotation marks: the context before the opening mark decides
    def quote_pairs(opening, closing):
        nonlocal s
        idx = [i for i, c in enumerate(s) if c in (opening + closing)]
        if opening == closing and len(idx) % 2:
            return
        chars, k = list(s), 0
        while k + 1 < len(idx):
            a, b = idx[k], idx[k + 1]
            if opening != closing and (s[a] != opening or s[b] != closing):
                k += 1
                continue
            before = _side(s, a - 1, -1)
            f, l_ = _counts(s[a + 1:b])
            if before == "fa" or (before is None and f > l_):
                chars[a], chars[b] = "«", "»"
                bump("quotes_to_guillemets", 1)
            k += 2
        s = "".join(chars)
    quote_pairs('"', '"')
    quote_pairs("“", "”")

    # spacing around Persian punctuation
    sub(r"(?<=[^\s" + LAT + r"\-*+>|#،؛؟!.:,;?])[ \t]+(?=[،؛؟])", "", "space_before_punct")
    if fa_line:
        sub("(?<=[" + PLD + "۰-۹»)])[ \t]+(?=[.!:](?:\\s|$|[»)\\]*_~\"'،؛؟!.:]))", "", "space_before_punct")
    sub(r"«[ \t]+", "«", "space_inside_guillemets")
    sub(r"(?<=\S)[ \t]+»", "»", "space_inside_guillemets")
    sub("([،؛؟])(?=[" + PL + "۰-۹«])", r"\1 ", "space_after_punct")
    sub("(?<=[" + PL + "])!(?=[" + PL + "])", "! ", "space_after_punct")
    if fa_line:
        sub(r"(?<=\S) {2,}(?=\S)", " ", "collapsed_spaces")
    sub("(?<=[" + PL + ZWNJ + r"])\.{3,}", "…", "ellipsis")

    # ZWNJ: «می» + verb, plural «ها», «ترین/تری», «تر» in clear comparatives, enclitics after silent heh
    def mi(m):
        nxt = m.group(2)
        if nxt in MI_NEXT_STOP or (nxt[-1] not in "مدتی" and nxt != "توان"):
            return m.group(0)
        if re.search(r"(?:ماه|[0-9۰-۹])[ ]+$", s[:m.start()]):
            return m.group(0)
        bump("zwnj_mi_prefix", 1)
        return m.group(1) + ZWNJ
    s = re.sub("(?<![" + PLD + ZWNJ + "])((?:بر|در|فرو|وا|باز)?ن?می)[ ]+(?=([" + PL + "]+))", mi, s)
    sub("(?<=[" + PLD + "])[ ]+(" + HA_SUFFIXES + ")(?![" + PL + "])(?! و هوی)", ZWNJ + r"\1", "zwnj_plural_ha")
    sub("(?<=[" + PLD + "])[ ]+(ترین|تری)(?![" + PL + "])", ZWNJ + r"\1", "zwnj_comparative")
    sub("(?<=[" + PLD + "])[ ]+تر(?=[ ]+از(?![" + PL + "]))", ZWNJ + "تر", "zwnj_comparative")
    sub("(?<=[" + PLD + "])[ ]+تر(?=[ ]+و[ ]+(?:" + LEX_COMP + "|[" + PL + "]+(?:[ ]+|" + ZWNJ + ")تر)(?![" + PL + "]))",
        ZWNJ + "تر", "zwnj_comparative")
    sub("(?<=" + ZWNJ + "تر و )([" + PL + "]+)[ ]+تر(?![" + PL + "])", r"\1" + ZWNJ + "تر", "zwnj_comparative")

    def heh(m):
        w = m.group(1)
        if w in HEH_STOPWORDS or w.endswith("اه"):
            return m.group(0)
        bump("zwnj_heh_enclitic", 1)
        return w + ZWNJ + m.group(2)
    s = re.sub("(?<![" + PL + ZWNJ + "])([" + PL + "]*ه)[ ]+(اند|ایم|اید|ام|ات|اش|ای|ی)(?![" + PL + "])", heh, s)
    return s


_PREFIX = re.compile(r"^([ \t]*(?:>[ \t]*)*(?:#{1,6}[ \t]+|[-*+][ \t]+|\d+[.)][ \t]+)?)")


def _first_strong(content):
    for c in content:
        if c == RLM or _FA.match(c):
            return "fa"
        if _LA.match(c):
            return "la"
    return None


def normalize(text, digits="persian", bidi=False, keep_arabic=False):
    """Return (fixed_text, stats); stats maps rule name -> count. Repeats until stable."""
    stats = {}
    for _pass in range(3):
        new = _normalize_once(text, digits, bidi, keep_arabic, stats)
        if new == text:
            break
        text = new
    return text, stats


def _normalize_once(text, digits, bidi, keep_arabic, stats):
    def bump(name, n):
        if n:
            stats[name] = stats.get(name, 0) + n

    if text.startswith("\ufeff"):
        text = text[1:]
    if _structured(text):
        return text
    lines, prot, doc_fa = _prepare(text)
    out = []
    for i, (ln, end) in enumerate(lines):
        if not prot[i] and ln.strip():
            for _pass in range(3):  # repeat until stable, so a second run never changes anything
                masked, spans = _mask(ln)
                new = _unmask(_fix_line(masked, doc_fa, digits, keep_arabic, bump), spans, ln)
                if new == ln:
                    break
                ln = new
            if bidi and doc_fa and not ln.lstrip().startswith("|") and _FA.search(ln):
                pre = _PREFIX.match(ln).group(1)
                if _first_strong(ln[len(pre):]) == "la":
                    ln = pre + RLM + ln[len(pre):]
                    bump("bidi_rlm", 1)
        out.append(ln + end)
    return "".join(out)


# ---------------------------------------------------------------------------- reporting
def suggestions(text, style=False):
    """Things we detect but never change: they need a human (or the model) to decide."""
    if _structured(text):
        return [{"type": "structured_data", "hint": "JSON / CSV / TSV: fix the text values, not the file.",
                 "context": ""}]
    fixed = normalize(text)[0]
    lines, prot, doc_fa = _prepare(fixed)
    out = []

    def add(kind, hint, ctx):
        out.append({"type": kind, "hint": hint, "context": ctx.replace("\n", " ")})

    for i, (ln, _) in enumerate(lines):
        if prot[i] or not ln.strip():
            continue
        masked, _spans = _mask(ln)
        for m in re.finditer("(?<=[" + PLD + "])[ ]+(تر)(?![" + PL + "])", masked):
            if re.search("(?:^|[^" + PL + ZWNJ + "])و$", masked[:m.start()]) or \
                    re.match("[ ]+و[ ]+(?:تمیز|خشک|تازه)", masked[m.end():]):
                continue   # «و تر», «تر و تمیز», «تر و خشک»: not a comparative
            add("maybe_comparative_tar", "space + «تر»: join as «‌تر» if comparative; leave it if it means 'wet'.",
                masked[max(0, m.start() - 12):m.end() + 3])
        for m in re.finditer("(?<![" + PL + ZWNJ + "])(ن?می[" + PL + "]+)", masked):
            if m.group(1) in GLUED_MI:
                add("maybe_glued_mi", "«می» glued to a verb: write «می‌…» with a ZWNJ.",
                    masked[max(0, m.start() - 3):m.end() + 3])
        for m in re.finditer("—", masked):
            add("em_dash", "em dash: rare in Persian prose; restructure, or use a spaced en dash (–).",
                masked[max(0, m.start() - 12):m.end() + 12])
        if doc_fa and _FA.search(ln):
            cells = ln.split("|") if ln.lstrip().startswith("|") else [ln[len(_PREFIX.match(ln).group(1)):]]
            if any(_first_strong(c.strip()) == "la" and _FA.search(c) for c in cells):
                add("bidi_start", "Persian line starts with a Latin word, so it displays left-to-right. "
                    "Start with a Persian word («کتابخانهٔ React…») or use --bidi for plain text.", ln[:40])
        if style:
            for pat, hint in STYLE_FLAGS:
                for m in re.finditer(pat, masked):
                    add("style", hint, masked[max(0, m.start() - 15):m.end() + 15])
    return out


def line_changes(original, fixed):
    o, f = original.split("\n"), fixed.split("\n")
    return [{"line": i, "before": a, "after": b} for i, (a, b) in enumerate(zip(o, f), start=1) if a != b]


STRUCTURED_EXT = (".json", ".srt", ".vtt", ".csv", ".tsv", ".html", ".htm", ".xml", ".yaml", ".yml", ".po")


def _fail(msg):
    print("persian_lint: " + msg, file=sys.stderr)
    return 2


def main(argv=None):
    p = argparse.ArgumentParser(description="Deterministic Persian text mechanics fixer and linter.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="report only (default)")
    mode.add_argument("--fix", action="store_true", help="write the fixed text")
    p.add_argument("--in-place", action="store_true", help="with --fix: rewrite the file")
    p.add_argument("--out", help="with --fix: write the fixed text to this UTF-8 file")
    p.add_argument("--json", action="store_true", help="machine-readable report (with --check)")
    p.add_argument("--style", action="store_true", help="also flag officialese / machine-Persian phrases")
    p.add_argument("--strict", action="store_true", help="with --check: exit 1 on suggestions too")
    p.add_argument("--digits", choices=["persian", "latin", "keep"], default="persian")
    p.add_argument("--bidi", action="store_true", help="add an RLM to Persian lines that start with a Latin word")
    p.add_argument("--keep-arabic", action="store_true", help="never change Arabic letters")
    p.add_argument("--force", action="store_true", help="process JSON, CSV, subtitle, HTML, XML, YAML or PO files")
    p.add_argument("file", nargs="?", default="-", help="input file (default stdin)")
    a = p.parse_args(argv)
    if (a.in_place or a.out) and not a.fix:
        p.error("--in-place and --out need --fix")
    if a.file.lower().endswith(STRUCTURED_EXT) and not a.force:
        return _fail("%s is structured data. Fix the text values, not the file (or use --force)." % a.file)
    try:
        data = sys.stdin.buffer.read() if a.file == "-" else open(a.file, "rb").read()
    except OSError as e:
        return _fail("cannot read %s: %s" % (a.file, e.strerror))
    enc = "utf-8"
    if data.startswith(b"\xef\xbb\xbf"):
        enc, data = "utf-8-sig", data[3:]
    elif data.startswith((b"\xff\xfe", b"\xfe\xff")):
        enc = "utf-16"
    try:
        text = data.decode("utf-16" if enc == "utf-16" else "utf-8")
    except UnicodeDecodeError:
        return _fail("%s is not UTF-8 (it may be Windows-1256). Save it as UTF-8 and run again." % a.file)

    fixed, stats = normalize(text, digits=a.digits, bidi=a.bidi, keep_arabic=a.keep_arabic)
    sugg = suggestions(fixed if a.fix else text, style=a.style)
    if a.fix:
        if a.in_place and a.file != "-":
            raw = fixed.encode("utf-16") if enc == "utf-16" else (
                b"\xef\xbb\xbf" if enc == "utf-8-sig" else b"") + fixed.encode("utf-8")
            with open(a.file, "wb") as fh:
                fh.write(raw)
            print("fixed: %s (%d changes)" % (a.file, sum(stats.values())), file=sys.stderr)
        elif a.out:
            with open(a.out, "w", encoding="utf-8", newline="") as fh:
                fh.write(fixed)
            print("wrote: %s (%d changes)" % (a.out, sum(stats.values())), file=sys.stderr)
        else:
            sys.stdout.buffer.write(fixed.encode("utf-8"))
            sys.stdout.flush()
        if sugg:
            print("%d item(s) need judgment (run --check for details)" % len(sugg), file=sys.stderr)
        return 0

    changes = line_changes(text, fixed)
    total = sum(stats.values())
    if a.json:
        print(json.dumps({"stats": stats, "changes": changes, "suggestions": sugg}, ensure_ascii=False, indent=2))
    elif not total and not sugg:
        print("clean - no mechanics issues found.")
    else:
        print("persian_lint: %d auto-fixable change(s) across %d line(s)" % (total, len(changes)))
        for rule, n in sorted(stats.items(), key=lambda kv: -kv[1]):
            print("  %4d  %s" % (n, rule))
        for ch in changes[:40]:
            print("\n  line %d:\n    - %s\n    + %s" % (ch["line"], ch["before"], ch["after"]))
        if sugg:
            print("\n  %d suggestion(s) needing judgment:" % len(sugg))
            for s in sugg[:30]:
                print("    ? %s: ...%s...  %s" % (s["type"], s["context"], s["hint"]))
    return 1 if total or (a.strict and sugg) else 0


if __name__ == "__main__":
    raise SystemExit(main())
