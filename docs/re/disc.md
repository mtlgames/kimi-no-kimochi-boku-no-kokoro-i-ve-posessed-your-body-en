# Disc, archives, and compression

PS1, `SLPS-02271` (*Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!* / 『君の気持ち、僕のこころ』), Takara,
1999-09-14. Archives are signed `(c)NOBODY 1997-1998`.

## Prior work (verified: web search, 2026-12-30)

- No English, Chinese, Korean, or Spanish fan translation patches exist.
- No public extraction tools or disassemblies exist for this game or `NFP4.0` / `SCRP` / `PAK`.
- Official title logo includes the English subtitle *"I've possessed your body!"*. Character name readings were
  cross-checked against Japanese cast listings, `STAFF_01.TIM`, `A05_00_S.TIM`, `MVB00*.TIM`, and `EF028.TIM`
  (`E.Matsuoka`).

## Disc files (verified: dumpsxiso 2.30, `tools/unpack.py`)

| File | Bytes | Holds |
|---|---|---|
| `SLPS_022.71` | 710,656 | main PS-X executable (`SYSTEM.CNF`, stack `0x801FFF00`) |
| `SCR.NFP` | 2,867,200 | 256 `.SPC` scenario scripts |
| `SYS.NFP` | 9,424,896 | 227 entries: 10 `.PAK` (65 TIMs), 13 `.DAT`, 204 standalone `.TIM` |
| `SDC.NFP` | 659,456 | 27 `.TIM` (SD chibi character sprites) |
| `CHR.NFP` | 20,482,048 | 329 `.TIM` (character standing sprites & sepia flashbacks) |
| `BGT.NFP` | 88,266,752 | 567 `.TIM` (backgrounds, event CGs, 37 ending cards, title/loading/menu screens) |
| `MUS.NFP` | 11,390,976 | 75 `.VAB` + 73 `.SEQ` (BGM and SFX) |
| `VOICE/OP.STR` | 49,738,112 | 21,292 × 2336-byte Mode 2 sectors: opening vocal FMV (320×240, 15 fps, 2,127 frames, 141.8 s) |
| `VOICE/XA0000.STR`, `XA0003.STR`, `ZZONXAX2.STR` | 369 MB, 102 MB, 187 KB | XA voice streams |
| `XA0000.FAT`, `XA0003.FAT` | 124,928 / 4,096 | NFP4.0 directory-only indices (6,069 and 8 `.XA` entries; `u32be` sector + channel/length word) |
| `ZDUMMY.WAV` | 33,556,028 | Track 2 audio dummy |

## Identity build (verified with mkpsxiso 2.30)

`build.py` verifies both files against `rom.sha1`, then unpacks a clean tree beside its layout in a temporary
directory. The combined raw image has 303,248 sectors of 2,352 bytes. Track 2 starts at sector 288,831
(`INDEX 00 64:11:06` in the combined cue). Its first 150 sectors belong to the audio pregap. Splitting here
gives the original two-file layout, with `INDEX 01 00:02:00` relative to the second file.

| Output | Bytes | SHA-1 before edits |
|---|---:|---|
| `build/kimi_en.bin` | 679,330,512 | `d0c25faab9df690c89cd35f291bc964fcfc4eacc` |
| `build/kimi_en_track2.bin` | 33,908,784 | `28a06c34d53442f736fed283c086340d7c56321e` |

`python -X utf8 -m unittest tests.test_identity` compares both files byte for byte and checks the cue layout.
Keep this test on the unedited path when adding patch steps. The release delta targets Track 1 alone.

## NFP4.0 archive (verified: `tools/nfp.py` on all 6 `.NFP` archives)

- Sector 0 (`0x000..0x7FF`): magic `NFP4.0 (c)NOBODY1997-1998`, `u32le entry_count` at `0x20`, `u32le first_data_sector`
  at `0x24`.
- From sector 1 (`0x800`): 20-byte records: `char name[12]` (NUL-padded ASCII), `u32be start_sector`, `u32be sector_count`.
- All six `.NFP` archives have 0 gaps and end exactly at the file size. Entries are 2048-byte sector aligned with no byte
  length field (consumers use inner headers or trailing zeroes).

## `.PAK` archive and PackBits RLE (verified: disassembly of `0x8001979c`, `0x800435fc`, `0x80043ddc`; tested on all 65/65 TIMs in all 10 PAKs)

Used for the 10 `.PAK` files in `SYS.NFP` (`A01`, `A02`, `A03`, `A05`, `DEBFONT`, `MOVEMAP`, `NAME_SYS`, `SOUND`,
`STAFF`, `TITLE`):

- Header (16 bytes): `u32le count`, `u32le data_offset`, `0`, `0`.
- Directory (`0x10..data_offset`): `count` × 16-byte entries: `char name[12]` (NUL-padded), `u32le rel_offset` (relative
  to `data_offset`).
- Entry header at `data_offset + rel_offset` (16 bytes):
  - `+0x00`: `u32le decompressed_size`
  - `+0x04`: `u32le compressed_size` (`0` when uncompressed)
  - `+0x08`: `u32le compression_type` (`0` = raw `memcpy`, `2` = PackBits RLE via `0x80043ddc`)
  - `+0x0C`: `u32le reserved` (`0`)
- Payload starts at `+0x10`.
- **PackBits RLE (`0x80043ddc` decompressor; unused compressor at `0x80043a1c`)**:
  Read signed byte `ctrl`:
  - `ctrl < 0`: copy `-ctrl` literal bytes (`1..0x7E`).
  - `ctrl >= 0`: read one byte `b` and repeat it `ctrl` times (`1..0x7E`).
  Stop when `len(out) == decompressed_size`.
- Every single entry across all 10 `.PAK` files (65/65) decompresses to a valid PS1 `.TIM` (magic `0x00000010`). A single
  entry (`SOUND.PAK/A07_02.TIM`) uses `type = 0` (raw). Note: `_S.TIM` entries are 4bpp pixel sheets without an embedded
  CLUT; their palettes live in companion 16bpp `_C.TIM` entries uploaded into CLUT VRAM by the same PAK loop
  (`0x80019a2c..0x80019adc`).

## Boot flow (verified: `tools/routes/boot.txt` and `S_000000.SPC`)

1. `SLPS_022.71` loads `DUAL.DAT`, `MEMORY.DAT`, `DEBFONT.PAK`, `FNT15X15.DAT`, and starts `S_000000.SPC`.
2. `S_000000.SPC` calls `tsk_title` (title screen ~frame 1500; idle timeout 900 frames plays `TAKARA.TIM` then
   `\VOICE\OP.STR`).
3. New Game -> `S_000001.SPC` initializes default name `天童 憑太` -> `tsk_name` (name entry; START confirms) ->
   `S_000003.SPC` (checks secret staff/ending name codes) -> gameplay / `_MAP_SYS.SPC`.
