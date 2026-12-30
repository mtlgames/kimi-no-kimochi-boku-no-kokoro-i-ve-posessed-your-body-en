# Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body! English translation

Unofficial English fan translation of **Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!** (PlayStation,
Takara, SLPS-02271): the source text, redrawn graphics, and tools that build the patch.

You need your own dump of the Japanese PlayStation disc. Do not share pre-patched disc images.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a memory
card save or savestate helps most.

## Translation status

| Area | Status | Notes |
|---|---|---|
| Dialogue & scenario scripts | Translated (100%) | All 256 `.SPC` scenario modules (12,633 total script & system rows); 12,621 shown on screen in QA tours, 12 unreachable/default rows documented in `docs/text_unshown.tsv` |
| Menus, Organizer, Dictionary, Diary, Profiles | Translated (100%) | Schedule, Diary, 366 Dictionary entries, Profiles, Config, Sound Mode, Save/Load UI, and PlayStation BIOS save-card title |
| Name entry | Translated (100%) | Full uppercase/lowercase Latin letters, 2-letter digraphs, digits, and symbols |
| Graphics, maps, signs & ending cards | Translated (100%) | All 173 surveyed images redrawn in English (menus, Move Map, props, scenery signs, 37 ending cards, credits); the Japanese bubble title logo and one red seal stamp (`KAZUSA.TIM`) are kept intentionally |
| Opening movie lyrics & credits | Translated (100%) | 11 timed English lyric lines rendered live over the opening FMV; full cast and staff credits in English |

See [project status](docs/status.md) for verification details and build history.

## Base disc

The xdelta3 patch targets **Track 1** only. Track 2 (audio) is unchanged.

- **Title:** `Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan)` (Redump, `SLPS-02271`)
- **Track 1 (`Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan) (Track 1).bin`):**
  - Size: `679,330,512` bytes
  - CRC32: `39D1C932`
  - MD5: `3d7ae83df14be37031266bc0d829f81a`
  - SHA-1: `d0c25faab9df690c89cd35f291bc964fcfc4eacc`
- **Track 2 (`Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan) (Track 2).bin`, unchanged):**
  - Size: `33,908,784` bytes
  - CRC32: `857EDDA8`
  - MD5: `369ff3006396bbca8d9a1fb9cc125af9`
  - SHA-1: `28a06c34d53442f736fed283c086340d7c56321e`

## Patching and playing

1. Apply the `.xdelta` patch from the release archive to **Track 1** using [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or `xdelta3`:
   ```sh
   xdelta3 -d -s "Kimi no Kimochi, Boku no Kokoro - I've Posessed Your Body! (Japan) (Track 1).bin" KimiNoKimochi_EN_v1.0.xdelta kimi_en.bin
   ```
2. Copy your original Track 2 `.bin` beside `kimi_en.bin` as `kimi_en_track2.bin` and create `kimi_en.cue`:
   ```cue
   FILE "kimi_en.bin" BINARY
     TRACK 01 MODE2/2352
       INDEX 01 00:00:00
   FILE "kimi_en_track2.bin" BINARY
     TRACK 02 AUDIO
       INDEX 00 00:00:00
       INDEX 01 00:02:00
   ```
3. **Always cold-boot the patched disc.** Do not load savestates created on the original Japanese disc (in-game memory card saves remain compatible, though a protagonist name saved in Japanese will stay Japanese).
4. **Controls:** Japanese PlayStation layout — **Circle** confirms and advances dialogue, **Cross** cancels/backs out, **R1** opens highlighted Dictionary links, **R2** hides text, **Start** opens the Organizer (and confirms Name Entry), **Select** opens Settings.
5. **Tested in:** PCSX-Redux (QA fork `qa-3`) with a Japanese PlayStation BIOS (`SCPH-5500`).

## Known issues and notes

- **Adapted lines:** Because the cast are high-school students, lines describing them sexually were rewritten as non-sexual comedy while keeping every scene, plot beat, and choice intact (full list in [docs/adapted.md](docs/adapted.md)).
- **Opening movie lyrics:** The Japanese lyrics are baked into the original video frames; English subtitles are drawn over them at runtime so the patch stays small and carries no original video footage.
- **Kept Japanese elements:** The Japanese bubble title logo (title screen, behind the clock, Sound Mode, Dictionary background) and the red seal stamp in `KAZUSA.TIM` are kept intentionally.
- **Original English & engine quirks:** Original English artwork/soundtrack/settings labels (`UNDER LINE`, `Felix studio des.1998`, `KARATE TEAM PRACTISE`, `Forget-me-not`, `E.Matuoka`, `TTI`), the wide gap in Dictionary entry 1 (`Hyota    Tendo`), and the wide-spaced two-cell Name Entry tabs (`0   9`, `!?  +-`) reflect the original game's layout.
- **Ending card touch-ups:** A few ending cards (`END004`, `END023`, `END026`, `END030`, `END037`) have minor soft background touch-ups where baked-in Japanese captions had no clean artwork source; no Japanese lettering remains.
- **Unvoiced readings & tiny print:** Unvoiced names without an official reading (default first name `Hyota`, several credits staff names, and the joke school-hub label `Mortuary` for `霊安室`) and illegible small print on three props (`EF025`, `EF026`, `EF063`) were translated from context.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/`, `fonts/` | Redrawn graphics specifications, sprite tables, movie lyric timings, and open-licensed fonts (`docs/fonts.md`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics, verify, QA tour, release. |
| `tests/` | Unit tests, including the byte-identical disc comparison (`tests/test_identity.py`). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and phase gates. |
| `docs/screenshots/` | Project page screenshots from the English build. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |

## Rebuild the disc

Use Python 3.12+, mkpsxiso 2.30, armips 0.11.0, and xdelta3 3.1.0. Copy the original cue sheet and both BIN files to
`rom/` using the names in [rom.sha1](rom.sha1). Run from the repository root:

```sh
python -X utf8 tools/unpack.py
python -X utf8 build.py
python -X utf8 tools/check.py
```

Open `build/kimi_en.cue` in a PlayStation emulator. Keep both generated BIN files beside it.
The [identity test](tests/test_identity.py) independently rebuilds the Japanese disc (`build.py --japanese`) and compares
both tracks byte for byte with the originals.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & licence

- **Tools and English translation:** MIT licence.
- **Fonts:** Custom 15x15 Latin digraph font (`tools/latin.py`, MIT) plus SIL Open Font License 1.1 fonts listed in [docs/fonts.md](docs/fonts.md).
- **Copyright:** The original Japanese text in `script/` is Takara's and is included only so the translation can be checked against it. *Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!* is (c) Takara Co., Ltd. 1999; this project is unofficial and not affiliated with Takara. Do not share pre-patched ROMs or disc images.

The translation was made with extensive AI assistance (Claude by Anthropic, Codex by OpenAI, Gemini by Google). Corrections are very welcome.
