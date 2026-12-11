"""B1-B12 and K2 regression tests (see FIX-PLAN.md)."""
import os
import subprocess
import sys
import tempfile
import time

from harness import SCRIPTS, L, Z, check, fix, types

RLM = "‏"

# --- B1: Markdown, HTML, structured text ---------------------------------------
check("B1 html comment", fix("<!-- یادداشت , مهم -->"), "<!-- یادداشت , مهم -->")
check("B1 nbsp entity", fix("سلام&nbsp;دوست"), "سلام&nbsp;دوست")
check("B1 html attr + text", fix('<a href="x.html">لینک , اینجا</a>'), '<a href="x.html">لینک، اینجا</a>')
check("B1 md link target digits", fix("[فصل 2](chapter-2.md)"), "[فصل ۲](chapter-2.md)")
check("B1 md image", fix("![تصویر 1](img/a-1.png)"), "![تصویر ۱](img/a-1.png)")
check("B1 dotnet", fix("با .NET کار می کنم."), "با .NET کار می" + Z + "کنم.")
check("B1 unbalanced quote left alone", fix('او گفت "سلام و رفت.'), 'او گفت "سلام و رفت.')
check("B1 TSV", fix("نام\tسن\nعلی\t30"), "نام\tسن\nعلی\t30")
check("B1 tabs kept in prose", fix("سلام\t\tدنیا"), "سلام\t\tدنیا")
check("B1 VTT", fix("WEBVTT\n\n00:01.000 --> 00:04.000\nسلام , دوست"),
      "WEBVTT\n\n00:01.000 --> 00:04.000\nسلام، دوست")

# --- B2: English inside Persian lines -------------------------------------------
check("B2 citation", fix("(Smith, 2020; Jones, 2021) را دید."), "(Smith, 2020; Jones, 2021) را دید.")

check("B2 english sentence listing quoted Persian", fix("Patterns like («به عنوان یک…», «نقش مهمی») are common."),
      "Patterns like («به عنوان یک…», «نقش مهمی») are common.")
check("B2 same list in a Persian sentence", fix("نمونه‌ها: «یک», «دو» رایج‌اند."), "نمونه‌ها: «یک»، «دو» رایج‌اند.")
check("B2 English list of Persian terms", fix("It fixes RTL, نیم‌فاصله, ی/ک, digits and punctuation."),
      "It fixes RTL, نیم‌فاصله, ی/ک, digits and punctuation.")
check("B2 English line with quoted Persian keeps its comma",
      fix("He said «سلام» and left, then «خداحافظ»."), "He said «سلام» and left, then «خداحافظ».")
check("B2 line that is only a Persian quote", fix("«چرا رفتی?»"), "«چرا رفتی؟»")
check("B2 Persian list in quotes", fix("- «الف», «ب», «ج»"), "- «الف»، «ب»، «ج»")

# --- B3b: «تر» that is not a comparative --------------------------------------
check("B3b «تر و تمیز» is not flagged", "maybe_comparative_tar" in types("کلمه‌ها را مرتب و تر و تمیز تحویل داد."), False)
check("B3b «تر و تازه» is not flagged", "maybe_comparative_tar" in types("خیلی تر و تازه بود."), False)
check("B3b ambiguous «تر» is flagged", "maybe_comparative_tar" in types("لباسش تر شد."), True)

# --- B3: glued «می» detection precision ------------------------------------------
for w in ["میانجی", "مینی" + Z + "بوس", "میانسالی", "میهمانان", "میراث", "میکروب", "میزان"]:
    check("B3 no glued-mi for " + w, "maybe_glued_mi" in types("او " + w + " را دید."), False)
check("B3 glued verb found", "maybe_glued_mi" in types("او میرود."), True)
check("B3 glued nemi found", "maybe_glued_mi" in types("نمیدانم."), True)

# --- B4: standalone «می» ---------------------------------------------------------
check("B4 may date", fix("۱۵ می ۲۰۲۴"), "۱۵ می ۲۰۲۴")
check("B4 wine", fix("می ناب بنوش"), "می ناب بنوش")
check("B4 dar-mi", fix("درمی آید"), "درمی" + Z + "آید")

# --- B5: Arabic is not Persianized -------------------------------------------------
check("B5 quran brackets", fix("﴿بسم الله الرحمن الرحيم﴾ را خواند"), "﴿بسم الله الرحمن الرحيم﴾ را خواند")
check("B5 dayerat", fix("دایرة" + Z + "المعارف"), "دایرة" + Z + "المعارف")
check("B5 english line about letters", fix("The letter ي is Arabic yeh."), "The letter ي is Arabic yeh.")

# --- B6: technical numbers -----------------------------------------------------------
check("B6 python version", fix("نسخهٔ Python 3.12 نصب شد."), "نسخهٔ Python 3.12 نصب شد.")
check("B6 doi", fix("مقاله با DOI 10.1000/xyz123 منتشر شد."), "مقاله با DOI 10.1000/xyz123 منتشر شد.")
check("B6 isbn not half-converted", fix("شابک 978-3-16-148410-0 است."),
      {"شابک 978-3-16-148410-0 است.", "شابک ۹۷۸-۳-۱۶-۱۴۸۴۱۰-۰ است."})
check("B6 hex color", fix("رنگ #123456 را بزن"), "رنگ #123456 را بزن")
check("B6 footnote", fix("این جمله[^1] است."), "این جمله[^1] است.")
check("B6 windows 11", fix("سیستم" + Z + "عامل Windows 11 نصب شد."), "سیستم" + Z + "عامل Windows 11 نصب شد.")
check("B6 path", fix("فایل /usr/bin/python3 را ببین"), "فایل /usr/bin/python3 را ببین")

# --- B7: messy-text artifacts ---------------------------------------------------------
check("B7 not-sign half space", fix("می¬روم"), "می" + Z + "روم")
check("B7 zwsp", fix("کتاب​ها"), "کتاب" + Z + "ها")
check("B7 zwj", fix("کتاب‍ها"), "کتاب" + Z + "ها")
check("B7 zwnj at word edge", fix(Z + "کتاب" + Z + " خوب"), "کتاب خوب")
check("B7 presentation forms", fix("ﺳﻼﻡ ﺩﻭﺳﺖ"), "سلام دوست")
check("B7 heh + ye ezafe", fix("خانه ی من"), "خانه" + Z + "ی من")
check("B7 tari", fix("بزرگ تری"), "بزرگ" + Z + "تری")
check("B7 ezafe style kept", fix("خانه" + Z + "ی من و خانهٔ تو"), "خانه" + Z + "ی من و خانهٔ تو")
check("B7 OCR teh+hamza", fix("روزنامةٔ امروز"), "روزنامهٔ امروز")

# --- B8: indentation and fences -------------------------------------------------------
check("B8 tilde fence", fix("~~~\nx = 1, 2\n~~~\nسلام , دوست"), "~~~\nx = 1, 2\n~~~\nسلام، دوست")
check("B8 unclosed fence", fix("سلام , دوست\n```\ncode , 1"), "سلام، دوست\n```\ncode , 1")

# --- K1: ignore markers for deliberate wrong examples ------------------------------------
check("K1 ignore line", fix("✗ «می رود» <!-- persian-lint: ignore -->\nمی رود"),
      "✗ «می رود» <!-- persian-lint: ignore -->\nمی" + Z + "رود")
check("K1 off/on block", fix("<!-- persian-lint: off -->\nمی رود\n<!-- persian-lint: on -->\nمی رود"),
      "<!-- persian-lint: off -->\nمی رود\n<!-- persian-lint: on -->\nمی" + Z + "رود")

# --- B9: style on normalized text ------------------------------------------------------
check("B9 style sees glued form", any(x["type"] == "style" for x in L.suggestions("این کتاب میباشد.", style=True)), True)

# --- B11: separators --------------------------------------------------------------------
check("B11 persian thousands comma", fix("۱،۰۰۰ نفر"), "۱٬۰۰۰ نفر")
check("B10 digits latin incl. separators", fix("۱۲٪ و ۱٬۰۰۰ و ۳٫۵", digits="latin"), "12% و 1,000 و 3.5")

# --- B12: no quadratic blow-up ----------------------------------------------------------
t0 = time.time()
fix("سلام " + "a" * 60000 + "@" + "b" * 100)
check("B12 fast on a long latin run", time.time() - t0 < 2.0, True)

# --- K2: paragraph direction -------------------------------------------------------------
check("K2 bidi-start flagged", "bidi_start" in types("React یک کتابخانه است."), True)
check("K2 bidi-start list item", "bidi_start" in types("- Docker ابزار خوبی است."), True)
check("K2 bidi-start heading", "bidi_start" in types("## Python برای مبتدی" + Z + "ها"), True)
check("K2 bidi-start bold", "bidi_start" in types("**React** یک کتابخانه است."), True)
check("K2 no flag when Persian first", "bidi_start" in types("کتابخانهٔ React خوب است."), False)
check("K2 digits are weak", "bidi_start" in types("2024 سال خوبی بود."), False)
check("K2 english line not flagged", "bidi_start" in types("React is a library."), False)
check("K2 --bidi adds RLM", fix("React یک کتابخانه است.", bidi=True), RLM + "React یک کتابخانه است.")
check("K2 --bidi after list marker", fix("- Docker ابزار است.", bidi=True), "- " + RLM + "Docker ابزار است.")
check("K2 --bidi idempotent", fix(fix("React یک کتابخانه است.", bidi=True), bidi=True), RLM + "React یک کتابخانه است.")
check("K2 --bidi off by default", fix("React یک کتابخانه است."), "React یک کتابخانه است.")

# --- CLI: files, encodings, exit codes ---------------------------------------------------
LINT = os.path.join(SCRIPTS, "persian_lint.py")
TMP = tempfile.mkdtemp()


def run(args):
    p = subprocess.run([sys.executable, LINT] + args, capture_output=True)
    return p.returncode, p.stdout, p.stderr


def put(name, data):
    p = os.path.join(TMP, name)
    with open(p, "wb") as fh:
        fh.write(data)
    return p


rc, out, err = run(["--fix", put("crlf.txt", "سلام , دوست\r\nخوبی?\r\n".encode())])
check("B10 CRLF kept", out, "سلام، دوست\r\nخوبی؟\r\n".encode())
rc, out, err = run(["--fix", put("bom.txt", "﻿كتاب ها".encode())])
check("B10 BOM", out.decode("utf-8-sig"), "کتاب" + Z + "ها")
rc, out, err = run(["--check", put("cp1256.txt", "سلام".encode("cp1256"))])
check("B10 cp1256 clear error", (rc, b"Traceback" in err, b"UTF-8" in err), (2, False, True))
u16 = put("u16.txt", "كتاب".encode("utf-16"))
rc, out, err = run(["--fix", u16])
check("B10 utf-16", out.decode("utf-8"), "کتاب")
rc, out, err = run(["--in-place", u16])
check("B10 --in-place needs --fix", rc, 2)
rc, out, err = run(["--check", put("clean.txt", "این متن درست است.\n".encode())])
check("B3 exit 0 when clean", rc, 0)
sug = put("sugg.txt", "زمینِ تر بود.\n".encode())
rc, out, err = run(["--check", sug])
check("B3 exit 0 with suggestions only", rc, 0)
rc, out, err = run(["--check", "--strict", sug])
check("B3 --strict exits 1 on suggestions", rc, 1)
rc, out, err = run(["--check", put("fixable.txt", "سلام , دوست\n".encode())])
check("check exits 1 when fixes exist", rc, 1)
js = put("data.json", '{"a": "سلام"}'.encode())
rc, out, err = run(["--fix", js])
check("B1 refuses .json", rc, 2)
rc, out, err = run(["--fix", "--force", js])
check("B1 --force allows .json", rc, 0)
o = os.path.join(TMP, "o.txt")
rc, out, err = run(["--fix", put("in.txt", "سلام , دوست".encode()), "--out", o])
check("A4 --out writes a UTF-8 file", open(o, encoding="utf-8").read() if os.path.exists(o) else None, "سلام، دوست")
