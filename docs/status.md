# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check, not started (phase 6 passed 2026-12-30).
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
  - Open Minor findings: `docs/polish.md`, for phase 7.
  - Graphics: all 173 surveyed images have an English version, specified in `gfx/*.tsv` + `gfx/styles.json` and drawn by
    `tools/gfx.py` (previews in `work/gfx/out/`). 65 of them are signs, props and dictionary pictures added after the
    review (`gfx/signs.tsv`, D15). Ending cards get their artwork back from the game's own backgrounds and sprites
    (`gfx/sources.tsv`). Checked only as preview images so far, not in the game.
  - The magazine page `EF034` is English in all three pictures that show it: `T_04` gets it bent onto the desk
    (`gfx/meshes.tsv`), `END013` takes it over from `T_04`. `tools/gfx.py --check` now also tests single places in a picture
    (survey section 5), clear rects that cut a glyph (reviewed neighbours: `gfx/neighbours.tsv`) and changes outside the
    declared rects.
  - Opening movie: the 11 lyric lines have timed English in `gfx/movies.tsv` (`tools/movie.py` checks and previews them on
    the real frames). The code that draws them is not written yet.
- **Next:** phase 7, put it all in the build. The plain build is still the Japanese identity build.
  1. `tools/english.py` inserts dialogue so far; extend it to system rows (dictionary with `patches.DICTIONARY`, profiles,
     diary, schedule with `patches.SCHEDULE`, not tested yet, EXE messages, sound test).
  2. `DIARY.DAT`: rewrite the pointer table (450 u32 from +4, text from 0x70C, two zero bytes after each entry, the last
     pointer = header word), since English entries have free length.
  3. Graphics: `gfx.redrawn()` + `gfx.replace()` per archive, then `patches.sprites(exe, gfx/cells.txt)`. Without the sprite
     patches the save card and profile labels are cut. The unselected move-map labels are drawn at half width by the game:
     check they can be read.
  4. PS1 card title: move the string to 0x80043A1C, patch the `lui`/`addiu` at 0x80079A40/44; 31 full-width characters,
     "Kimi no Kimochi, Boku no Kokoro".
  5. Name entry (family name first in Japanese), and the secret staff keys: `SECRET` in `tools/insert.py` must match what
     the English S_URA rows tell the player to type.
  6. `DIC_0000` has a blank first row in the original.
  7. Go through `docs/polish.md`, then re-review the chapters it touched.
  8. Opening lyrics: draw `gfx/movies.tsv` over `VOICE/OP.STR` while it plays (D19; what the overlay must do is at the end of
     `docs/re/graphics.md`). Check it in the emulator from the first line to the last.
  9. Make the English build the default, keep the identity build as a test, then `romdiff`, fit and one-command check.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the machine).
- **Waiting on the user:** nothing blocking. Worth a look when convenient:
  - **Adapted lines (D14):** the cast are high-school students, so lines that described them sexually were rewritten as
    non-sexual comedy; the scenes, facts and choices stay. All rows are listed in `docs/adapted.md`.
  - Readings that no source or voice clip settles are guesses: the hero's default first name (Hyota), several staff names
    in the credits, and the place label for 霊安室 ("Mortuary").
  - Parts of three pictures are illegible in the original, so their English is ours: the newspaper headline (`EF026`), the
    brochure small print (`EF025`) and the love letter (`EF063`).
  - Signs in the scenery are redrawn too (D15, D16); lettering that never formed a character is left as it was.
  - The opening movie shows the song's lyrics in Japanese as part of its picture. Plan unless told otherwise (D19): the file
    stays as it is and the patch draws our English lines over them while it plays. A new encoding would put ~49 MB of the
    game's footage into the patch.
