# Disc and archives

First look, done during setup (2026-12-30). PS1, SLPS-02271, Takara; the archives are signed "(c)NOBODY 1997-1998".

## Files (verified: dumpsxiso 2.30, `tools/unpack.py`)

| File | Bytes | Holds |
|---|---|---|
| `SLPS_022.71` | 710,656 | the executable (named by `SYSTEM.CNF`, stack 801FFF00) |
| `SCR.NFP` | 2,867,200 | 256 `.SPC` scenario scripts |
| `SYS.NFP` | 9,424,896 | 227: 10 `.PAK`, 13 `.DAT`, 204 `.TIM` (mostly `DIC_nnnn.TIM`) |
| `SDC.NFP` | 659,456 | 27 `.TIM` |
| `CHR.NFP` | 20,482,048 | 329 `.TIM` (characters, by the name) |
| `BGT.NFP` | 88,266,752 | 567 `.TIM` (backgrounds and event art, by the name) |
| `MUS.NFP` | 11,390,976 | 75 `.VAB` + 73 `.SEQ` |
| `VOICE/OP.STR` | 49,738,112 | opening movie, by the name |
| `VOICE/XA0000.STR`, `XA0003.STR`, `ZZONXAX2.STR` | 369 MB, 102 MB, 187 KB | voices (XA), by the name |
| `XA0000.FAT`, `XA0003.FAT` | 124,928 / 4,096 | NFP4.0 directories without data, presumably for the XA files |
| `ZDUMMY.WAV` | 33,556,028 | track 2 padding, by the name |

## NFP4.0 archive (verified: `tools/nfp.py`; all six archives walk with 0 gaps and end exactly at the file's end)

Sector 0: magic `NFP4.0 (c)NOBODY1997-1998`, u32le entry count at 0x20, u32le first data sector at 0x24.
From sector 1: 20-byte entries, name[12], u32**be** start sector, u32**be** sector count. Entries are sector-aligned and
hold no byte length. Not verified for the two `.FAT` files (their 0x24/0x28 fields differ in use).

## SPC script (chunk walk verified on the 250 of 256 files without `NVAR`; meaning of the fields is a guess)

`SCRP`, u32le size, then chunks: tag[4], u32le length, payload. Not compressed.
- `CODE`: stack bytecode with inline zero-terminated Shift-JIS/ASCII strings. Guess from the first bytes of A0002014:
  0x10 = push string (u16 length including the zero, bytes), 0x29 = push u32, 0x22 = call.
- `FUNC`: name\0, then u32le offsets ending in 0: the engine functions the script calls (`bgload`, `chrload`,
  `souplay`, `dwinput`, ...) and, by the look of it, every CODE offset that refers to each one. Text length changes
  would have to move these offsets.
- `SVAR` (2 files): not studied. `NVAR` (6 files): its length field does not fit the plain chunk walk.

## SYS.NFP leads (guesses from names and first bytes)

- `FNT11X11.DAT`, `FNT15X15.DAT`: fonts, 4-word header of section offsets. `KANJI.DAT`: next to them. `DEBFONT.PAK`: a
  debug font, so a leftover debug menu is worth looking for.
- `DIC.DAT` + `DIC_nnnn.TIM`: a dictionary/encyclopedia. `DIARY.DAT`, `PROF.DAT`, `SCHEDULE.DAT`, `MEMORY.DAT`: diary,
  profiles, schedule, memory-card screens. `STAFF*.DAT/PAK`: credits. `NAME_SYS.PAK`: name entry. `STEST.DAT`: sound test.
- `LSMD.DAT`: starts `_MAP_SYS`, `A00...`: may be the scene list (useful for the warp).

## Boot (verified, `tools/routes/boot.txt`)

Loading picture, title (frame ~1500), circle -> name entry with the default name 天童 憑太; pages: hiragana, katakana,
kanji 1, kanji 2, letters and digits, symbols; START = next. Left alone, the title goes to the TAKARA logo and the movie.
