# Executable (`SLPS_022.71`), memory map, and free space

All addresses verified from the PS-X EXE header and MIPS disassembly (`disasm.py`).

## PS-X EXE header (verified)

- File size: `0x0AD800` (710,656 bytes); `0x800`-byte header + `0x0AD000` body.
- Load address: `0x80010000..0x800BD000` (armips `.open "SLPS_022.71", 0x8000F800`).
- Entry PC: `0x800137F0`.
- `$gp`: `0x800BC3A8` (set at `0x80013870..0x80013874`).
- Stack (`$sp`): `0x80200000` (set at `0x8001383C`; header initial SP `0x801FFFF0`).
- No dynamic overlays: all game code is resident in `SLPS_022.71`.

## RAM layout (verified from `0x800137F0..0x80013904`)

| RAM range | Size | Purpose |
|---|---|---|
| `0x80010000..0x800BCE50` | 708,176 B | EXE `.text` + `.rodata` + `.data` (`0x80010000..0x800137EC` is `.rodata`/strings/tables; code starts at `0x800137F0`) |
| `0x800BCE50..0x8011DC60` | 396,816 B | BSS, zero-cleared by startup loop `0x800137F0..0x80013810` |
| `0x8011DC64..0x8012DFFF` | 66,460 B | PsyQ `InitHeap` (`A0:39` at `0x8001387C`) region — **no `malloc`/`free` (`A0:33`/`A0:34`) calls exist in the EXE** |
| `0x8012E000..0x801F7FFF` | 827,392 B | Game's custom heap (`InitHeap3` at `0x800A8BBC`, called from `0x800138FC`; alloc `0x800A8920`, free `0x800A8974`) |
| `0x801F8000..0x801FFFFF` | 32,768 B | Stack |

## Free-space candidates (verified with PCSX-Redux read/write watchpoints in Phase 2)

- **Inside `SLPS_022.71` (in-place, no loader needed):**
  - `0x80043A1C..0x80043DDC` (**960 bytes**, file `0x03421C..0x0345DC`): unused PackBits RLE compressor. **0 static callers**
    in the EXE, and **0 post-boot reads/writes** across dialogue, organizer, memories, and ending/credits runs.
    **Used:** `0x80043A1C` memory card title (64 B), `0x80043A5C` startup stub of the lyrics overlay (64 B).
  - **DO NOT USE** the EXE zero runs `0x800BA00D..0x800BB078` (9 live refs in `libgpu`/`libcd`) or `0x800BB388..0x800BB7A9` (40 live refs in `libsnd`).
- **In RAM (if hooks exceed 960 bytes):**
  - `0x8011E000..0x8012DFFF` (**64 KB**): sits between BSS end (`0x8011DC60`) and the game's custom heap (`0x8012E000`).
    Only touched by BIOS boot/EXE load (`frame < 600`) and `InitHeap` (`0x8001387C` at startup); **0 post-boot reads/writes**
    across dialogue, organizer, memories, and ending/credits watch runs. Safe for runtime scratch / string viewer / hook payloads.
    **Used in the English build:** the opening movie's lyrics overlay, code and bitmaps (`tools/lyrics.py`).

## BIOS font check (`Krom2RawAdd`, verified)

- `B0:51` (`Krom2RawAdd`) stub at `0x8008C718`, wrapped by PsyQ `Krom2RawAdd2` at `0x8008C008`.
- **Single caller in the entire EXE:** `0x80016728` inside `GetGlyphBitmap` (`0x80016428`), which only calls it with `0x81A1` (`■`) as a missing-glyph fallback.
- **Conclusion:** No hidden BIOS-font text path exists anywhere in the game.

## Text in `SLPS_022.71` (verified via `jp_left.py --sjis` and raw dump)

All Japanese strings live in `.rodata` (`0x80011814..0x800125BC`, file `0x002014..0x002DBC`), Shift-JIS, NUL-terminated:

1. **Name entry UI (`0x80011814..0x800118A0`):**
   - `0x80011814` (32 B): `ＯＫ？ＹＥＳＮＯよろしいですか？`
   - `0x80011838` (8 B): `＿＿＿＿`
   - `0x80011844` (40 B): `記号英数ひらがなカタカナ漢字１　漢字２　`
   - `0x80011870` (20 B): `名字を入力して下さい`
   - `0x80011888` (20 B): `名前を入力して下さい`
2. **Save slot prompt (`0x80011AEC..0x80011BC0`, 6 × 32-byte fixed slots, stride `0x24`):**
   - The first slot contains the right-aligned `は　い・いいえ` prompt (pointer at file `0xA356C`).
   - `セーブしなくてもよろしいですか？`, `メモリーカードスロットを選んで！`, `ここまでの内容をセーブします　　`, `選んで下さい　　　　　　　　　　`, `メモリーカードスロットを　　　　`.
3. **Memory card save header (`0x80012094`, 38 B):**
   - `「君の気持ち、僕のこころ」セーブデータ` (written into PS1 memory card block title; Shift-JIS required by PS1 BIOS card manager).
4. **Memory card UI messages (`0x8001211C..0x800125BC`, 33 × 32-byte fixed slots, stride `0x24`):**
   - Full set of save/load/format/error/confirmation messages (`正常にアクセスできません`, `正常にセーブされました`, `このデータに上書きしますか？`, `初期化しますか？　は　い・いいえ`, etc.).

## Debug tool leads for Phase 2 (verified)

- `tsk_debug` (`0x80032464`) is stubbed out in retail (prints `"__Tsk_Debug"` to debug channel and returns immediately); the title menu table at `0x800AECB0` still contains `NEW GAME`, `LOAD GAME`, `OMOIDE`, `CONFIG MODE`, `DEBUG MODE` strings, but `DEBUG MODE` calls the stubbed task.
- **Clean warp architecture:**
  - `LSMD.DAT` lists all 256 `.SPC` script names (`_MAP_SYS`, `A0002014`, ...).
  - Global script variables (`NVAR`/`SVAR`, registered via `0x800AD4CC` / `0x800AD5A0`): `g_scrname` (target `.SPC`), `g_firstname`, `g_familyname`, `g_loadflag`, `g_newgameflag`, `g_endingcnt`, `g_rettitle`, `g_endflag`, `g_grbvar`, `g_grbbool`, `g_grbmeet`, `g_grbscrpass`, `g_grbschedule`, `g_grbdiary`, `g_grbmemory`, `g_grbending`, `g_grbdic`, `g_grbsys`.
  - Secret name-entry cheats in `S_000003.SPC` jump directly to staff message scripts (`S_NOBORI`, `S_MAKINO`, etc.) and endings (`ＥＮＤ ０３`..`２０`, `staffroll`).
  - Phase 2 can warp to any of the 256 `.SPC` scenes, any ending/credits roll, and any menu screen by patching `g_scrname` / calling `exec` or via Lua memory writes on the script VM context (`0x80120000 - 0x63A8 = 0x80119C58`).
