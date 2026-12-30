# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate, not started (phase 5 passed 2026-12-30).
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
- **Next:** phase 6 — set up batches, control and fit lint against the measured budgets, glossary, independent
  reviews and story pass. Redraw the graphics survey in parallel. Keep engine fields coordinated with
  translation (names, secret staff keys, tab labels, debug digits, BIOS title). For final insertion, handle
  the family-first name UI and verify each secret and dynamic expression. The tour samples layouts, not all
  script branches. Japanese artwork is expected here.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the machine).
- **Waiting on the user:** non-blocking note on `VOICE/OP.STR`: it is a 141.8 s vocal Japanese opening song (*Melody*)
  with Japanese lyrics baked into the video frames and no spoken dialogue; re-encoding it would carry ~49 MB of original
  footage in the patch (above `patchaudit.py`'s 16 MB limit). Default plan unless told otherwise: leave `OP.STR`
  unmodified (or add lightweight runtime subtitles over the STR player in Phase 5/6).
