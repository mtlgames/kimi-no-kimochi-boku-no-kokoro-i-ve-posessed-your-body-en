# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool, not started (phase 1, research and recon, passed 2026-12-30). No build yet.
- **Done:** phase 0 setup; phase 1 research and recon complete (`docs/re/README.md`, `disc.md`, `exe.md`, `scripts.md`,
  `text-and-fonts.md`, `graphics.md`; character glossary seeded in `glossary.md`). Verified: no prior patches/tools;
  NFP4.0 + PAK PackBits RLE (65/65 TIMs); EXE RAM/BSS/heap map, free-space candidates, BIOS `Krom2RawAdd` fallback-only,
  EXE Shift-JIS text; all 256/256 `.SPC` scripts walked (46-opcode VM, all relocatable offsets, 27,977 JP strings,
  `@V/@F/@P/@T/@D` and `▼`/`●` control codes); `FNT15X15.DAT` (unused `FNT11X11.DAT`) and all 11 `SYS.NFP` `.DAT`
  formats; full graphics-text survey of all 1,192 TIMs (101 in-scope redraws incl. 37 `END*.TIM` cards & 5 `STAFF*.TIM`
  rolls) and `VOICE/OP.STR`.
- **Next:** phase 2 debug tool — build cold-boot scene/menu/ending warps (`tools/debug/scenes.tsv` + Lua warp script)
  via `g_scrname` / script VM context (`0x80119C58`) + `LSMD.DAT` (256 `.SPC` scenes) + `STAFF1.DAT` endings + menus,
  add string viewer, verify free RAM candidates (`0x80043A1C..0x80043DDC`, `0x8011E000..0x8012DFFF`) with a write-watch,
  and pass `scene_states.py regen`.
- **Open bugs:** none.
- **Not checked:** keyboard input in the emulator's own window (needs a person at the machine).
- **Waiting on the user:** non-blocking note on `VOICE/OP.STR`: it is a 141.8 s vocal Japanese opening song (*Melody*)
  with Japanese lyrics baked into the video frames and no spoken dialogue; re-encoding it would carry ~49 MB of original
  footage in the patch (above `patchaudit.py`'s 16 MB limit). Default plan unless told otherwise: leave `OP.STR`
  unmodified (or add lightweight runtime subtitles over the STR player in Phase 5/6).
