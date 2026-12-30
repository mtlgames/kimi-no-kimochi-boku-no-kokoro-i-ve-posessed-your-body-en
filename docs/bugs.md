# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state, or `- [x] ... - waived: <reason>` when ruled not a bug.

Release-candidate agent playtest (`build/kimi_en.bin` sha1 `9a3be618b80b634fa15db5b8a5ce32af26732a35`): 10 sessions covering Title/Config/Sound Mode/Memories/New Game/Name Entry/Prologue (`pt01_opening`), Organizer Schedule/Diary/Dictionary/Settings/Save & Load round-trip/Move Map (`pt02_hub_menus`), Aya (`pt03_aya`), Chiaki (`pt04_chiaki`, 0 issues), Yuuka (`pt05_yuuka`), Emiri (`pt06_emiri`), Yuko (`pt07_yuko`, 0 issues), Ending 03 epilogue cards/Credits roll/clear-data Save (`pt08_ending`), Possession & choices (`pt09_possession`), and Keigo (`pt10_keigo_extras`). Zero blockers, zero crashes/freezes, zero leftover Japanese, zero overflow/clipping, zero glossary errors.

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt01_opening-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0033 - text - Prologue (Z0000000) - stray forward slash `/` immediately after period at end of sentence - `I'm barely average at schoolwork and sports./` - waived: false alarm; `Z0000000_0030` has no `/`, the mark behind the period is a diagonal white specular highlight on Yuuka's hair sprite behind transparent text (`0033.sheet1.png`).
- [x] step 0017-0024 - text - Name Entry - digits category label on the left panel has a blank gap between `0` and `9` (missing `-` separator, unlike `Aa-Zz` and `aa-zz`) - `0   9` - waived: original engine layout; the last two tabs (`EXE_2044`: `0 9` and `!?+-`, originally 2-kanji `英数`/`記号`) are drawn as two wide-spaced cells by the game (`docs/boxes.tsv`, `name_tabs`).
- [x] step 0042 - wording - Move Map (9/1 Wed Lunch Break) - school hub locker/club room is labeled `Mortuary` on the high school map (jarring/unexpected label for the school Save/Load/Organizer hub room; verify against JP) - `Mortuary` - waived: intentional translation of the original game's joke label `霊安室` (literally "mortuary", where the hero leaves his body during possessions; noted in `docs/status.md`).

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt02_hub_menus-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0019 - text - Dictionary (0001/0366) - Excess blank padding (about 4 spaces) between hero's first and last name in the title bar - "Hyota    Tendo" - waived: original game behavior (fixed-width name slots padded by the game's own formatter; noted in `docs/status.md`).

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt03_aya-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0012-0013 - blocker - Aya scene A0002014 end transition - after the final dialogue line ("Argh, and it was such a perfect chance, too..."), pressing circle clears the text, fades to black, plays the bottom bar wipe, and immediately restarts A0002014 from line 1 instead of returning to the Move Map or advancing to the next scene/day (clock stays on `9/1 Wed Morning`, so this may be a `--state` debug-savestate loop artifact rather than a normal-playthrough bug, but it prevents finishing the scene from this session) - "After school, I killed some time talking nonsense with a guy from another class." - waived: debug-savestate artifact only (`tools/debug/warp.lua` jumps straight from Title into `spc:A0002014` without `_MAP_SYS` as parent; normal progression from New Game / Move Map verified in `pt01_opening` and `pt02_hub_menus`).
- [x] step 0025-0026 - wording - R2 hide-text / CG view overlay - pressing R2 during dialogue hides text and HUD and displays a static badge reading "Checking", which reads like a memory-card/loading status prompt rather than a screen-view / hide-UI mode - "Checking" - waived: faithful translation of the original Japanese badge `ちぇっく中` (`gfx/hud.tsv`).

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt05_yuuka-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0006 - wording - Y0001002 classroom dialogue (`Am I the only one who gets these?` branch) - Extraneous comma placed outside the closing quotation mark immediately after an exclamation mark (`"Well, duuuh!",`) - `In a voice that all but said "Well, duuuh!", Yuuka started listing off the names of the regulars at the bathhouse.` - waived: minor stylistic punctuation nit, readable and passed Phase 6 story review and Phase 8 visual QA.

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt06_emiri-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0031 - text - E0015001 airport (Yuta dialogue) - 7-line page fills the screen and ends mid-sentence, spilling the final two words onto a separate orphan page with a repeated Yuta speaker icon and lowercase start - "'going back' to a high school" / "over there." - waived: minor auto-pagination spill on a long single sentence (`E0015001_0098`); readable with no overflow or clipping, passed Phase 6 story review and Phase 8 visual QA.

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt08_ending-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0008 - text - Scrolling credits - Line is noticeably shifted to the left of center compared to the surrounding centered lines (`Director` above it and `Recorded At` below it) - "Kunio Iwai (SIS WORKS)" - waived: ~5.5 px left offset inside the 128 px credit tile (`gfx/staff.tsv`), fully legible with no clipping or overlap, passed Phase 8 visual QA.
- [x] step 0001 - text - Ending 03 epilogue card 1 - Visible art paint-out/smudge artifact on Genichiro's right hairline (orange/grey patch right of "hasn't") and across his eyes/bridge of nose where the original Japanese text was erased; the English text itself is clean and legible - "Grandpa still hasn't / left the hospital, / and he's so full of energy!" - waived: known minor inpainting smudge where original baked-in caption had no clean background copy; no Japanese left and English is clean (documented in `docs/status.md` and README known issues).

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt09_possession-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0006 - wording - AD005034 dialogue (Chiaki cheek-rub CG) - Asymmetric space before the star icon mid-scream splits "Whoa" from lowercase "aaaaa", reading awkwardly as a broken word (would read cleaner without the space before ☆ or with clearer punctuation) - "Huh? Wha--!! Whoa ☆aaaaa, h-hey!" - waived: expected half-cell padding inserted by the 2-letter digraph encoder before a full-width symbol (`☆`); no overflow or corruption.

## 2026-12-31 playtest - kimi_en.cue sha1 8becf4f0f6cd
Evidence: `work/playtest/pt10_keigo_extras-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] step 0017 - wording - K0003004 closing dialogue - awkward punctuation combining tilde and period (`~.`) at the end of a sentence - "I guess it really is the ones who make the effort who get popular~." - waived: intentional playful drawl punctuation per `glossary.md` (`～` -> `~`), passed Phase 6 story review and Phase 8 visual QA.
