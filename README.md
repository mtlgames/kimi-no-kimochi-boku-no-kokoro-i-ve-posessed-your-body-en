# Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body! English translation

Unofficial English fan translation of **Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!** (PlayStation,
Takara, SLPS-02271): the source text and tools that build the patch.

The translation is in development. The current build reproduces the original Japanese disc.
You need your own dump of the game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

See [project status](docs/status.md) for completed work, next steps and known issues.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | Unit tests, including the disc comparison. The comparison requires the original dump. |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Rebuild the disc

Use Python 3.12+ and mkpsxiso 2.30. Place the mkpsxiso and dumpsxiso executables under
`tools/mkpsxiso/`. Copy the original cue sheet and both BIN files to `rom/` using the names in
[rom.sha1](rom.sha1). Run these commands from the repository root.

```sh
python -X utf8 tools/unpack.py
python -X utf8 build.py
python -X utf8 tools/check.py
```

Open `build/kimi_en.cue` in a PlayStation emulator. Keep both generated BIN files beside it.
The [identity test](tests/test_identity.py) independently rebuilds the disc and compares both tracks
byte for byte with the originals.

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is <publisher>'s and is included only so
the translation can be checked against it. <Game title> is (c) <publisher>; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
