# Save file layout (`BISLPS-02271`, verified from `SLPS_022.71`)

Verified against `SLPS_022.71` (`0x8007EE14` pack, `0x8007F3B4` unpack, `0x8007D878` save/checksum writer, `0x8007AA2C`
checksum routine = `0x8001C88C` XOR8 + `0x8001C914` SUM32) and a game-written `memcard1.mcd`.

## PS1 Memory Card container

- Standard 128 KB PS1 memory card (`.mcd`), 1 block (`8192` bytes, `0x2000`) named `BISLPS-02271`.
- Directory frame (`block_idx * 0x80`, 128 bytes): `state = 0x51`, `size = 8192`, `next = 0xFFFF`, `name = "BISLPS-02271"`,
  byte `+0x7F` = XOR of bytes `+0x00..+0x7E`.

## 8192-byte Save Block layout (`block_idx * 0x2000`)

| Offset | Size | Description |
|---|---:|---|
| `0x000` | `0x200` | PS1 save header (`SC`, Shift-JIS title `「君の気持ち、僕のこころ」セーブデータ`, icon palette + 16×16 4bpp icon) |
| `0x200` | `0x004` | Reserved / flags |
| `0x204` | `0x004` | `u32le last_saved_slot` (`0..2`) |
| `0x208` | `0x00C` | `3 × u32le slot_used[0..2]` (`1` = populated, `0` = empty) |
| `0x214` | `0x004` | `u32le clear_data_used` |
| `0x218` | `0x001` | `u8 xor8(blk[0x000..0x200])` |
| `0x219` | `0x003` | `3 × u8 xor8(slot[0..2])` |
| `0x21C` | `0x004` | `u32le sum32(blk[0x000..0x200])` |
| `0x220` | `0x00C` | `3 × u32le sum32(slot[0..2])` |
| `0x22C` | `0x468` | Clear/system slot (slot 3, used by Memories/Omoide) |
| `0x694` | `0x004` | `u8 xor8(blk[0x200..0x22C])` (padded to 4 bytes) |
| `0x698` | `0x004` | `u32le sum32(blk[0x200..0x22C])` |
| `0x69C` | `0x468` | Save Slot 0 (`Data 1`) |
| `0xB04` | `0x468` | Save Slot 1 (`Data 2`) |
| `0xF6C` | `0x468` | Save Slot 2 (`Data 3`) |

## Save Slot record (`0x468` = 1,128 bytes)

| Offset | Size | Global symbol | Description |
|---|---:|---|---|
| `0x000` | `0x004` | `g_endingcnt` | Ending clear count (`u32le`) |
| `0x004` | `0x004` | `g_loadflag` | Load state flag (`1` when saved in-game) |
| `0x008` | `0x004` | `g_endflag` | Ending flag |
| `0x00C` | `0x004` | `g_newgameflag` | New-game flag |
| `0x010` | `0x008` | `0x800DF114..1B` | `4 × u16le`: `month` (`9`), `day` (`1..30`), `wday` (`0=Sun..6=Sat`), `time_slot` (`0=Night 1=Morning 2=Lunch Break 3=After School 4=Evening 5=Noon`) |
| `0x022` | `0x010` | `g_scrname` | Current `.SPC` script name (ASCII, NUL-terminated, e.g. `_MAP_SYS`) |
| `0x032` | `0x010` | `g_firstname` | Protagonist given name (Shift-JIS, NUL-terminated) |
| `0x042` | `0x010` | `g_familyname` | Protagonist family name (Shift-JIS, NUL-terminated) |
| `0x054` | `0x004` | `g_grbmap` | Current map location ID (`u32le`) |
| `0x058` | `0x040` | `g_grbsys` | 16 × `u32le` system flags/settings |
| `0x098` | `0x0C0` | `g_grbvar` | 48 × `u32le` integer script variables (`[4]`=ending ID, `[0x2A]`=day, `[0x2B]`=time, `[0x2C]`=wday) |
| `0x158` | `0x040` | `g_grbbool` | 16 × `u32le` (512 story boolean flags, script var IDs `0x30..0x22F`) |
| `0x198` | `0x008` | `g_grbmeet` | 2 × `u32le` character-met flags (profile unlocks) |
| `0x1A0` | `0x080` | `g_grbscrpass` | 32 × `u32le` seen-script bitmask (scenario completion %) |
| `0x220` | `0x080` | `g_grbdic` | 32 × `u32le` dictionary entry unlock bitmask (`DIC.DAT`, 366 entries) |
| `0x2A0` | `0x020` | `g_grbschedule` | 8 × `u32le` schedule unlock bitmask (`SCHEDULE.DAT`) |
| `0x2C0` | `0x174` | `g_grbdiary` | 93 × `u32le` unlocked diary entry IDs (`DIARY.DAT`) |
| `0x434` | `0x020` | `g_grbclmemory` | 8 × `u32le` Memories CG gallery unlock bitmask |
| `0x454` | `0x004` | `g_grbending` | 1 × `u32le` unlocked endings bitmask |
| `0x458` | `0x010` | — | Zero padding to `0x468` |
