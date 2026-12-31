# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers in the harness prompt (2026-12-30).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-30 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Skill default: engine work first, abbreviate only as a flagged last resort. |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | Translate all of it (titles, menus, banners, cards). Keep the Japanese logo only if it has no official English version. |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through every checkpoint. |
| D7 | 2026-12-30 | Existing saves or savestates | user's, none | None: build the debug tool. |
| D8 | 2026-12-30 | Review agent | claude, codex, opencode, antigravity | codex (the harness's setting; it wins over this table if it changes). |
| D9 | 2026-12-30 | Publishing | publish, stop at the zip | Replaced by D27 for v1.0. Stop at a built and verified release zip. Never `gh release create`, never change the repo's visibility. Pushing to main is approved. |
| D10 | 2026-12-30 | Reading of the default name 憑太 (no source gives one) | Hyota, Ryuta | Hyota: 憑 is read "hyo", the pun on 憑依 (possession). The player can change it and nobody says it aloud. The agent's default, not asked: say so if a published reading turns up. |
| D11 | 2026-12-30 | 天霧, 鳳 | Amagi or Amagiri; Ohtori or Otori | Amagiri and Otori, as the actors say them (`tools/voice.py`, clips A0018320, C0002120, C0003120, C0007165). |
| D12 | 2026-12-30 | English longer than the Japanese box | shorten the text, add boxes | Add boxes: `tools/scenes.py` rebuilds the message calls, so dialogue has no hard length limit. |
| D13 | 2026-12-30 | エミリ and えみり | one spelling, two | Emily (the real girl) and Emiri (the one at school); the game's own monitor text says EMILY. |
| D14 | 2026-12-30 | Lines that describe the high-school characters' bodies or undress in a sexual way (health check, changing room, lingerie shop, a few asides) | translate as is, adapt | Replaced by D28. Adapt. The characters are minors, so the agent does not write sexualised English about them. Those lines keep the scene, the facts, the choices and the comedy (panic, embarrassment, nearly being found out) and lose the sexual description. Romance, hugs, kisses and ordinary teasing stay. Every adapted row is listed in `docs/adapted.md`. |
| D15 | 2026-12-30 | Lettering inside the scenery, props and dictionary pictures (hospital, shop and airport signs, doujin banners, kanji charts, Microman logos) | keep as scenery, redraw | Redraw: D5 keeps only the title logo. 65 pictures, `gfx/signs.tsv`. Marks that never form a character stay (list in `docs/re/graphics.md`). The agent's reading of D5, not asked. |
| D16 | 2026-12-30 | Wording on those signs | literal, adapted | Names stay names (Yaokyu, Guren, Nakanishiya, Mira). Where an English word cannot fit a sign a few pixels high, a shorter one of the same meaning (`新書・文庫` BOOKS). Neighbours of a readable shop sign that were never readable get plain words (RAMEN, BOOKS, BAR). The banner `幼女伝説` in the Comi-T hall read TINY TALES under D14 (replaced by D28: now `LITTLE GIRL LEGEND`). The agent's default. |
| D17 | 2026-12-30 | One picture shown before the script chooses between several texts (`EF036` diary, `EF063` letter) | one version per branch, neutral text | Neutral English that contradicts no branch; the branch's own rows give the details. |
| D18 | 2026-12-30 | What counts as a reviewed chapter | any ok or fixed verdict, only ok on the present text | Only `ok`, given on exactly the text the script makes now (hash in the verdict, `tools/phase6.py`). Any later edit needs a new review of that chapter. |
| D19 | 2026-12-30 | The opening movie's lyrics, printed into its picture | leave Japanese, encode the movie again, draw over it while it plays | Draw over it: D5 exempts only the title logo, so the 11 lines get English. A new encoding would put about 49 MB of the game's footage into the patch. Timed text in `gfx/movies.tsv`, method in `docs/re/graphics.md`; the player code is phase 7 work. The agent's reading of D5, not asked. |
| D20 | 2026-12-30 | The red seal in `KAZUSA.TIM` | redraw, keep | Keep: a stamp in seal script, and the name it holds stands in English right beside it. The agent's default, not asked. |
| D21 | 2026-12-30 | Title prompt, 13 fixed letter cells | PRESS START ♥, PUSH START, a longer sentence | "PRESS START ♥": fits the cells and keeps the original heart. The agent's default, not asked. |
| D22 | 2026-12-30 | Move-map labels the game draws at half size | leave, shorten, draw full size | Full size: half-size English cannot be read. The selected place is still marked by the arrows, the pulse and full colour. The agent's default, not asked. |
| D23 | 2026-12-31 | Choice rows with an odd number of letters stood 4 px left of the centre | leave (a limit of two letters a cell), patch | Patch: the game now centres by the real width (`patches.CHOICE`). `tools/centre.py` allows 4 px, the difference between a narrow and a wide outer letter. |
| D24 | 2026-12-31 | The original's own English and its slips | correct, keep | Keep it where it is part of a picture or a soundtrack title ("Forget-me-not", "E.Matuoka", "TTI", "KARATE TEAM PRACTISE", "des.1998"). One text row is corrected: quiz answer "JOYNUS", because the track is called "JOYOUS". The agent's default, not asked. |
| D25 | 2026-12-31 | Strings the tour never shows | visit all, waive | 12 waived with a reason each in `docs/text_unshown.tsv`: default names replaced by the player's, map-script digits, a quiz town the dice cannot reach, the BIOS card title. |
| D26 | 2026-12-31 | Quotation marks on the ending cards | '...' like the original's 『』, "..." | "..." for speech, as in the dialogue (glossary, style rules); '...' stays for titles and stressed words. |
| D27 | 2026-12-31 | Publish v1.0? | publish, stop at the zip | Publish, then clean up ("publish then clean up"). Done like the sibling games: public repo under `mtlgames`, GitHub release v1.0. Covers v1.0 only; ask again before a later release. |
| D28 | 2026-12-31 | Faithfulness of translated scripts and signs (D14, D16) | keep D14 adaptations, translate faithfully | Translate faithfully to the original Japanese source; revert D14 and any decision to tone down or replace words. All 257 rows in `docs/adapted.md`, 9 unlisted duplicate rows, 24 additional softened rows, dictionary titles `0349`/`0506`, and the `幼女伝説` banner in `gfx/signs.tsv` were restored to faithful translations. |
| D29 | 2027-01-01 | Publish v1.1 release | keep local, publish GitHub release `v1.1` | Publish v1.1 to `mtlgames/kimi-no-kimochi-boku-no-kokoro-i-ve-posessed-your-body-en` (`v1.1` tag and `KimiNoKimochi_EN_v1.1.zip`). |
