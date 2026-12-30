# Fonts, text rendering, and `SYS.NFP` data tables

All formats verified from `SLPS_022.71` disassembly and full-file parsing of `SYS.NFP`.

## Main font: `FNT15X15.DAT` (verified: `0x800162B8`, `0x80016428`, `0x80016768`, `0x80017350`)

Loaded at boot (`0x800141C0`), after `OP.STR` (`0x80044AD0`), and in credits/ending (`0x800812A0`).
Total size: 211,204 bytes (104 sectors). 1bpp MSB-first bitmaps:

- **Header (16 bytes):** 4 × `u32le` section offsets (`0x10`, `0x104C`, `0x4DB4`, `0x1A92C`), stored at `$gp+0xA0..0xAC`:
  - **Section 0 (`0x10..0x104C`, 4,156 B):** 277 half-width `8×15` glyphs (15 B each; starts at ASCII `!` `0x21` -> `s0[0]`, `A` -> `s0[0x20]`).
    - *Engine quirk (`0x80016454..0x800164A4`):* `GetGlyphBitmap(code)` checks `0x20 <= code < 0x100` and indexes `s0 + code * 15` **without** subtracting `0x21`!
  - **Section 1 (`0x104C..0x4DB4`, 15,720 B):** 524 full-width `15×15` glyphs (30 B each; Shift-JIS `0x8140..0x84BE`).
  - **Section 2 (`0x4DB4..0x1A92C`, 88,952 B):** 2,965 JIS Level 1 kanji (`0x889F..0x9872`, 30 B each + 2 B pad).
  - **Section 3 (`0x1A92C..0x33904`, 102,360 B):** 3,412 JIS Level 2 kanji + NEC/custom symbols (`0x989F..0xEAFC`, 30 B each).
    - `0x8004B650`/`0x8004B7B4` remap circled digits `0x8740..0x874B` (①..⑫, `+0x6365`) and Roman numerals `0x8754..0x875D` (Ⅰ..Ⅹ, `+0x635D`) into Section 3.
- **Unused font:** `FNT11X11.DAT` (76 sectors, 154,404 B) has the exact same 4-section layout at `8×11` / `11×11`, and has **0 references** in `SLPS_022.71` or `SCR.NFP`.
- **Small sprite fonts in `DEBFONT.PAK`:** `DEBFONTT.TIM` (128×32, 8×8 ASCII) and `H8_FONT.TIM` (128×96, 8×8 kana) are uploaded at boot (`0x80014090`).

## Glyph upload & rendering paths (verified: ONLY 3 callers of `GetGlyphBitmap`!)

`GetGlyphBitmap` (`0x80016428`) is called by only two uploaders:
1. **`0x8004B78C(code, vx, vy)`** — expands 1bpp `15×15` -> 4bpp **outlined `17×17`** (`0x80017350`) and `LoadImage`s a `5×17` halfword rect (`20×17` px) to VRAM.
   - **Single caller (`0x8002EF5C` inside `0x8002EE60`):** dialogue & choice boxes!
   - Uses a 126-slot ring buffer in VRAM at `x = 0x380 + (slot % 12) * 5`, `y = 0x100 + (slot // 12) * 17`.
   - **Critical Phase-5 hook point (`0x8002EE8C..0x8002EEA0`):** currently rejects single-byte codes (`if (code & 0xFF00) == 0: code = 0x81A1` `■`)! Meanwhile the dialogue stepper (`0x8002E608..0x8002E63C`) ALREADY advances by 1 byte for single-byte chars, so enabling half-width/VWF English requires hooking `0x8002EE60` + sprite X-advance (plus choice centering at `0x8002F600`, which computes `(0x132 - 17 * chars) / 2 - 8`).
2. **`0x8004B628(code, vx, vy)`** — expands 1bpp `15×15` -> 4bpp **plain `16×15`** (`0x80016768`) and `LoadImage`s a `4×15` halfword rect to VRAM.
   - **Caller 1 (`0x80053EA0`):** electronic organizer / dictionary / diary / profile / schedule / sound test text.
   - **Caller 2 (`0x8005EF18`):** name entry & memory card screens.

## `SYS.NFP` `.DAT` text & table formats (verified)

| File | Size | Entries | Format & notes |
|---|---|---|---|
| `DIC.DAT` | 26 sec (52,708 B) | 366 | Fixed `0x90`-byte (144 B) records, terminated by `i32 -1` at `0xCDE0`: `i32 id`, `char img[9]` (e.g. `dic_0152\0`), `char text[131]` (NUL-terminated Shift-JIS, `　`-padded). Check `0x80053EC0` reader before resizing! |
| `DIARY.DAT` | 27 sec (54,624 B) | 450 | 450 × `u32le` pointers starting at +4. Text starts at `0x70C`. Entries 0–448 have 26-byte rows and two zero bytes at the end. Pointer 449 equals the header word `0xD546` and addresses a final blank 26-byte row. |
| `PROF.DAT` | 9 sec (16,896 B) | 66 | 66 × `u32le` offsets (`0x108..`), then 252-byte Shift-JIS fields with fullwidth spaces and **no NUL** (11 characters × 6 tabs 出会い/性格/趣味/特技/好きな場所/秘密, uses ① `0x8740`). |
| `SCHEDULE.DAT` | 1 sec (1,164 B) | 36 | Header `u32 data_off=8`, `u32 end_off=0x488`; 36 × 32-byte records: `u32 id`, `u8 day`, `u8 slot`, `char hero`, `u8 flag`, `char label[24]` (NUL-terminated Shift-JIS; currently 16 B + 8 zero bytes). |
| `STEST.DAT` | 3 sec (4,845 B) | 110 | `u32le count=110`; 110 × 44-byte records: `char id[9]`, `char title[29]` (NUL + space-padded; **60 Japanese**, 50 English), `6 B` flags/metadata. |
| `KANJI.DAT` | 8 sec (16,132 B) | 6 pages | Six 16-byte descriptors point to 60 pairs of u32 offset and row count, followed by two -1 words. Grids start at `0x248`, 13 double-byte characters per row. Needs English keyboard layout (uppercase + lowercase + digits + symbols). |
| `STAFF1.DAT` | 2 sec (3,100 B) | 29 routes | Ending-specific credits image sequence table (offsets -> lists of `ENDnnn` / `NAME_*` TIM names + timing). No Japanese text. |
| `STAFF2.DAT` | 1 sec (1,603 B) | ~88 entries | Scroll-rect layout table slicing `STAFF_01.TIM..STAFF_05.TIM` (in `STAFF.PAK`) into credit lines. No Japanese text; adjust if English credit line heights/widths change. |
| `MEMORY.DAT` | 1 sec (1,860 B) | 12 groups | Gallery CG/ending TIM filename lists (`A_02`, `END005`, ...). No Japanese text. |
| `DUAL.DAT` | 1 sec (294 B) | — | DualShock rumble patterns. No text. |
| `LSMD.DAT` | 3 sec (4,104 B) | 256 | Master list of all 256 `.SPC` script base names + flags (`16 B` each). No UI text. |
