# Scenario scripts (`SCR.NFP` / `.SPC` bytecode)

All 256 `.SPC` files in `SCR.NFP` are uncompressed `SCRP` bytecode modules. Every byte of all 256 files was walked and
verified with 0 unknown opcodes, 0 bad jump/call targets, 0 bad string `LEA` targets, and 0 bad relocations.

## `SCRP` container format (verified: `0x800371D0..0x80037498` and 256/256 walk)

- Header (8 bytes): magic `SCRP` (`4B`), `u32le total_size` (size from offset 4 through the end of the last chunk before
  `TERM`; `TERM` begins at `total_size + 4`).
- Sequence of chunks: `char tag[4]`, `u32le chunk_len` (except `TERM` which has no length):
  1. `CODE` (256 files): `chunk_len` bytes = 6-byte sub-header + bytecode stream:
     - `+0x00`: `u16le stack_size` (typically `0x0400`)
     - `+0x02`: `u16le local_nvar_count`
     - `+0x04`: `u16le local_svar_count`
     - `+0x06..chunk_len`: bytecode (padded with `0..3` `0x00` bytes after `0x8F` `HALT` to 4-byte alignment).
     - All VM offsets (`pc`, jumps, `LEA`, relocations) are 0-based relative to byte `+0x06` (`code_buf`).
  2. `NVAR` (6 files), `SVAR` (5 files), `FUNC` (256 files): relocation tables.
     - **Important quirk verified in `0x800367C8`/`0x80036930`/`0x80036A98`:** the loader ignores `chunk_len` for these
       three tags and reads entries until an empty name (`0x00`)! In the original files only `NVAR`'s `chunk_len`
       includes the 8-byte header. `SVAR`, `CODE` and `FUNC` exclude it.
     - Each entry: `char sym_name[]\0`, followed by `u32le code_offset` values terminated by `0x00000000`. Terminated by
       a final `0x00` byte.
     - At load time: `NVAR`/`SVAR` patch a 2-byte variable ID (`u16le`) at `code_buf[offset..offset+1]` (operand of
       opcode `0x70`/`0x71`); `FUNC` patches a 4-byte C function pointer (`u32le`) at `code_buf[offset..offset+3]`
       (operand of opcode `0x80`).
  3. `TERM` (256 files): 4-byte end marker, followed by `0x00` padding to the 2048-byte sector boundary.

## Bytecode ISA (verified: dispatch table at `0x800BBF20`, 46 active opcodes)

Helper fetchers: `u8` (`0x800A9B00`), `u16le` (`0x800A9B84`), `u32le` (`0x800A9C00`). Opcodes marked **RELOC** carry
`u32le` code offsets into `code_buf` that MUST be remapped whenever inline strings change length:

| Opcode | Handler | Operands | Meaning |
|---|---|---|---|
| `0x10` | `0x800A9F10` | `u16 len`, `byte[len]` | **Inline string/data block**: `pc += len` (always NUL-terminated string) |
| `0x11` | `0x800A9F78` | `u32 target` (**RELOC**) | Unconditional `JMP` |
| `0x12` | `0x800A9FCC` | `u8 reg`, `u32 target` (**RELOC**) | `JZ`: if `*reg == 0`, `pc = target` |
| `0x13` | `0x800AA054` | `u32 target` (**RELOC**) | `CALL`: push `pc`, `pc = target` |
| `0x14` | `0x800AA0C0` | none | `RET`: `pc = pop()` |
| `0x15` | `0x800AA114` | `u8 reg`, `u8 count`, `(u32 val, u32 target)*count` (**RELOC**) | `SWITCH`: jump to matching case target |
| `0x20` | `0x800AA1FC` | `u8 dst`, `u8 src` | `MOV reg, reg` |
| `0x21` | `0x800AA280` | `u8 dst`, `u32 imm` | `MOVI reg, imm` |
| `0x22` | `0x800AA2EC` | `u8 dst`, `u32 off` (**RELOC**) | **`LEA reg, code_buf + off`** (loads pointer to inline string in `0x10`) |
| `0x28` | `0x800AA36C` | `u8 reg` | `PUSH reg` |
| `0x29` | `0x800AA3D0` | `u32 imm` | `PUSHI imm` |
| `0x2A` | `0x800AA41C` | `u8 reg` | `POP reg` |
| `0x30`..`0x39` | `0x800AA480`..`0x800AAA34` | even: `u8, u8`; odd: `u8, u32` | Arithmetic (`ADD`, `SUB`, `MUL`, `DIV`, `MOD`, reg/imm pairs) |
| `0x3A`..`0x3C` | `0x800AAAF8`..`0x800AABD0` | `u8` | Unary arithmetic (`INC`, `DEC`, `NEG`) |
| `0x40`..`0x46` | `0x800AAC3C`..`0x800AAF54` | `40/42/44`: `u8,u8`; `41/43/45`: `u8,u32`; `46`: `u8` | Bitwise (`AND`, `OR`, `XOR`, `NOT`) |
| `0x50`..`0x54` | `0x800AAFC0`..`0x800AB250` | `50/52`: `u8,u8`; `51/53`: `u8,u32`; `54`: `u8` | Shifts / test |
| `0x58`..`0x5D` | `0x800AB2C0`..`0x800AB4E8` | `u8` | Comparison flag ops (`EQ/NE/LT/LE/GT/GE`) |
| `0x60` | `0x800AB554` | `u8 id`, `u32 target` (**RELOC**) | `SETINT`: register interrupt handler |
| `0x61`..`0x64` | `0x800AB5C8`..`0x800AB77C` | `61`: `u8`; `62..64`: none | `INT`, `IRET`, `CLI`, `STI` |
| `0x70` | `0x800AB7CC` | `u16 id`, `u8 reg` | Global numeric var (`NVAR` patches `u16`) |
| `0x71` | `0x800AB864` | `u16 id`, `u8 reg` | Global string var (`SVAR` patches `u16`) |
| `0x72`..`0x73` | `0x800AB8FC`..`0x800AB99C` | `u8 id`, `u8 reg` | Local numeric / string var |
| `0x78` | `0x800ABA3C` | `u8 dst`, `u8 src` | `STRCAT` (heap-allocated string concat) |
| `0x79` | `0x800ABBDC` | `u8 reg` | `STRFREE` |
| `0x80` | `0x800ABC70` | `u32 func_ptr` | `SYSCALL` (`FUNC` patches `u32`; args popped from VM stack) |
| `0x8F` | `0x800ABDD0` | none | `HALT` (end of script) |

Because every code offset (`0x11`, `0x12`, `0x13`, `0x15`, `0x22`, `0x60`) and every `NVAR`/`SVAR`/`FUNC` entry is
explicitly known, `.SPC` strings can be resized freely when re-emitting the bytecode (only keeping total `CODE + stack`
within the custom heap budget).

## Script string census (verified across all 256 `.SPC` files)

- **42,059** total `0x10` inline string literals: **27,977** contain Shift-JIS (`>= 0x80`), **14,082** are ASCII.
- **Consumer breakdown (Japanese strings):**
  - `message`: 27,409 directly pushed non-ASCII literals, including waits and blank lines
  - `messselect` (`0x800309A4`): 380 choice options
  - `messselect2` (`0x80030A18`): 52 choice options (2nd choice layout)
  - `fukidashi` (`0x800339D0`): 9 speech-bubble lines
  - Expressions and assignments contain 83 non-ASCII literals. These include 4 default protagonist names
    (`天童`, `憑太` in both `S_000001.SPC` and `S_000003.SPC`), 70 quiz fragments, 6 counter digits and 3 waits.
  - `strcmp` (`S_000003.SPC`): 44 secret name-entry cheat strings (staff names, `セカンド エイジ`, `ＥＮＤ ０３..２０`)
- **ASCII `message` arguments (10,498):** 5,299 voice cues, 5,165 face tags and 34 dictionary unlock pairs.
- See [extraction.md](extraction.md) for the complete walk, including code after HALT.
- **Control bytes `< 0x20`:** 0 occurrences inside `.SPC` strings.

## Dialogue control codes (verified from `0x8002E500..0x8002EB20`)

| Code | Length | Handler | Meaning |
|---|---|---|---|
| `0x00` | 1 B | `0x8002E524` | End of `message` string; advances line index and marks message done |
| `0x0A` (`\n`) | 1 B | `0x8002E580` | Line break |
| `▼` (`0x81A5`) | 2 B | `0x8002E66C` | Page-wait / press circle to continue |
| `●` (`0x819C`) | 2 B | `0x8002E66C` | End-of-block wait |
| `　` (`0x8140`) | 2 B | `0x8002E684` | Fullwidth space (prints with 0-frame delay) |
| `@V<t>_<name>` / `@v` | 12 B | `0x8002E7F4` | Play XA voice clip from `XA0000.FAT`; `<t>` in `K/B/H/M/S` selects voice channel |
| `@F_<id>` / `@f_<id>` | 6 B | `0x8002E92C` | Set speaker portrait/face icon (e.g. `@F_M00`, `@f_Y00`) via `0x8002FF98` |
| `@P_<d>` / `@p_<d>` | 5 B | `0x8002E9B8` | Set text palette/color (decimal) |
| `@T_<hhhh>` / `@t` | 7 B | `0x8002E9F0` | Set typing speed/timer (hex) |
| `@D_<nnnn>` / `@d` | 7 B | `0x8002EA38` | **Dictionary keyword highlight & unlock**: `@D_FFFF` resets color to 0; decimal `nnnn` highlights in color 2 (if newly seen) and unlocks entry `nnnn` in `DIC.DAT` (`0x80053CF0`). Must wrap translated keyword! |
