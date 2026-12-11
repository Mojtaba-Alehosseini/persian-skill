# review-lenses.md: the review pass, and the verification checklist

Review the draft yourself in one pass, lens by lens in the order below, with the source and the
terminology brief from `lookup.py` at hand. For a long or high-stakes text, when the user wants an
extra check, you may give one subagent only the Persian draft (not the source), ask it for an
English back-translation, and compare that with the source yourself: a reader who hasn't seen the
source reports what the Persian really says.

## The lenses

1. **back-translation (fidelity).** Put the Persian back into English sentence by sentence, reading
   only the Persian, then compare with the source. Report every divergence: lost, added, softened,
   hardened or shifted meaning, and new ambiguity. Check the small words (*only, can, begin,
   enough, at least*), the hedges (*may, suggest*), the tense, and any place or feeling the source
   doesn't have (`pitfalls.md` P59, P62). Confirm that names, numbers, dates, and entities match.
   This lens has the final say.

2. **terminology.** Entries from `lookup.py` are candidates. Where an entry fits the sense in
   context, use it consistently; ignore entries that don't fit. For a famous work, use its canonical
   Persian terms (`pitfalls.md` P60).

3. **diction-grammar.** Word precision and syntax. Does each Persian word carry the source's exact
   weight? Check verb tense consistency, the ezafe (never written as a final «ه»; see section 2 of
   `typography-and-rtl.md`), «را» for definite objects, prepositions, natural word order. Flag
   imprecise or over-generic choices and any grammatical error.

4. **ai-tells.** Check the patterns in `ai-tells.md`: bureaucratic verbs (می‌باشد، مورد … قرار
   گرفتن، توسط), «یک» on every noun, «به عنوان» line after line, filler and announcements,
   rule-of-three, piled connectors, the dash habit, and uniform sentence rhythm. Also the
   machine-Persian habits in `pitfalls.md`: passives in narration (P32), it-clefts (P1), flat
   dialogue (P8), copied English images (P63). Fix clusters, not single normal uses (`ai-tells.md`
   §7 and §9).

5. **fluency-eloquence.** Natural rhythm at the register's level. Does the prose flow, or read like
   a calque? Match dignity to the text; a thriller and a treatise differ.

6. **modern-standards.** Living modern Persian. Catch archaic or stilted forms, over-Arabic phrasing
   where natural Persian exists, needlessly complex structure. Keep the register's formality without
   drifting into "museum Persian": «گریه کردند» over «گریستند» unless the register calls for it.

7. **oral / read-aloud.** Read the draft as if spoken. Flag tongue-twisters, consonant clusters,
   broken cadence, and clauses that don't land on a natural breath.

## Conflict-resolution priority (when lenses disagree)
1. Meaning fidelity (back-translation): highest
2. Terminology (entries that fit the sense)
3. Grammatical correctness
4. No AI tells
5. Oral fluency
6. Register and style
7. Modern accessibility
8. Aesthetic preference: lowest

## Output discipline
Show the user the final translation plus a two- or three-sentence note on the choices that matter.
Show drafts, lens notes, or the back-translation only when the user asks.

## Verification checklist (before delivering a translation)

1. **Complete and faithful.** The full meaning of the source is rendered. Nothing omitted, added,
   softened, or hardened. Alcohol, sex, politics, and religion are translated as written; published
   Iranian editions cut these, and a model trained on them may too. You don't. The author's tone
   and intent survive.
2. **Checked against the source.** Every proper noun (spelling, transliteration, identity), place
   name, number, date, age, quantity, and unit (recomputed; by default the source unit plus the
   metric value in parentheses at first mention, unless the user set a policy), every polarity or
   quantifier ("no one" vs "everyone", "missing" vs "present"), and every hedge.
3. **Mechanically clean.** For a file or a long block, `persian_lint.py --fix` has run; for a short
   reply, sections 1 to 4 of `typography-and-rtl.md` were applied by hand. A Persian line that will
   be shown in a chat app or on GitHub starts with a Persian word (`typography-and-rtl.md` §5).

The back-translation lens is the fastest way to catch a shifted or dropped meaning.
