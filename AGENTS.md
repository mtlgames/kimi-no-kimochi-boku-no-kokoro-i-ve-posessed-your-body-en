# Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body! (PS1, SLPS-02271) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `<skill>/SKILL.md`; `python tools/skill.py` prints the skill's directory, `python tools/skill.py emu.py ...` runs one of its scripts). Read it before ROM, text or QA work.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`          -> build/kimi_en.cue + kimi_en.bin (data) + kimi_en_track2.bin (audio). Checks `rom.sha1` first. English; `--japanese` repacks with no edits.
- Markers: `python -X utf8 tools/marker_gate.py` builds with `--marker`, cold-boots and tests every layout in `docs/boxes.tsv`.
- Check:    `python -X utf8 tools/check.py`    (tests, strict lint, fresh English build through `tools/verify.py`; pre-commit runs it)
- Tour:     after a build, `tools/walk.py` (every line of every script, 15 min), `tools/menus.py`, `tools/pictures.py`, then `tools/qa_sheets.py` and `tools/phase8.py --review` (codex reviews the changed sheets). Never build while they run.
- QA gate:  `python -X utf8 tools/phase8.py` (smoke, text coverage, centred choices, visual and story verdicts of the present build)
- Shots:    `python -X utf8 tools/box_shots.py` (schedule and card-title proof shots `docs/boxes.tsv` names, English build)
- Extract:  `python -X utf8 tools/extract.py --out work/new-dump` (fresh directory only; format in `docs/re/extraction.md`)
- Smoke:    `python -X utf8 tools/smoke.py`    (cold boot to the name entry; uses the original disc until a build exists)
- Debug:    `python -X utf8 tools/debug/regen.py` (regenerates all 31 scene states + boot-checks `work/saves/*.mcd`); `tools/debug/view_strings.py` (string viewer); `tools/debug/save.py` (save editor)
- Unpack:   `python -X utf8 tools/unpack.py`   -> work/disc/ (disc tree + layout.xml) for analysis. The build and identity test unpack afresh.
- Release:  `python -X utf8 tools/release.py --version X.Y` (written in phase 9; never publish without the user)
- Clean:    `python -X utf8 tools/skill.py clean.py` (published projects: lists rebuildable files; `--yes` deletes)
- Fresh clone: `git config core.hooksPath tools/hooks`

## Paths
- Original disc: `rom/*.cue` + two .bin tracks (gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`). Track 2 is audio.
- Emulator: this repo's own PCSX-Redux QA fork in `tools/pcsx/` (release `qa-3`, github.com/mtlgames/pcsx-redux), BIOS `tools/bios/scph5500.bin`. Tools: mkpsxiso 2.30, armips 0.11.0, xdelta3 3.1.0. All from `python tools/skill.py fetch_emu.py <name>`; gitignored.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Circle confirms, cross cancels (Japanese layout). The dump's file names hold spaces and an apostrophe: always quote them, or glob `rom/*.cue`.
- Never pipe `emu.py` through tail/head (the guard blocks it): redirect to a log and read the exit code.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
