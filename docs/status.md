# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. v1.0 published (2026-12-31), GitHub release `v1.0`.
- **Done:** phase 0 setup; phase 1 research and recon (`docs/re/`); phase 2 debug tool complete:
  - Cold-boot warp (`tools/debug/warp.lua`, zero `--debugger` overhead, supports 31 named scenes + dynamic `spc:<NAME>`
    for any of the 256 `.SPC` scripts and `ending:<N>` for all 28 endings + `FAST`/`UNLOCK` options).
  - Scene list (`tools/debug/scenes.tsv`) and wrapper (`tools/debug/regen.py`): 31/31 scenes (all title/hub/organizer/
    dictionary/memories/config/sound/save/load menus, 6 route dialogues, both choice layouts, `fukidashi`, staff message,
    game over, ending epilogue card, and credits roll) + 3/3 saves pass `scene_states.py regen` (34/34 ok, proof shots
    verified in `work/states/`).
  - Save editor (`tools/debug/save.py`, `tools/debug/save_layout.md`): verified `0x8007AA2C` XOR8+SUM32 checksums and PS1
    memcard directory XOR; game-written base save + 2 edited saves (`work/saves/base.mcd`, `edited_midgame.mcd`,
    `stress_unlocked.mcd`) all boot-load cleanly into My Room (`--sav-cases`).
  - String viewer (`tools/debug/string_viewer.lua` + `tools/debug/view_strings.py`): displays any string IDs from any
    `.SPC` inside the game's own dialogue box in one cold boot (looping `message`+`messclr` via `vm->pc`/`vm->sp`),
    logging `TEXT <id>` and shooting every page (verified on 6 multi-page strings from `C0001012`).
  - Free-space watch verification (`docs/re/exe.md`): 0 post-boot reads/writes in `0x80043A1C..0x80043DDC` (960 B EXE)
    and `0x8011E000..0x8012DFFF` (64 KB RAM) across dialogue, organizer, memories, and ending/credits.
  - Unit tests (`tests/test_debug_tools.py`): 4/4 tests passing in `tools/check.py`.
- **Phase 3 done:** `build.py` verifies both source hashes, extracts a fresh tree, repacks with mkpsxiso 2.30 and
  restores the two-track layout (`docs/re/disc.md`). `tests/test_identity.py` passed for both raw tracks and the cue.
  The unedited Japanese build (`build/kimi_en.cue`) cold-booted to name entry (`work/qa/smoke/final.png`).
- **Phase 4 done:** `python -X utf8 -m unittest tests.test_extract` passed all 5 tests against a fresh unpack.
  All 43,237 fields round-trip (1,010,450 bytes). `script/scenario.tsv` and `script/system.tsv` have 12,633
  translatable rows. `script/data.tsv` holds 3,777 protected rows. The viewer now reaches 100 more message
  blocks after HALT. See `docs/re/extraction.md` for IDs, controls, coverage and exclusions.
- **Phase 5 done:** `python -X utf8 tools/marker_gate.py` passed for 12,633 rows and 21 measured layouts.
  Both boxes.py checks reported zero problems. 31/31 cold-boot scenes, 3/3 saves, extra routes including
  quiz and scrolling diary, BIOS card title, ASCII and seven-row stress probes passed. 15 tests green.
  See [markers](re/markers.md) and [widths](boxes.tsv). Current build is a marker disc. Plain build is identity.
- **Phase 6 done:** `python -X utf8 tools/phase6.py` passed (lint, story-pass verdicts, graphics, movie captions). Two
  reviews failed; all their findings are fixed.
  - Text: all 12,633 rows of `script/scenario.tsv` and `script/system.tsv` are English. codex reviewed every batch
    (b001-b087) and all 37 story chapters, and reviewed each chapter again after every edit until it said `ok` on the
    present text. The verdict holds the hash of the reviewed chapter; `tools/phase6.py` makes the chapters afresh and
    compares (D18). **Any later edit to a script row makes its chapter stale:** `python -X utf8 tools/batches.py chapters`,
    then `python -X utf8 tools/review.py --story` (updates the manifest and reviews only the stale ones). Ten verdicts carry
    the note "filed again": the manifest was updated after those reviews, and the hashes prove the text is the same.
  - The chapter export labels alternatives and pictures from the bytecode (`tools/branches.py`).
  - Minor findings: `docs/polish.md`, all fixed or waived in phase 7.
  - Graphics: all 173 surveyed images have an English version, specified in `gfx/*.tsv` + `gfx/styles.json` and drawn by
    `tools/gfx.py` (previews in `work/gfx/out/`). 65 of them are signs, props and dictionary pictures added after the
    review (`gfx/signs.tsv`, D15). Ending cards get their artwork back from the game's own backgrounds and sprites
    (`gfx/sources.tsv`). Checked only as preview images so far, not in the game.
  - The magazine page `EF034` is English in all three pictures that show it: `T_04` gets it bent onto the desk
    (`gfx/meshes.tsv`), `END013` takes it over from `T_04`. `tools/gfx.py --check` now also tests single places in a picture
    (survey section 5), clear rects that cut a glyph (reviewed neighbours: `gfx/neighbours.tsv`) and changes outside the
    declared rects.
  - Opening movie: the 11 lyric lines have timed English in `gfx/movies.tsv` (`tools/movie.py` checks and previews them on
    the real frames).
- **Phase 7 done:** `python -X utf8 tools/phase7.py` passed (lint, unit tests, graphics, movie captions, polish list, build,
  `tools/verify.py`, smoke). `python -X utf8 build.py` now makes the English build (`--japanese`: identity).
  - Its first review failed; all findings are fixed, the check passes again and 34/34 debug scenes and saves ran on
    the fixed build.
  - Row width is measured as encoded (letter pairs, padding before symbols): `textform.cells`.
  - `tools/verify.py` (also in the pre-commit check, `tools/check.py`): every script module is walked beside the
    original (`tools/align.py`), in-place writes are checked against the build's log (`build/writes/`, `romdiff.py
    --writes`), archives and PAKs leaf by leaf, no Japanese left, and the rows as drawn (`build/english.tsv`) pass
    `boxes.py`.
  - Schedule: the arrow of a slot with several entries covered characters 19 and 20; label and arrow moved
    (`patches.SCHEDULE`). Card title: all 31 characters seen in the BIOS card browser.
  - `view_strings.py` reads the selected disc's own text; `--ids` are the script's IDs on either disc.
  - Inserted: all 12,633 rows, 173 images, 18 sprite records, the card title, the secret name keys, the lyrics overlay
    (`tools/lyrics.py` + `lyrics.asm`, checked at every line's first and last frame). 34/34 debug scenes and saves ran on
    the build (before the last story-review wording fixes).
  - Its second review failed on the script walk (message operands and closing pauses could change unnoticed): fixed.
    Rebuilt calls now match byte for byte, every pause is compared with the source's, the check passes again.
  - Two minor findings of that review are open: the width check measures the dictionary's name title as empty
    (`tools/verify.py`, `DIC_0000`), and pre-commit needs the installed skill (`romdiff.py`, `boxes.py` are not in
    `tools/`).
  - After the polish pass all 37 story chapters were reviewed again and are `ok` on the present text.
  - Seen in the game so far: dialogue, choices, speech bubble, dictionary, diary, profile, schedule, save/load, name entry,
    title, clock, move map, sound mode, ending card, credits, opening movie. Most redrawn images are not yet seen in game.
- **Phase 8 done:** `python -X utf8 tools/phase8.py` passed (smoke, text coverage, centred choices, visual verdicts, story
  verdicts). It reads the results of the last tour; after any rebuild the tour must run again (AGENTS.md, "Tour").
  - `tools/walk.py` plays every line of all 239 scripts that have text; `tools/menus.py` pages through every menu, all diary
    pages, dictionary entries, profiles, endings-seen states and full saves; `tools/pictures.py` shows every redrawn image
    in the game. 12,621 of 12,633 strings were seen on screen, the other 12 have a reason in `docs/text_unshown.tsv`.
  - The walker plays all branches of a script in a row, without story flags. It proves that text, boxes and pictures are
    right, not that a player's route reaches them. Real routes are for the playtesters in phase 9.
  - codex reviewed every contact sheet (rules: `docs/visual-qa-brief.md`). Fixed after its rounds: choice rows off centre,
    speaker icon beside narration, an eighth row in the first-aid scenes, underlines through the letters of the name
    entry, credits spacing, quotation marks on ending cards, YES/NO in their highlights, some lines of dialogue.
  - The game-over text stays in six rows, above the picture's "Game is over..." (`scenes.FEWER_ROWS`). The wide gap in the
    default name in the dictionary is the original's.
  - Checked again before the phase was closed: all tour logs and sheets are from the present build (its logs alone cover
    every string), and the pre-commit build gives the same disc, so the verdicts stay valid. 52 sheets went from
    `issue` to `ok` on the same pixels, after a rule was added to the brief. 31 of them were looked at once more in this
    session: misreadings by the reviewer, the walker's own effects or the original's look. The other 21 have the same
    kinds of complaint and were not opened again.
  - Addresses the tour uses: `docs/re/runtime.md`.
- **Phase 9 done:** `python -X utf8 tools/release.py --version 1.0 --force` passed all gates and built the verified release
  archive `release/KimiNoKimochi_EN_v1.0.zip` (`KimiNoKimochi_EN_v1.0.xdelta`, 3.4 MB, SHA-1
  `11c0b15863836c679a8a45abe6f27f28dfc4c461` + `README.md`; zip SHA-1 `e1e90ee19b28dc1d068eac26124f8976540cab17`).
  - Playtest: 10 agent playtest sessions (`work/playtest/pt01_opening`..`pt10_keigo_extras`, brief in
    `docs/playtester-brief.md`) played Title/Config/Sound Mode/Memories/New Game/Name Entry/Prologue, Organizer
    Schedule & Diary/Dictionary/Settings/Save & Load round-trip/Move Map, all 5 heroine routes (Aya, Chiaki, Yuuka,
    Emiri, Yuko), Keigo, possession choices, Ending 03 epilogue cards, full scrolling credits, and post-credits
    clear-data save on the release candidate (`build/kimi_en.bin` SHA-1 `9a3be618b80b634fa15db5b8a5ce32af26732a35`).
    0 blockers, 0 crashes/freezes, 0 leftover Japanese, 0 overflow/clipping, 0 glossary violations. All 12 reported
    items exported and triaged/ruled in `docs/bugs.md`.
  - Release gates: `build.py`, `tools/check.py` (all unit tests, strict lint, fresh `verify.py`), `tools/smoke.py`,
    `tools/verify.py` (zero leftover Japanese across all scripts, system tables, EXE, and redrawn graphics), `qa_gate.py`
    (1,249 visual QA sheets + 37 story chapters, `0 scenes to re-tour`), 4 page screenshots committed in
    `docs/screenshots/` (`01-title.png`, `02-dialogue.png`, `03-play.png`, `04-menu.png`), `textcover.py` (12,621/12,633
    shown, 12 waived), `boxes.py` (0 problems), `docs/polish.md` & `docs/bugs.md` fully ticked, `README.md` +
    `docs/release/README.md` placeholder-free, `tools/centre.py` (458 choice rows, 0 off centre), xdelta3 patch re-applied
    to clean Track 1 and verified byte-identical, `patchaudit.py` passed (`carries 4.1 MB`, `ok: no original data found
    in the patch`).
  - Cleaned after publishing (`clean.py`): `build/`, the playtest folders, the tour frames and the downloaded tools are
    gone. Before building or emulator work: `python tools/skill.py fetch_emu.py <name>` for each tool, then
    `python -X utf8 build.py`. The released disc was `build/kimi_en.cue` (`build/kimi_en.bin` CRC32 `77BD3697`, SHA-1
    `9a3be618b80b634fa15db5b8a5ce32af26732a35`; `build/kimi_en_track2.bin` byte-identical to original Track 2).
  - Published on the user's word (D27): public repo, GitHub release `v1.0` with that zip.
- **Next:** player bug reports (`gh issue list --label bug`).
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the machine).
- **Waiting on the user:** nothing blocking. Worth a look when convenient:
  - **Adapted lines (D14):** the cast are high-school students, so lines that described them sexually were rewritten as
    non-sexual comedy; the scenes, facts and choices stay. All rows are listed in `docs/adapted.md`.
  - Readings that no source or voice clip settles are guesses: the hero's default first name (Hyota), several staff names
    in the credits, and the place label for 霊安室 ("Mortuary").
  - Parts of three pictures are illegible in the original, so their English is ours: the newspaper headline (`EF026`), the
    brochure small print (`EF025`) and the love letter (`EF063`).
  - Some ending cards have small soft smudges where the picture under the Japanese caption had to be rebuilt (clearest on
    `END037`, also `END004`, `END023`, `END026`, `END030`). No lettering is left and the English is readable.
  - Signs in the scenery are redrawn too (D15, D16); lettering that never formed a character is left as it was.
  - The opening movie shows the song's lyrics in Japanese as part of its picture. Plan unless told otherwise (D19): the file
    stays as it is and the patch draws our English lines over them while it plays. A new encoding would put ~49 MB of the
    game's footage into the patch.
