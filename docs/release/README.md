# Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body! — English Translation v{VERSION}

Unofficial English fan translation patch for **Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!**
(PlayStation, Takara, SLPS-02271).

This archive contains only an xdelta3 patch and this README. You need your own dump of the Japanese PlayStation disc.
Do not share pre-patched disc images.

## Translation status

| Area | Status | Notes |
|---|---|---|
| Dialogue & scenario scripts | Translated (100%) | All 256 scenario modules (12,633 script & system rows) |
| Menus, Organizer, Dictionary, Diary, Profiles | Translated (100%) | Schedule, Diary, 366 Dictionary entries, Profiles, Settings, Sound Mode, Save/Load UI, and PlayStation BIOS save-card title |
| Name entry | Translated (100%) | Full uppercase/lowercase Latin letters, 2-letter digraphs, digits, and symbols |
| Graphics, maps, signs & ending cards | Translated (100%) | All 173 surveyed images redrawn in English (menus, Move Map, props, signs, 37 ending cards, credits); the Japanese bubble title logo and one red seal stamp are kept intentionally |
| Opening movie lyrics & credits | Translated (100%) | 11 timed English lyric lines drawn live over the opening FMV; full cast and staff credits in English |

## Disc verification

The patch targets **Track 1** only. Track 2 (audio) is unchanged.

- **Original Track 1 (`Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan) (Track 1).bin`):**
  {BASE}
  MD5: `3d7ae83df14be37031266bc0d829f81a`
- **Original Track 2 (`Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan) (Track 2).bin`, unchanged):**
  33,908,784 bytes, CRC32 `857EDDA8`, MD5 `369ff3006396bbca8d9a1fb9cc125af9`, SHA-1 `28a06c34d53442f736fed283c086340d7c56321e`
- **Patched Track 1 (`kimi_en.bin`):**
  {PATCHED}

## How to patch and play

1. Patch your clean Redump **Track 1** `.bin` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or `xdelta3`:
   ```
   xdelta3 -d -s "Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan) (Track 1).bin" KimiNoKimochi_EN_v{VERSION}.xdelta kimi_en.bin
   ```
2. Copy your original Track 2 `.bin` beside `kimi_en.bin` as `kimi_en_track2.bin` and create `kimi_en.cue`:
   ```
   FILE "kimi_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   FILE "kimi_en_track2.bin" BINARY
     TRACK 02 AUDIO
       INDEX 00 00:00:00
       INDEX 01 00:02:00
   ```
3. **Cold-boot the patched disc.** Do not load savestates created on the original Japanese disc (in-game memory card saves remain compatible, though a protagonist name saved in Japanese will stay Japanese).
4. **Controls:** Japanese PlayStation layout — **Circle** confirms/advances, **Cross** cancels/backs out, **R1** opens highlighted Dictionary links, **R2** hides text, **Start** opens Organizer (and confirms Name Entry), **Select** opens Settings.
5. **Tested in:** PCSX-Redux (QA fork `qa-3`) with Japanese PlayStation BIOS (`SCPH-5500`).

## Known issues and notes

- **Adapted lines:** Because the cast are high-school students, lines describing them sexually were rewritten as non-sexual comedy while keeping every scene, plot beat, and choice intact.
- **Opening movie lyrics:** English subtitles are drawn over the original opening video at runtime so the patch carries no original video footage.
- **Kept Japanese elements:** The Japanese bubble title logo (title screen, behind the clock, Sound Mode, Dictionary background) and the red seal stamp on the Kazusa picture are kept intentionally.
- **Original English & engine quirks:** Original English labels (`UNDER LINE`, `Felix studio des.1998`, `KARATE TEAM PRACTISE`, `Forget-me-not`, `E.Matuoka`, `TTI`), the wide gap in Dictionary entry 1 (`Hyota    Tendo`), and the wide-spaced two-cell Name Entry tabs (`0   9`, `!?  +-`) reflect the original game.
- **Ending card touch-ups:** A few ending cards have minor soft background touch-ups where baked-in Japanese captions had no clean artwork source; no Japanese lettering remains.

## Credits & licence

- **Tools and English translation:** MIT licence.
- **Fonts:** Custom 15x15 Latin digraph font (MIT) and SIL Open Font License 1.1 fonts (Ark Pixel, Micro 5, Jersey 10, Barlow Condensed, Fredoka, Itim, Cormorant Garamond, Bangers, Caveat, Patrick Hand, Mansalva).
- **Copyright:** *Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!* is (c) Takara Co., Ltd. 1999. This project is unofficial and not affiliated with Takara. Do not distribute pre-patched disc images.

Made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google). Bug reports and corrections are welcome on the project's GitHub repository.
