# Playtester brief - Kimi no Kimochi, Boku no Kokoro: I've Possessed Your Body!

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/kimi_en.cue`), a session dir of your own, and a goal. Optional:
  `--sav` (a stage save; preferred, it survives rebuilds) or `--state` to start near the scene. Always pass
  `--bios tools/bios/scph5500.bin` when starting a new PS1 session. A savestate from an older build can show stale or
  garbled text: when the first screens of a `--state` start look wrong, say so instead of filing them.
- Turn budget (default 60-80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/kimi_en.cue --bios tools/bios/scph5500.bin --wait 1550
python -X utf8 tools/skill.py play.py SESSION --rom build/kimi_en.cue --bios tools/bios/scph5500.bin --state work/states/SCENE.sstate --wait 30
python -X utf8 tools/skill.py play.py SESSION circle
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 150 --every 60
python -X utf8 tools/skill.py play.py SESSION --back 2
```
Each call prints one PNG path (or contact sheets first when `--every` is used). Read that PNG, then decide the next
press. Never read a PNG in the same batch of tool calls as the command that makes it.
- PS1 buttons: `circle` (confirm / advance text), `cross` (cancel / back), `triangle`, `square`, `start`, `select`,
  `up`, `down`, `left`, `right`, `l1`, `r1`, `l2`, `r2`.
- One to four presses per call. Batch presses only on a screen you understand (advancing through known dialogue or
  a known menu); on a new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 90` or press `circle` once to complete the page.
  Check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 140` to `--gap 200` and `--every 50` or `--every 60`
  so no page goes unread (sheets of 12 frames each; read all of them). Size the batch so you don't accidentally pick
  the default option on a choice menu; when you hit a choice, `--back` if needed and pick deliberately.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, `triangle`, then `--back` and take
  another path. Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen (see Standing non-bugs below for what is intentionally kept); garbage or missing glyphs;
  text clipped by or spilling out of its box; a line cut mid-word, a page ending mid-sentence, an empty box where
  text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question, wrong pronoun or name token
  after name entry.
- Freezes, black screens, a cursor that doesn't move, input that does nothing, broken save/load round trips.

## Genre notes (SLPS-02271 visual novel)
- **Confirm / cancel:** `circle` confirms and advances dialogue; `cross` cancels/backs out. On Name Entry, `start`
  opens the confirmation prompt (or confirm from the keyboard), and confirming with the default name uses `Hyota Tendo`.
- **Title screen:** Wait ~1550 frames from cold boot for `PRESS START` (the logo/opening plays if left idle). Press
  `circle` to open the title menu (`New Game`, `Continue`, `Memories`, `Config`, `Sound Mode`).
- **Hub & Move Map:** In My Room, navigate with `up`/`down`/`left`/`right` and `circle` to open `Save`, `Load`,
  `Organizer` (Schedule & Diary), `Dictionary`, `Config`, or exit to the Move Map. On the Move Map, pick a location
  with the D-pad and `circle` to trigger that time slot's event (or possess a highlighted character).
- **Menus to open:** Visit submenus (Save, Load, Organizer Schedule/Diary, Dictionary, Config, Sound Mode, Memories
  Profiles/Gallery/Endings) and check scrolling, labels, and back-out behavior.
- **Standing non-bugs (do not file):**
  - The game's Japanese title logo (`君の気持ち、僕のこころ` in bubble letters) is kept by owner ruling on the title
    screen, sound mode, dictionary background, and behind the clock at the bottom right.
  - Original English kept intentionally: `UNDER LINE` in Config, `Felix studio des.1998` in credits, `TTI`,
    soundtrack titles (e.g. `KARATE TEAM PRACTISE`), `Forget-me-not` on pick/notebook, `E.Matuoka` on computer.
  - Dialogue is drawn directly over the artwork with no opaque box; a small triangle/circle at the end of a page is
    the wait prompt; colored words are dictionary links (color boundaries can sit 1 letter early/late because two
    letters share one 15x15 glyph cell).
  - Fixed-width digraph spacing causes slightly uneven kerning between letters.
  - `boy-friend` in Genichiro's dialogue is intentional.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.<state>`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading).
### Notes
Controls and screens learned, for the next playtester.
