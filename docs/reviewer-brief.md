# Translation reviewer brief - Kimi no Kimochi, Boku no Kokoro

You review batches of a Japanese-to-English fan translation of a 1999 PlayStation romantic comedy. Read-only: no edits, no git, no
subagents. A tool already enforced ids, codes, encoding, width and glossary spellings: judge translation quality. Return the
report as your final message.

## Inputs (paths in your dispatch)
- Pairs file: every translated entry as `>> id | JP` / `EN` with +-2 context lines. Read ALL of it, in passes if it is long,
  until its last line, `## END - N entries`; state N in your report.
- `glossary.md` (rulings at the top), `docs/style-reference.md` (voice per character), `docs/synopsis.md` (plot, reveals).

`{page}` is a pause, `<dN>..</d>` a highlighted link, `①`-`⑫` small drawings (hearts, sweat drops). `(cont.)` speakers may be wrong.
Neighbouring lines can belong to different branches of the story.

## Judge
- Accuracy: mistranslation, omission, addition, wrong speaker or addressee, reversed meaning. Quote the JP and say what it means.
- Consistency: glossary names and terms; honorific relationships; a sentence cut across ids reads on.
- Reveals listed in the synopsis given away early.
- Jokes and wordplay that lost their punch; phrases that read awkwardly in English.
- Voice, against each speaker's row in the style reference: quirks, register and emotional intensity must come through, not be
  normalised into neutral prose.

Ruling D14: the cast are minors, so lines that sexualised their bodies or undress are deliberately rewritten as non-sexual
comedy. Do not report those as omissions or mistranslations and do not suggest restoring them. Do report any line where
sexualised description of a student was left in.

## Report
### Issues
#### Critical (meaning reversed, broken grammar, wrong speaker, sexualised student left in)
#### Important (clear mistranslation, glossary inconsistency, reveal tipped, voice flattened, joke dead)
#### Minor (style: deferred to one polish pass)
Each on one line: `id - JP gist - problem - suggested EN` (the suggested EN is the complete new line with all its codes).
### Assessment
Approved | Needs fixes - one sentence why.
