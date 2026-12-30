# Synopsis brief

Read part of the Japanese script and report what happens, for the translators who will each see only a fragment.
Read-only: no edits, no translation work, no subagents. Your final message is the report.

The game (PS1, 1999): a romance adventure. The hero (first person 僕, the "Hero" in the speaker column) comes from a family
of psychics and has just found that he can possess (憑依) people and animals. Five heroines: Yuuka Ikoma (childhood friend,
karate), Chiaki Amagiri (shrine maiden), Aya Takachiho (class rep, 委員長), Emiri Matsuoka (transfer student), Yuko-sensei
(school nurse). Also Keigo Otori (friend), Yuta (boy genius), Alnico (Chiaki's dog), Miyazaki (Aya's bodyguard),
Genichiro and Sayaka Amagiri, Hazuki (ghost). 28 endings, September of one school year.

Input: `work/tl/bNNN.tsv`, the batches in your dispatch. Columns: id, speaker, box, limit, Japanese. An empty speaker is
the hero's narration. `Hero in X's body` is the hero speaking while he possesses X. The id up to the `_` is the scene
file: first letter = route, digits = event number, a doubled letter (AA, CC, YY) usually the possessed variant of the same
event. `# filled in from` lines repeat a line. Read every batch in full, in passes (offset/limit) when a Read is cut.

Report, in English, at most 1,300 words:
1. One line per scene file, in order: `FILE: what happens`, naming date or place when stated, who is possessed, and the
   game-over or ending a branch leads to. Merge near-identical variants (`A0004032 / AA004032: ...`).
2. **Reveals**: facts a translator must not give away early, with the file where each comes out, and earlier lines
   (by id) that hint at or misdirect from it.
3. **Voices**: for each character who speaks here, the Japanese markers (pronoun, endings, pet phrases, drawls) and how they
   address the hero and each other, with one or two ids.
4. **Running jokes, wordplay and terms** that need one shared English answer, with ids and your proposal.
5. **Unclear**: speaker or sex you could not settle.
