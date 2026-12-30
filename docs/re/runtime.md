# Running game: addresses the tour uses

All verified in the emulator (phase 8), by `tools/debug/walk.lua`, `menus.lua` or `pictures.lua`.

## Script VM and text
- VM context pointer `0x80119C58` (+0x30 code buffer, +0x44 pc, +0x84 sp); runner `0x800A979C`, about to run one
  instruction; current script name `0x80119C40`.
- Typing: speed `0x800DDDC6`, countdown `0x800DDDD2` (both 0 = whole box at once). Message buffer `0x800DEE7C`, position
  `0x800DDDCE`, done flag `0x800DF0FC`. `0x800DF104` is the pointer to `DUAL.DAT`, not a typing counter.
- `rand` handler `0x800AC7A8`; the store at `0x800AC7E8` decides the result (used to visit all 20 quiz towns' screens).
- `filterpri` sets the depth of a fade at `0x800E79AA`: 56 and more covers the text.
- `vram2texture` copies the picture on screen, text included, for the wipe that follows (`crtframe`). One branch has one
  copy and one wipe. A walker that plays branches in a row must skip the copy, or old text shows under new text.
- A choice stays on screen until `messclr`.

## Choice boxes
- `messselect` `0x800309A4`, `messselect2` `0x80030A18`; both build the box in `0x8002F504`. Rows were centred as
  (304 - 17 * cells) / 2, the prompt with 306. `0x8003008C` counted a row's cells and has no other caller;
  `patches.CHOICE` makes it return the width in pixels.

## Speaker icons
- `@F_x00` draws an icon and the script indents speech by one blank cell behind it. Narration between speeches in the same
  message is not indented. That is the only mark that tells them apart (41 messages mix both, `scenes.told`).
- `@P_nn` prints a string variable: the three answers of the first-aid test (`T0018004`, `TT018004`) take three rows.

## Tables
- Possession targets: `0x800B24C4`, 76 records of 16 bytes: day, time, place, person (0..7 = C A Y E T D K N, portraits
  `MVB00x`); halfword at +8 = on.
- Time slots: 0 Night, 1 Morning, 2 Lunch Break, 3 After School, 4 Evening, 5 Noon.
- Diary: day index counts from 1; `0x800BC528` holds two entry ids a day (u32 3..5 are 9/1); loader `0x80067E80`.
- Endings seen: word `0x800BEBDC`, 28 bits. A sound-test title is listed when its flag byte (+0x26) is 0, by a mask of
  endings (1), or with all 28 (2).

## Drawing
- Menu glyph `0x8004B628`; small font `0x80046968`; first two lines of the card load screen `0x80011B7C`, `0x80011BA0`.
- A sprite whose u + w is 256 wraps to 0 and draws noise: `patches.sprites` refuses it.
- The name entry draws four full-width underlines (`EXE_2038`) under each name. Half-width ones land higher and cut
  through the letters.
