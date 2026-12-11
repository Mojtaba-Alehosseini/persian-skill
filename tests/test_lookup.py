"""C1/C2: lookup.py finds idioms in any tense, skips names and false friends, shows the sense."""
from harness import K, check

G, I = K.load("glossary.tsv"), K.load("idioms.tsv")


def found(text, key):
    return key in [h[0] for h in K.find_en(G, text) + K.find_en(I, text, idiom=True)]


def found_fa(text, key):
    return key in [h[0] for h in K.find_fa(G + I, text)]


check("C1 a name is not ham", found("Hamed went home.", "ham"), False)
check("C1 make it quick is not the idiom", found("Make it quick, please.", "make it"), False)
check("C1 we made it is the idiom", found("We made it!", "make it"), True)
check("C1 none of your business", found("None of your business.", "business"), False)
check("C1 business as a topic", found("Our business grew.", "business"), True)
check("C1 past tense and capitals", found("She BROKE THE ICE at last.", "break the ice"), True)
check("C1 irregular past + possessive", found("He lost his temper again.", "lose your temper"), True)
check("C1 curly apostrophe", found("Don’t get on my nerves.", "get on someone's nerves"), True)
check("C1 begin is not gin", found("He began to begin.", "gin"), False)
check("C1 reverse: the verb رسید is not receipt", found_fa("رسید را دیدم", "receipt"), False)
check("C1 reverse: آلوده is not plum", found_fa("آب آلوده بود", "plum"), False)
check("C1 reverse: Virginia is not gin", found_fa("ویرجینیا", "gin"), False)
check("C1 reverse: power cut found", found_fa("او همزمان رسید و برق رفت.", "the lights went out"), True)
sense = {h[0]: h[2] for h in K.find_en(G, "The grim statistics in this issue.")}
check("C2 grim carries its sense", "mood" in sense.get("grim", ""), True)
row = {r[0]: r for r in G}
check("C2 receipt is not an invoice", row["receipt"][1], "رسید")
check("C2 refund is not loan repayment", "بازپرداخت" in row["refund"][1], False)
idi = {r[0]: r for r in I}
check("C2 butterflies is not dread", "دلم شور می‌زند" in idi["butterflies in my stomach"][1], False)
check("C2 blue moon means rarely", "دوازده" in idi["once in a blue moon"][1], False)
check("C2 wit is not بدیهه", "بدیهه" in row["wit"][1], False)
