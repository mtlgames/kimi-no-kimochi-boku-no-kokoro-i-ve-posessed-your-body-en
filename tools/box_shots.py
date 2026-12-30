"""Cold-boot the English build and take the proof shots of the two boxes measured on English text (docs/boxes.tsv):

    python -X utf8 tools/box_shots.py [schedule] [card]

schedule: every daily schedule of early September -> work/qa/schedule/ (f004240: a 20-character label and the arrow).
card: saves a game, then shows the card in the BIOS browser -> work/qa/card/bios/final.png."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]
DISC = "build/kimi_en.cue"


def warp(out, scene, taps, frames, shots, *extra):
    subprocess.run(PY + [str(Path(SCRIPTS) / "emu.py"), DISC, "--out", out, "--script", "tools/debug/warp.lua",
                         "--var", f"SCENE='{scene}'", "--var", "TAPS={" + ",".join(taps) + "}",
                         "--frames", str(frames), "--shots", ",".join(map(str, shots)), *extra], cwd=ROOT, check=True)


def schedule():
    taps, shots, at = [], [], 2750

    def tap(button, wait):
        nonlocal at
        taps.append(f"[{at}]='{button}'")
        at += wait

    tap("right", 40)
    tap("right", 40)  # 9/2 -> 9/4
    for day in range(4, 21):
        if day not in (16, 17):  # no entries: the circle would do nothing and the cross would leave
            tap("circle", 90)
            shots.append(at)
            tap("cross", 90)
        tap("right", 40)
    warp("work/qa/schedule", "organizer_schedule", taps, at + 10, shots)


def card():
    taps = [f"[{at}]='{button}'" for at, button in
            ((2750, "circle"), (3170, "circle"), (3350, "left"), (3410, "circle"))]
    warp("work/qa/card/save", "save_menu", taps, 4110, [4050])
    subprocess.run(PY + ["tools/debug/card_browser.py", DISC, "--out", "work/qa/card/bios",
                         "--sav", "work/qa/card/save/memcard1.mcd", "--route-str",
                         "1500 -;6 circle;400 -;6 circle;500 -;6 left;120 -;6 down;90 -;6 circle;150 -"],
                   cwd=ROOT, check=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["schedule", "card"]:
        {"schedule": schedule, "card": card}[name]()
