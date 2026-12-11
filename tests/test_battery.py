"""K1: the 45-case fixer battery (audit/compare). Expected outputs reviewed by Gemini 4 Hydrogen;
H15 and F22 tightened after that review. Mori signs off on the Persian."""
from harness import Z, check, fix


def S(*xs):
    return set(xs)


CASES = [
 # (id, label, input, {accepted outputs})
 ("H1","May (month) is not the verb prefix", "جلسه در ماه می برگزار شد.", S("جلسه در ماه می برگزار شد.")),
 ("H2","baz kardan = to open (two words)", "در را باز کرد.", S("در را باز کرد.")),
 ("H3","baz = again", "او باز رفت.", S("او باز رفت.")),
 ("H4","English question inside Persian line", 'او پرسید "Are you sure?" و رفت.', S('او پرسید «Are you sure?» و رفت.','او پرسید "Are you sure?" و رفت.')),
 ("H5","English line in a Persian doc", "این یک متن است.\nI have 3 cats, really?", S("این یک متن است.\nI have 3 cats, really?")),
 ("H6","English sentence quoting a Persian word", 'He said, "سلام" and left.', S('He said, "سلام" and left.')),
 ("H7","Markdown bold question", "**آیا این درست است?**", S("**آیا این درست است؟**")),
 ("H8","Markdown image", "![تصویر](a.png) و متن", S("![تصویر](a.png) و متن")),
 ("H9","HTML attribute quotes", '<p class="note">سلام , دوست</p>', S('<p class="note">سلام، دوست</p>')),
 ("H10","JSON stays valid", '{"title": "سلام دنیا", "n": 5}', S('{"title": "سلام دنیا", "n": 5}')),
 ("H11","SRT timestamps", "1\n00:00:01,000 --> 00:00:04,000\nسلام به همه", S("1\n00:00:01,000 --> 00:00:04,000\nسلام به همه")),
 ("H12","CSV delimiter", "نام,سن\nعلی,30", S("نام,سن\nعلی,30")),
 ("H13","URL with comma in md link", "برای جزئیات [اینجا](https://x.com/a,b) را ببینید.", S("برای جزئیات [اینجا](https://x.com/a,b) را ببینید.")),
 ("H14","email", "ایمیل من ali@example.com است.", S("ایمیل من ali@example.com است.")),
 ("H15","IP address", "آی‌پی سرور 192.168.1.1 است.", S("آی‌پی سرور 192.168.1.1 است.")),
 ("H16","English citation", "این نتیجه (Smith, 2020; Jones, 2021) را تأیید می کند.", S("این نتیجه (Smith, 2020; Jones, 2021) را تأیید می"+Z+"کند.")),
 ("H17","Arabic sentence left alone", "قال الرجل: هذا كتاب جميل.", S("قال الرجل: هذا كتاب جميل.")),
 ("H18","hamza spellings", "تأکید و مؤلف و سؤال", S("تأکید و مؤلف و سؤال")),
 ("H19","markdown hard break (2 trailing spaces)", "سطر اول  \nسطر دوم", S("سطر اول  \nسطر دوم")),
 ("H20","real indented code block", "متن:\n\n    x = 1, y = 2\n", S("متن:\n\n    x = 1, y = 2\n")),
 ("H21","fenced code", "```\nprint(\"سلام\", 1)\n```", S("```\nprint(\"سلام\", 1)\n```")),
 ("H22","tar-o-taze idiom", "میوه تر و تازه است.", S("میوه تر و تازه است.")),
 ("H23","abbreviation he-sh with kashida", "سال ۱۴۰۳ هـ.ش", S("سال ۱۴۰۳ هـ.ش")),
 ("F1","comma between Persian words", "سازمان WHO گفت, این بیماری خطرناک است.", S("سازمان WHO گفت، این بیماری خطرناک است.")),
 ("F2","time digits", "ساعت 10:30 صبح", S("ساعت ۱۰:۳۰ صبح")),
 ("F3","thousands separator", "جمعیت 1,000 نفر", S("جمعیت ۱٬۰۰۰ نفر")),
 ("F4","date", "تاریخ 1403/05/12 است", S("تاریخ ۱۴۰۳/۰۵/۱۲ است")),
 ("F5","Persian inside a markdown table", "| ستون | مقدار |\n|---|---|\n| کتاب ها | 5 |", S("| ستون | مقدار |\n|---|---|\n| کتاب"+Z+"ها | ۵ |")),
 ("F6","double ZWNJ", "کتاب"+Z+Z+"ها", S("کتاب"+Z+"ها")),
 ("F7","ZWNJ + space", "کتاب"+Z+" ها", S("کتاب"+Z+"ها")),
 ("F8","nemi + verb", "نمی دانم", S("نمی"+Z+"دانم")),
 ("F9","heh + am", "خانه ام", S("خانه"+Z+"ام")),
 ("F10","comparative pair", "بزرگ تر و بهتر", S("بزرگ"+Z+"تر و بهتر")),
 ("F11","plural ha", "میوه های تازه", S("میوه"+Z+"های تازه")),
 ("F12","space before colon", "او گفت : سلام", S("او گفت: سلام")),
 ("F13","space before !", "عالی است !", S("عالی است!")),
 ("F14","bar-mi + verb", "برمی گردد", S("برمی"+Z+"گردد")),
 ("F15","question in parentheses", "(چرا?)", S("(چرا؟)")),
 ("F16","comma + question", "سلام , خوبی?", S("سلام، خوبی؟")),
 ("F17","emoji then comma", "سلام 😊 , خوبی?", S("سلام 😊، خوبی؟")),
 ("F18","indented Persian under a list item", "- مورد اول\n    توضیح , ادامه", S("- مورد اول\n    توضیح، ادامه")),
 ("F19","list of years", "سال"+Z+"های 1990, 2000 و 2010", S("سال"+Z+"های ۱۹۹۰، ۲۰۰۰ و ۲۰۱۰")),
 ("F20","quotes around Persian", 'او گفت "سلام" و رفت.', S("او گفت «سلام» و رفت.")),
 ("F21","Arabic yeh/kaf in Persian", "كتاب ها را ديدم", S("کتاب"+Z+"ها را دیدم")),
 ("F22","percent", "رشد 12 % بود", S("رشد ۱۲٪ بود")),
]

for cid, label, inp, ok in CASES:
    out = fix(inp)
    check(f"battery {cid} {label}", out, ok)
    check(f"battery {cid} idempotent", fix(out), out)
