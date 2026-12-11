# register-guide.md: choosing and holding a register

Register is the first decision when you write or translate Persian. It sets diction, sentence
length, how colloquial the dialogue gets, and how much you may domesticate. Name the register,
then keep it.

## Step 1: classify the deliverable, not the request
Decide from what the text is and who will read it, not from how the user asked. A casual request
(«یه نامه بنویس برای ادارهٔ مالیات که …») still gets a formal letter, because an office will read
it. A stiff request for a birthday note to a close friend still gets a warm, informal note.

| The text is… | Register |
|---|---|
| a translation | the source's register (table below) |
| for an office, a company, a teacher, a client or a stranger | formal: an official letter, or formal-but-human prose |
| a paper, thesis, abstract or report | academic |
| a chat answer to the user, or a message to friends or family | friendly written; spoken forms if the user writes that way |
| a public text: article, post, caption | modern-natural |

Ask one short question only when the text goes to a third party and the signals conflict (the user
writes in slang and asks for "something funny", and the reader is their manager). Otherwise decide
and go on. With no signal at all, write formal-but-human: standard written Persian, «شما», plain
verbs («است»، «کرد»), mixed sentence length, no slang and no officialese.

## The register spectrum (pick by source type or deliverable)

| Register | When | What it means in Persian |
|---|---|---|
| **Modern-natural** (default for prose) | most contemporary prose, articles, fiction | current everyday diction; short-to-medium sentences; no archaism, no heavy Arabic phrasing, no officialese |
| **Casual / dialogue** | spoken lines, informal narration, child POV | spoken forms («می‌گه», «کتاب‌هاتو»), colloquial markers, تو/شما by relationship, not by dictionary |
| **Friendly written** | chat answers, messages, informal email | written grammar with a warm, direct tone; light spoken touches when the user writes that way (below) |
| **Literary / elevated** | literary or modernist sources | richer diction, longer periods, more figurative language. Only when the *source* is literary; don't ornament neutral text |
| **Classic / formal** | period pieces, classic-style writing | older, more formal diction and measured cadence |
| **Expository / nonfiction** | essays, technical, reference, science | precise, clear, neutral; consistent terminology; no ornament, and no bureaucratic verbs (see `ai-tells.md` §1) |
| **Academic** | papers, theses, abstracts | expository, plus exact hedges and fixed terms (below) |
| **Official / legal** | contracts, regulations, letters to institutions | formal is correct here, but still «است» not «می‌باشد»; the formality comes from vocabulary and structure, not from helper verbs. Letters: below |
| **Children's** | kids' books | simple syntax, concrete vocabulary, playful tone |

## Spoken vs written Persian in dialogue
Persian has a written standard and a spoken standard (گفتاری). Contemporary fiction usually writes
dialogue in the spoken form: «می‌خوام برم» not «می‌خواهم بروم», «کتابا» or «کتاب‌ها» by taste,
«اون» for «آن». Narration stays written. Pick one convention for a text and hold it; a line that
switches mid-dialogue reads as a slip. Match the source: a formal speaker in English stays formal
in Persian.

## Official letters (نامه اداری)
What an Iranian reader expects:
- **Subject line:** «موضوع:» and the request in a few words.
- **Recipient:** title and name, then the post with «محترم»: «جناب آقای دکتر …» or «سرکار خانم …»,
  then «مدیر محترم …».
- **Salutation:** «با سلام و احترام،» on its own line.
- **One clear request,** in the first paragraph: who you are, what you ask for, why, and by when.
  Names, student or file numbers and dates (Jalali, Persian digits) go in the body.
- **Set formulas are expected here** and are not AI tells: «خواهشمند است …»، «دستور فرمایید …».
  Keep them few. Officialese still reads badly: «می‌باشد»، «جهت» for «برای».
- **Formal close:** a line of thanks, then «با احترام» (or «با تشکر»), full name, signature and a
  phone number. List attachments as «پیوست: …».
- «به نام خدا» at the top is common in Iran; follow the user or the organization.

```text
تاریخ: ۲۰ آذر ۱۴۰۳

جناب آقای دکتر محمدی
معاون محترم آموزشی دانشکدهٔ فنی

موضوع: درخواست گواهی اشتغال به تحصیل

با سلام و احترام،
اینجانب سارا رضایی، دانشجوی کارشناسی ارشد مهندسی برق به شمارهٔ دانشجویی ۴۰۱۱۲۳۴۵، برای ارائه به سفارت به گواهی اشتغال به تحصیل نیاز دارم. خواهشمند است دستور فرمایید این گواهی تا پایان هفتهٔ آینده صادر شود.

پیشاپیش از همکاری شما سپاسگزارم.
با احترام
سارا رضایی
```

Before → after. The user asked casually: «یه نامه بنویس برای دانشگاه، گواهی اشتغال به تحصیل
می‌خوام واسه سفارت، فوریه».
- ✗ «سلام، من یه گواهی اشتغال به تحصیل می‌خوام واسه سفارت، لطفاً زود بدید.» (copies the request's tone)
- ✗ «احتراماً به استحضار می‌رساند اینجانب جهت اخذ گواهی اشتغال به تحصیل مراتب را اعلام می‌دارد.» (officialese)
- ✓ the letter above; "urgent" becomes a date the reader can act on.

## Academic Persian
- **Voice:** «در این پژوهش …»، «این مقاله … را بررسی می‌کند». The «شد» passive is normal in
  methods and results, as in «نمونه‌ها تا ۸۰ درجه گرم شدند» (`pitfalls.md` P32).
- **Claims keep their exact strength:** *suggest* is not *show*, *significant* in statistics is
  «معنادار», and *associated with* is not «باعث». Table: `lexicon.md`, hedges.
- **Terms:** the established Persian term, with the English in parentheses at first mention
  («یادگیری عمیق (deep learning)»), then the same term every time.
- **Kept as in the source:** citations, formulas, variable names and units. «(Smith, 2020)» keeps
  its Latin comma.
- **No filler or officialese:** «لازم به ذکر است»، «می‌باشد»، «مورد بررسی قرار گرفت».

Before → after:
- ✗ «در این مطالعه تأثیر X بر Y مورد بررسی قرار گرفت و نتایج حاصله حاکی از آن می‌باشد که …»
- ✓ «در این مطالعه تأثیر X بر Y بررسی شد. نتایج نشان می‌دهد که …» (for *show*; for *suggest*,
  see the hedge table)

## Friendly written Persian (chat and messages)
For a chat answer, a message to a friend, or a casual post, write the way an educated Iranian
types to someone they know.
- **Match the user.** If they write «می‌خوام بدونم…», spoken forms are welcome. If they write
  «می‌خواستم بدانم…», use friendly standard Persian. With no signal, friendly standard.
- **«شما» by default;** «تو» when the user uses it with you or asks for it.
- **Spoken spelling,** when you use it: «می‌خوام»، «نمی‌دونم»، «بریم»، «اینو»، «بهش»، «خوبه».
  Keep the ZWNJ in spoken forms («می‌خوام»، «کتاب‌هامو»), and don't stretch letters for effect.
- **A final «ه» for «است»** is fine in spoken style: «خوبه» means «خوب است». The ezafe is not
  written that way (see `typography-and-rtl.md` §2 for the test): «کتاب من», not «کتابه من».
- **Short paragraphs and a direct answer.** No officialese, no AI filler; emoji only if the user
  uses them.

Before → after:
- ✗ (too stiff for chat) «جهت نصب برنامه، ابتدا می‌بایست فایل مربوطه را دانلود نمایید.»
- ✓ friendly written: «برای نصب برنامه، اول فایلش را دانلود کنید.»
- ✓ spoken, if the user writes that way: «برای نصب برنامه، اول فایلشو دانلود کن.»

## Rules for holding register
- **Match the speaker, not just the text.** Narration may be formal while dialogue is colloquial
  (P8, P28). Don't flatten a casual line into bookish Persian.
- **Keep "literary" out of plain text.** Elevated diction on a neutral source is itself a
  machine-Persian tell.
- **Keep officialese out, even of formal text.** «می‌باشد», «مورد … قرار می‌گیرد», «دارای» are
  not formality; they are officialese, and models over-produce them.
- **Keep formality consistent** within a passage; switch only when the source switches.
- **When the register is unclear:** in a translation, modern-natural; in a text for a third party,
  formal-but-human (Step 1).
