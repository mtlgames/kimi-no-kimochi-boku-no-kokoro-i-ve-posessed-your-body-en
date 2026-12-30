# Translator brief - Kimi no Kimochi, Boku no Kokoro (PlayStation, 1999)

You translate part of the Japanese script of a romantic-comedy adventure game into English for a fan patch. A high-school boy
who can possess people spends September getting close to five heroines.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the next.
Translate everything yourself: no subagents, no machine translation, no scripts that generate English. Touch only
`work/tl/<batch>.out.tsv`; never edit `tools/`, `script/` or `glossary.md`.
Read files over ~4 KB in parts (Read with offset/limit): a whole read of a big file may come back cut. Batches run to ~200 lines.

## Read first
1. `docs/style-reference.md`: voices, mechanics, examples. Match them.
2. `docs/synopsis.md` down to "# Chapters": plot, people, and the reveals you must not tip early.
3. `build/terms_<batch>.txt`: binding names and terms for this batch (`glossary.md` has rulings at the top).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`, in story order. An empty speaker is the hero's narration. "Hero in Aya's
body" is the hero talking with her mouth. `(cont.)` means the speaker is carried over from the line before and may be wrong:
trust the text. `# filled in from ID: ...` lines are repeats the tool fills in; read them as context, don't output them.

Codes in the text:
- `{page}` the game waits for a button, then the text goes on below. `{wait}` the same with a cleared box. `{face:K}`,
  `{voice}` a new portrait or voice clip (often a change of speaker). Keep all of these: same number, same order, at the matching point.
- `<d63>word</d>` a highlighted dictionary link. Keep it, hugging the English word(s) for the same thing. Prefer the
  dictionary title given in the terms file when the sentence allows; inflect freely.
- `{line}` a deliberate line break. Free: use it only for verse, lists or letters. Lines wrap by themselves.
- `①`-`⑫` are little drawings: ① anger mark, ② ③ question marks, ④ sweat drop, ⑤ filled drop, ⑥ skull, ⑦ outline heart, ⑧ heart,
  ⑨ spiral, ⑩ sweat lines, ⑪ filled sweat, ⑫ broken heart. Keep each kind that occurs, after the sentence it decorates.

No spaces around `{page}`, `{wait}` or `{line}`, and none before an icon (`Yes!⑧`). Rows holding only dots are left out of the
batch (ids skip): a silence stands there. Branches are not marked: a sudden change of place or mood, or two versions of the
same scene in a row, is a new one. The first `messselect` row of a group can be the prompt ("Hmm, let's see...").

Limits: `message` rows have none (extra boxes are added), but stay near twice the number of Japanese characters. Choices
(`messselect`) are one row of 34 characters: short, parallel, clear about what the player does. `26x6` = 26 characters per
row, 6 rows: a dictionary entry is `Title{line}text`, title first.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool
`id<TAB>English`, every input id once, same order. Correct it with the edit tool too (`sed -i` is blocked). Plain ASCII: straight quotes, `...`, `--`; also allowed: the icons, ☆ ★ ♪ ♂ ♀ ◯ ×.

## Validate
`python -X utf8 tools/batches.py check <batch>` from the repo root; fix every reported id until it prints OK. If a glossary
rule forces nonsense in one line, word around it; if you can't, report it. Try one line with
`python -X utf8 tools/batches.py fit "text" --id ID`.

## Style
- Faithful: keep the information and the order of ideas; adapt idiom, not meaning; add nothing, skip nothing. Adapt
  wordplay so that the joke still lands (no translator notes).
- Natural spoken English. Supply subjects; don't copy Japanese sentence shapes ("As for...", "that kind of thing").
- Keep the speaker audible: Japanese register markers become English devices (see the voice table).
- In narration, "she"/"he" may stand where the Japanese repeats a name or 委員長; the check allows it. Keep the name where it is
  needed for clarity.
- Glossary names and terms exactly. Never abbreviate a name or term.
- Honorifics stay, hyphenated: Chiaki-chan, Otori-kun, Yuko-sensei. Given name first. Someone called by bare name stays bare.
- 「」 "...", 『』 '...' (or "..." for real speech), ・・・ `...`, ！？ `!?`.
- A sentence cut across ids must read on across them.

## The characters are high-school students (ruling D14)
Most of the cast is 16 or 17. Some lines describe their bodies, underwear or undress in a sexual way (health check, changing
room, lingerie shop, stray asides). Do not write sexualised English about them. Rewrite such a line around what else is in it:
the hero's panic, embarrassment, guilt or fear of being found out, and any plot fact, choice or joke that works without the
body. Example: he takes the boy-in-the-wrong-room scene as "I kept my eyes glued to the floor. If anybody noticed, I was
dead!" Keep the codes and the flow so the next line still follows. Romance, hugs, kisses, crushes and ordinary teasing are
translated normally. List every id you rewrote this way as `ADAPTED: id` in the report.

## Report (reply with only this)
Files written and entry count; then any lines: `ADAPTED: id`, `NEW TERM: jp -> en` (recurring names or terms not in the
glossary: pick one form and keep to it), `UNSURE: id - note`, `LONG: id - note`.
