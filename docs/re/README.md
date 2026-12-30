# Reverse-engineering notes

One file per subsystem (disc/compression, EXE/memory, script VM, fonts/text tables, graphics/media). Every finding is
marked with its verification status:

- **verified** - proven by disassembly, byte-exact roundtrip, full-archive walk, or emulator run.
- **guess** - inferred from byte patterns or names; must be verified before code depends on it.

Addresses are for the dump in `rom.sha1` (`SLPS-02271`, Japan, Takara, 1999-09-14).

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | prior work, disc files, NFP4.0 archives, PAK + RLE compression, XA FATs, boot | verified (65/65 PAK TIMs, 6/6 NFP archives) |
| [exe.md](exe.md) | `SLPS_022.71` header, RAM/BSS/heap map, free space, BIOS calls, EXE text, debug leads | verified from MIPS disassembly; free RAM candidates need Phase 2/5 watch tour |
| [scripts.md](scripts.md) | `SCRP` chunk format, 46-opcode VM, relocation rules, `@` and `▼`/`●` control codes | verified across all 256/256 `.SPC` files |
| [extraction.md](extraction.md) | script format, coverage, exclusions and insertion notes | byte-exact across 43,237 fields |
| [markers.md](markers.md) | English glyph encoding, marker builds, keyboard, per-window limits and tour | cold boots plus full script relocation checks |
| [text-and-fonts.md](text-and-fonts.md) | `FNT15X15.DAT`, `FNT11X11.DAT`, glyph renderers, all 11 `SYS.NFP` `.DAT` formats | verified from disassembly and full-file parse |
| [runtime.md](runtime.md) | addresses and engine behaviour the emulator tour relies on: VM, choices, icons, tables | verified in the emulator |
| [graphics.md](graphics.md) | complete graphics-text survey (1,192 TIMs across all NFPs/PAKs) and `VOICE/OP.STR` | verified by full decode and visual inspection |
